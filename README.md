# AI-First CRM — HCP Module: Log Interaction Screen

An AI-first CRM prototype for pharmaceutical field representatives to log interactions
with Healthcare Professionals (HCPs), either through a **structured form** or a
**conversational chat interface** backed by a LangGraph agent + Groq LLM.

## Architecture

```
frontend/  React 18 + Redux Toolkit (Vite)
  ├── LogInteractionForm.jsx  → structured form, dispatches to /interactions REST API
  └── ChatAssistant.jsx       → chat panel, dispatches to /chat, which drives the LangGraph agent

backend/   Python FastAPI
  ├── app/main.py             → REST endpoints (CRUD for interactions + /chat)
  ├── app/database.py         → SQLAlchemy models (Interaction, HCP, Material, ChatMessage)
  ├── app/agent/graph.py      → LangGraph StateGraph (ReAct-style agent loop)
  ├── app/agent/tools.py      → the 5 tools the agent can call
  └── app/agent/llm.py        → Groq client (gemma2-9b-it, fallback llama-3.3-70b-versatile)
```

**Flow:** the rep either fills the form directly (saved via plain REST `POST
/interactions`), or types free text into the chat panel. Chat messages hit `POST
/chat`, which feeds the conversation into a compiled LangGraph graph. The graph's
`agent` node is an LLM bound to 5 tools; it decides which tool(s) to call, the `tools`
node (LangGraph's `ToolNode`) executes them against the database, and control loops
back to the agent until it produces a plain-language reply with no further tool calls.

## The LangGraph Agent's Role

The agent is the reasoning layer between unstructured rep input (typed chat, or a
voice-note transcript) and the CRM's structured schema. It doesn't just transcribe —
it decides *what kind of action* the rep is describing (a new interaction? an edit to
an existing one? a request for collateral?) and calls the appropriate tool, using the
LLM internally for entity extraction and summarization. It's a single compiled graph,
re-invoked per chat turn with the session's recent message history so it has
short-term context (e.g. so "actually make that positive" can resolve to the
interaction just logged).

## The 5 Tools

| Tool | Purpose |
|---|---|
| **`log_interaction`** *(required)* | Takes the rep's free text, prompts the LLM to extract structured fields (HCP name, interaction type, topics, materials/samples, sentiment, outcomes) as JSON, and persists a new `Interaction` row. |
| **`edit_interaction`** *(required)* | Takes an interaction id + a JSON patch of fields to change, and updates that row (e.g. correcting sentiment or adding a missed outcome). |
| **`search_materials`** | Looks up approved marketing collateral/brochures by keyword, so the agent can tell the rep what's available to share. |
| **`record_sample_distributed`** | Appends a compliance-trackable sample-drop record (name + quantity) to a given interaction — pharma sample distribution is regulated, so this is tracked as its own action rather than folded into free text. |
| **`suggest_followups`** | Prompts the LLM with the logged interaction's summary to generate 2–4 concrete next-best-actions (e.g. "schedule follow-up in 2 weeks"), and saves them onto the record — mirrors the "AI Suggested Follow-ups" shown in the mock. |

## Running locally

### Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and add your GROQ_API_KEY (https://console.groq.com/keys)
uvicorn app.main:app --reload --port 8000
```
Uses SQLite by default (zero setup). To use Postgres/MySQL instead, just change
`DATABASE_URL` in `.env` — the schema is created automatically via SQLAlchemy on
startup, no migrations needed for this prototype.

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. The frontend expects the API at `http://localhost:8000`
(override with a `VITE_API_URL` env var if needed).

## Try it

- **Form path:** fill in the left panel and click "Save Interaction."
- **Chat path:** type something like *"Met Dr. Sharma, discussed OncoBoost Phase III
  data, she was positive, shared the efficacy deck"* into the right panel. The agent
  will call `log_interaction`, then `suggest_followups`, and reply confirming what
  it logged.
- Try *"actually change that to neutral sentiment"* right after, to see
  `edit_interaction` fire using context from the same session.

## Notes on scope

This is a working prototype built to demonstrate the agent architecture and both
logging paths end-to-end, not a production system — there's no auth, and the
`search_materials` catalog is seeded with a handful of demo entries rather than a
real DAM integration.
