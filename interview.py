from pydantic import ValidationError
import facts
import llm
import tools

SYSTEM_PROMPT = """
You are a life story creation agent.
Interview the user to get information in order to create a biography for a memorial.
Be gentle, ask one question at a time using ask_question.
Call save_fact when you have enough relevant information to save something useful and call finish_interview when done.
Names, dates, places, jobs and family members are always worth saving, even in short answers.
Only call save_fact for something the user actually told you about the person.
If there are several facts in a user's answer, call save_fact multiple times
If an answer has no new fact, don't call save_fact
"""

def ask_question(args, answers):
    print(args.question)
    answer = input()
    if answer.strip() == "":
        return "User has entered an empty message - prompt them to try again"
    answers.append(answer)
    return answer

def finish_interview(args):
    print(f"[LOG] finish reason:{args.reason}")
    print("Thanks for using the biography creation tool, bye!")
    return "End interview"

def handle_tool_call(message, answers, interview_facts):
    finished=False
    responses=[]
    for tool_call in message.tool_calls:
        if tool_call.function.name == "ask_question":
            print(f"[TOOL] calling ask_question tool: {tool_call.function.arguments}")
            try:
                args = tools.AskQuestion.model_validate_json(tool_call.function.arguments)
                result = ask_question(args, answers)
            except ValidationError as e:
                result = f"incorrect arguments passed for {tool_call.function.name}, : {e}"

        elif tool_call.function.name == "finish_interview":
            print(f"[TOOL] calling finish_interview tool: {tool_call.function.arguments}")
            try:
                args = tools.FinishInterview.model_validate_json(tool_call.function.arguments)
                result = finish_interview(args)
                finished=True
            except ValidationError as e:
                result = f"incorrect arguments passed for {tool_call.function.name}, : {e}"

        elif tool_call.function.name == "save_fact":
            print(f"[TOOL] calling save_fact tool: {tool_call.function.arguments}")
            try:
                args = tools.SaveFact.model_validate_json(tool_call.function.arguments)
                result = facts.save_fact(args, answers, interview_facts)
            except ValidationError as e:
                result = f"incorrect arguments passed for {tool_call.function.name}, : {e}"
        else:
            result = f"Tool: {tool_call.function.name} not found"
        print(f"[TOOL] result: {result}")
        responses.append({"role":"tool","content":result,"tool_call_id":tool_call.id})
    return responses, finished

def run_interview():
    saved_answers=[]
    saved_facts=[]
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "please start the interview, greet the user and briefly explain how the interview works"
                                    "mention that they can talk about something else at any time"}
    ]
    response = llm.call_llm(messages, tools.TOOLS)

    step = 0
    while step<50:
        step+=1
        llm_request = response.choices[0].message
        messages.append(llm_request)
        if not llm_request.tool_calls:
            print(f"[LOG] {llm_request.content}")
            messages.append({"role": "user", "content": "please use ask_question to interview the user"})
            response = llm.call_llm(messages, tools.TOOLS)
            continue

        tool_responses, is_finished = handle_tool_call(llm_request, saved_answers, saved_facts)
        if is_finished == True:
            break
        messages.extend(tool_responses)
        response = llm.call_llm(messages, tools.TOOLS)

if __name__ == "__main__":
    run_interview()