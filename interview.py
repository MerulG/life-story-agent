import tools


def ask_question(args, answers):
    print(args.question)
    answer = input()
    if answer == "":
        return "User has entered an empty message - prompt them to try again"
    answers.append(answer)
    return answer

def finish_interview(args):
    print(f"[LOG] finish reason:{args.reason}")
    print("bye!")
    return "End interview"

if __name__ == "__main__":
    answers=[]
    answer_test = ask_question(tools.AskQuestion(question="what was her name?"),answers)
    print(answer_test)
    print(answers)

    print(finish_interview(tools.FinishInterview(reason="user said that they were done")))