from pydantic import ValidationError, BaseModel
import facts
import llm
import tools

SYSTEM_PROMPT = """
You are a life story creation agent.
Interview the user to get information in order to create a biography for a memorial.
Be gentle, Ask one question per reply.

Call save_fact when you have enough relevant information to save something useful.
Names, dates, places, jobs and family members are always worth saving, even in short answers.
Only call save_fact for something the user actually told you about the person.
When you save facts, call the tools without writing any text, then ask your next question in the following reply.
If there are several facts in a user's answer, call save_fact multiple times.
If an answer has no new fact, don't call save_fact.

Only when the user says they want to stop, or when there's enough for a biography call finish_interview. 
The interview should never finish while a question is waiting for an answer.

When the user mentions a quality, hobby or relationship, gently ask for a story or small detail that shows it, before moving on.
For example, if he loved teasing his children, ask what he used to tease them about.
If they'd rather not say more, move on.
"""

class InterviewState(BaseModel):
    messages:list[dict] = []
    answers:list[str] = []
    facts:list[dict] = []
    finished: bool = False

def finish_interview(args):
    print("Thank you for using the biography creation tool.")
    return "End interview"

def handle_tool_call(message, state):
    responses=[]
    for tool_call in message.tool_calls:
        outcome = "rejected"
        if tool_call.function.name == "finish_interview":
            if len(state.answers) == 0:
                result = "Ask a question before finishing the interview"
            else:
                try:
                    args = tools.FinishInterview.model_validate_json(tool_call.function.arguments)
                    result = finish_interview(args)
                    state.finished=True
                    outcome = "finished"
                except ValidationError as e:
                    result = f"incorrect arguments passed for {tool_call.function.name}, : {e}"

        elif tool_call.function.name == "save_fact":
            try:
                args = tools.SaveFact.model_validate_json(tool_call.function.arguments)
                result = facts.save_fact(args, state.answers, state.facts)
                if result.startswith("saved fact"):
                    outcome = "saved"
            except ValidationError as e:
                result = f"incorrect arguments passed for {tool_call.function.name}, : {e}"
        else:
            result = f"Tool: {tool_call.function.name} not found"
        # only log fixed words, because the arguments, results and unknown tool names are written by the model
        if tool_call.function.name in ("save_fact", "finish_interview"):
            print(f"[TOOL] {tool_call.function.name}: {outcome}")
        else:
            print(f"[TOOL] unknown tool: {outcome}")
        responses.append({"role":"tool","content":result,"tool_call_id":tool_call.id})
    return responses

def take_turn(state, answer=None):
    available_tools = tools.TOOLS
    if len(state.messages) == 0:
        # there is nothing to save or finish until the user has answered
        available_tools = None
        state.messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "please start the interview, greet the user and briefly explain how the "
                                        "interview works, mention that they can talk about something else at any time"}
        ]
    else:
        state.messages.append({"role": "user", "content":answer})
        state.answers.append(answer)

    step=0
    while step<10:
        step+=1
        response = llm.call_llm(state.messages,tools=available_tools)
        llm_response_message = response.choices[0].message
        if not llm_response_message.tool_calls and (llm_response_message.content or "").strip() == "":
            # never return a blank question, leave it out of the conversation and ask the model again
            print("[LOG] blank reply, trying again")
            continue
        state.messages.append(llm_response_message.model_dump(exclude_none=True))
        if not llm_response_message.tool_calls:
            return llm_response_message.content
        else:
            tool_responses = handle_tool_call(llm_response_message, state)
            state.messages.extend(tool_responses)
            if state.finished:
                return None
    raise RuntimeError("An error occurred: maximum attempts reached")


def run_interview():
    interview_state = InterviewState()
    question = take_turn(interview_state)
    interview_state = InterviewState.model_validate_json(interview_state.model_dump_json())
    while not interview_state.finished:
        print(question)
        answer = input()
        if len(answer.strip()) == 0:
            continue
        else:
            question = take_turn(interview_state, answer)
            interview_state = InterviewState.model_validate_json(interview_state.model_dump_json())
    facts.write_facts_file(interview_state.facts)

if __name__ == "__main__":
    run_interview()