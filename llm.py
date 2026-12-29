from openai import OpenAI
from dotenv import load_dotenv
import os
import time

load_dotenv(override=True)

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
if LLM_PROVIDER == "openai":
    CLIENT = OpenAI(max_retries=3)
    MODEL = "gpt-6-luna"
    JUDGE_MODEL = "gpt-6.1-terra"
    INPUT_PRICE = 0.1  # dollars per 1 million tokens
    OUTPUT_PRICE = 0.5  # dollars per 1 million tokens
    EMBED_MODEL = "text-embedding-3-small"
    print(f"[CLIENT] OpenAI")
elif LLM_PROVIDER == "ollama":
    CLIENT = OpenAI(base_url="http://127.0.0.1:11434/v1", api_key="ollama", max_retries=3)
    MODEL = "llama3.2"
    JUDGE_MODEL = "llama3.2"
    INPUT_PRICE = 0  # dollars per 1 million tokens
    OUTPUT_PRICE = 0  # dollars per 1 million tokens
    EMBED_MODEL = "nomic-embed-text"
    print(f"[CLIENT] Ollama")
else:
    raise ValueError(f"Unknown provider: '{LLM_PROVIDER}', please use 'openai' or 'ollama'")


def call_llm(messages, chosen_model=MODEL, tools=None, llm_format=None):
    print(f"[MODEL] {chosen_model}")
    start = time.perf_counter()
    if llm_format is None:
        response = CLIENT.chat.completions.create(
            model=chosen_model,
            messages = messages,
            reasoning_effort = "none",
            tools = tools,
        )
    else:
        response = CLIENT.chat.completions.parse(
            model=chosen_model,
            messages=messages,
            reasoning_effort="none",
            response_format=llm_format
        )
    latency = time.perf_counter() - start
    input_tokens = response.usage.prompt_tokens
    output_tokens = response.usage.completion_tokens
    cost = (input_tokens*INPUT_PRICE+output_tokens*OUTPUT_PRICE)/1000000
    print(f"[LLM] latency:{latency:.2f}s, cost:${cost:.6f}, input tokens:{input_tokens}, output tokens:{output_tokens}")
    return response

if __name__ == "__main__":
    messages = [
        {"role": "system", "content": "you are a helpful assistant"},
        {"role": "user", "content": "hi my name is merul"}
    ]
    my_response = call_llm(messages)
    print(my_response.choices[0].message.content)