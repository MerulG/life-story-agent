# Plan

## What it does
1. Asks a family gentle questions about someone who has died, one at a time.
2. Saves facts from the answers, each with an exact quote as proof.
3. Writes a biography using only those facts, within a word limit (such as 50 or 500).
4. Flags any sentence the facts don't support, in case the AI made something up.
5. Leaves the final say to the family. **The AI never publishes anything.**

## Ground rules
- Plain Python and the OpenAI chat completions API, with Ollama as a local option
- No agent frameworks or vector databases
- Fictional people and made-up stories only
- No API keys in the repo

## Stages

### Stage 1: Interview in the terminal
- **Build:** a simple LLM wrapper (cost and latency logging), the agent loop, and `ask_question`, `save_fact` and `finish_interview` tools
- **Retries:** use the OpenAI client's built-in `max_retries`
- **Save:** facts go in a JSON file, after checking each quote is real
- **Done when:** it runs an interview and saves correct facts

### Stage 2: Write the biography
- **Build:** facts in, draft out, with each sentence listing the facts it used
- **Word limit:** count the words in code, and ask for a shorter draft if it's too long
- **Done when:** drafts always fit 50 and 500 words

### Stage 3: Check the biography
- **Build:** an LLM judge that marks each sentence supported or unsupported, run in parallel
- **Rule:** a failed check never counts as a pass
- **Done when:** it catches a false sentence added on purpose

### Stage 4: Evals
- **Build:** 10 fictional people, scored on faithfulness, word limit and tone
- **Measure the checker:** label about 50 sentences by hand to see how often it's right
- **Done when:** one command prints a results table

### Stage 5: Eulogy upload
- **Build:** read text, PDF and Word files, then chunk, embed and search them
- **Search:** numpy and an embeddings API
- **Done when:** it saves facts quoted from a made-up eulogy

### Stage 6: Publish
- **Build:** FastAPI, Dockerfile, a few tests, and a README with the eval results
- **First:** check for secrets, choose a licence, and confirm all data is made up
- **Done when:** a stranger can clone it and run it
