# Life Story Agent

An AI interviewer that helps families write a short biography of someone who has died. I built it for customers of [visitmystory.com](https://visitmystory.com).

The main risk is the AI making something up about a real person. To prevent that, every fact is saved with an exact quote from the family, and every sentence of the biography is checked against those facts.

The family stays in control. They decide where the interview goes and when it ends, and they edit and approve the final text. The AI never publishes anything.

## How it works

1. Interview (interview.py)
2. Or upload a document (document.py)
3. Write the biography (biography.py)
4. Check every sentence (checker.py)
5. The family edits and approves it (visitmystory.com)

## Setup

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and an OpenAI API key. uv installs Python 3.12 if you don't have it.

```bash
git clone https://github.com/MerulG/life-story-agent.git
cd life-story-agent
uv sync
cp .env.example .env
```

Then open `.env` and add your API key. Don't put quotes around it.

To run the API, you also need to set `LIFE_STORY_AGENT_TOKEN` in `.env` to a long random value. The API won't start while it's blank. This command makes one:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

Only the API uses the token. The terminal commands below work without it.

## Try it in the terminal

```bash
uv run python interview.py
```

This interviews you and saves the facts to `facts.json`. Say you'd like to stop when you're done.

```bash
uv run python document.py
```

This reads a made-up eulogy, `eulogy.pdf`, and saves its facts to `document_facts.json`.

## Run the API

```bash
uv run uvicorn api:app
```

Or with Docker:

```bash
docker build -t life-story-agent .
docker run --rm -p 8000:8000 --env-file .env life-story-agent
```

Then open http://127.0.0.1:8000/docs to try every endpoint in your browser. Click **Authorize** and paste your token first.

Every endpoint except `GET /health` needs the token, sent as an `Authorization: Bearer <token>` header.

| Endpoint | What you send | What you get back |
|---|---|---|
| `GET /health` | nothing | `{"status": "ok"}` |
| `POST /interview/turn` | the interview state and the latest answer | the next question and the updated state |
| `POST /extract-facts` | text about the person | facts, each with an exact quote |
| `POST /biography` | facts, and a word limit of 50 or 500 | a draft and its word count |
| `POST /check` | facts and a draft | a verdict for each sentence, and an overall pass or fail |

### Holding a conversation

The API stores nothing between requests. To start an interview, send an empty body, with your own token in place of `your-token-here`:

```bash
curl -X POST http://127.0.0.1:8000/interview/turn -H "Authorization: Bearer your-token-here" -H "Content-Type: application/json" -d '{}'
```

The response contains a `question` and a `state`. To answer, send the same `state` back unchanged, with your answer next to it:

```json
{
  "state": { "messages": [], "answers": [], "facts": [], "finished": false },
  "answer": "Her name was Eleanor Marsh"
}
```

Replace the example `state` with the one you received. Repeat until `finished` is `true`, then send `state.facts` to `/biography`.

Send the facts to `/biography` and `/check` in the same order, because the draft refers to them by position (F1, F2 and so on).

### Errors

- **401:** the token is missing or wrong
- **422:** something is wrong with the request, such as a blank answer
- **502:** the request was fine but the AI model failed, so try again

## Deploy to Vercel

Vercel runs the API without Docker. `[tool.vercel]` in `pyproject.toml` tells it that the app is in `api.py`.

1. On Vercel, choose **Add New > Project** and import this repo.
2. Add two environment variables: `OPENAI_API_KEY` and `LIFE_STORY_AGENT_TOKEN`. Use a new token, not the one from your own `.env`.
3. Click **Deploy**.
4. Open `/health` on your project's production address. You should see `{"status": "ok"}`.

If you change a variable later, redeploy for it to take effect.

## Use a local model

Install [Ollama](https://ollama.com), run `ollama pull llama3.2`, and set `LLM_PROVIDER=ollama` in `.env`. This works when you run the project directly, but not inside Docker. The results below are for the OpenAI models.

## Run the tests

```bash
uv run pytest
```

The tests use fake AI responses, so they are free and don't need an API key.

## Run the evals

```bash
uv run python -m evals.writer_eval
uv run python -m evals.checker_eval
```

These make real API calls, so they cost a small amount.

## Results

**Writer:** 10 fictional people, one 50-word and one 500-word biography each

| Measure | Result |
|---|---|
| Within the word limit | 20/20 |
| Sentences the checker marked as supported | 76/78 |
| Drafts where every sentence passed | 18/20 |
| Average tone, scored by an LLM judge | 4.6/5 |

**Checker:** compared with 73 sentences I labelled by hand

| Measure | Result |
|---|---|
| False sentences caught | 5/7 |
| True sentences wrongly flagged | 1/66 |

A missed false sentence is worse than a false alarm. A false alarm costs the family a minute to check, but a missed one could put something untrue in a memorial.

## Design decisions

**Plain code checks the quotes, not the AI.** Every fact needs an exact quote from the family. A model can invent a quote, so a simple Python check looks for it in what they actually said. If it isn't there, the fact is rejected and the model is told to try again.

**I built RAG, then removed it.** For uploaded documents, I first split the text into chunks and used embeddings to find the relevant ones. It missed the chunk with the person's name and birth. A eulogy fits easily in one prompt, so I now send the whole document, which is simpler and leaves nothing out. I'd bring search back for something too long for one prompt, such as a 300-page memoir.

**The interview runs one turn at a time.** My first version ran in the terminal and used an `ask_question` tool that waited for the user to type. A web request can't wait like that. I removed the tool, so the model now asks its question as a normal reply, and the client sends the conversation back with each answer. The server stores nothing, so it needs no database and loses nothing if it restarts.

**A failed check never counts as a pass.** If the checker can't check a sentence, for example because the API is down, the result is "couldn't check" and the whole draft fails. The family can see which sentence wasn't checked.

**I tested the checker against my own labels.** The checker is an AI model, so asking another model to grade it proves little. I labelled the sentences by hand, without seeing the checker's answers. This showed that my first prompt was too strict: 9 of its 10 flags were false alarms. A bigger model didn't help, but a clearer definition of "supported" did.

## Known limits
- The checker misses some subtle/on the fence errors, mostly to do with how a sentence reads, so the family's review still matters
- A quote can prove only part of a fact
- Only 7 of the 73 labelled sentences are false, so the "caught" score is rough
- The API has one shared token and no user accounts, so only call it from a website's backend, never from a browser, where anyone could read the token

All people, stories and documents in this repo are fictional.
