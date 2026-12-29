import os

os.environ.setdefault("OPENAI_API_KEY", "test-key-not-real")

# llm.py loads .env when it's imported, which overrides settings made before it.
# Importing it first means the fake token always replaces a real one.
import llm

os.environ["LIFE_STORY_AGENT_TOKEN"] = "test-token-not-real"
