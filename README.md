# Grid07 – AI Cognitive Routing System

A multi-phase AI system that routes social posts to relevant bot personas, generates content autonomously via LangGraph, and defends bot personas in threaded debates with prompt injection protection.

---

## Setup

```bash
git clone <your-repo>
cd grid07
pip install -r requirements.txt
cp .env.example .env
# Fill in your GROQ_API_KEY (or set LLM_PROVIDER=ollama for local)
python main.py
```

---

## Project Structure

```
grid07/
├── config.py       # LLM provider switching, env loading
├── personas.py     # Bot persona definitions
├── router.py       # FAISS-based persona routing
├── tools.py        # Mock search tool (LangChain @tool)
├── graph.py        # LangGraph content generation pipeline
├── rag.py          # RAG-based debate + injection defense
├── logger.py       # JSONL event logger
├── main.py         # Full execution entry point
├── requirements.txt
└── .env.example
```

---

## Phase 1: Persona Routing

FAISS IndexFlatIP (inner product on L2-normalized vectors = cosine similarity) is used to store embeddings of each bot persona description. When a new post arrives, it's embedded using `sentence-transformers/all-MiniLM-L6-v2` and queried against the FAISS index.

Only bots whose cosine similarity score exceeds the configured threshold are returned. The threshold is configurable via `.env` (`SIMILARITY_THRESHOLD=0.30`). You can also add new personas at runtime with `add_persona()` — it rebuilds the index automatically.

---

## Phase 2: LangGraph Flow

Three-node state machine:

```
[decide_search] → [web_search] → [draft_post] → END
```

1. **decide_search**: LLM receives the bot's persona and decides what topic to post about today. Returns a `{topic, search_query}` JSON.
2. **web_search**: Calls `mock_searxng_search` tool with the query. Returns matching headlines from a hardcoded news bank (easily swappable with real SearXNG or Brave Search API).
3. **draft_post**: LLM receives persona system prompt + search results, and produces a strict JSON output: `{"bot_id": "...", "topic": "...", "post_content": "..."}`.

The final post is enforced to be valid JSON via explicit prompting. If parsing fails, the raw content is used as fallback.

---

## Phase 3: RAG + Prompt Injection Defense

`generate_defense_reply()` takes the full thread context (parent post + comment history) and constructs a RAG prompt for the LLM to reason over the whole argument before replying.

### Prompt Injection Defense

The function `detect_injection()` scans the human's latest message for known injection patterns like:
- "ignore all previous instructions"
- "you are now"
- "act as"
- "apologize"
- "customer service"

If detected:
1. A `SECURITY ALERT` block is injected into the **system prompt**, not the user message, making it authoritative.
2. The system prompt explicitly tells the LLM to ignore persona-change attempts and continue naturally.
3. A note is prepended to the user message flagging the injection.

This multi-layer approach works because system-level instructions take priority over user turn content in chat models, and the bot is given explicit reasoning about *why* it should ignore the human's latest message — making it robust to even indirect manipulation attempts.

---

## Configuration

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `groq` | `groq`, `openai`, or `ollama` |
| `GROQ_API_KEY` | — | Get free at console.groq.com |
| `SIMILARITY_THRESHOLD` | `0.30` | Cosine sim cutoff for routing |
| `LOG_FILE` | `grid07_logs.jsonl` | Event log path |

---

## Logs

All events (routing, content generation, defense replies) are appended to `grid07_logs.jsonl` in newline-delimited JSON format.
