import os
import json
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage, AIMessage

from app.database import init_db, get_db, Interaction, ChatMessage
from app.schemas import (InteractionCreate, InteractionUpdate, InteractionOut,
                          ChatRequest, ChatResponse)
from app.agent.graph import hcp_agent

app = FastAPI(title="AI-First HCP CRM API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Structured form endpoints (the "form" half of the Log Interaction screen)
# ---------------------------------------------------------------------------
@app.get("/interactions", response_model=list[InteractionOut])
def list_interactions(db: Session = Depends(get_db)):
    return db.query(Interaction).order_by(Interaction.id.desc()).all()


@app.get("/interactions/{interaction_id}", response_model=InteractionOut)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@app.post("/interactions", response_model=InteractionOut)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    interaction = Interaction(**payload.model_dump())
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@app.put("/interactions/{interaction_id}", response_model=InteractionOut)
def update_interaction(interaction_id: int, payload: InteractionUpdate,
                        db: Session = Depends(get_db)):
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(interaction, field, value)
    db.commit()
    db.refresh(interaction)
    return interaction


# ---------------------------------------------------------------------------
# Chat endpoint - the "conversational" half, backed by the LangGraph agent
# ---------------------------------------------------------------------------
@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    db.add(ChatMessage(session_id=payload.session_id, role="user", content=payload.message))
    db.commit()

    # Rebuild short conversation history for this session (last 10 messages)
    history = (db.query(ChatMessage)
               .filter(ChatMessage.session_id == payload.session_id)
               .order_by(ChatMessage.id.desc()).limit(10).all())
    history.reverse()

    lc_messages = []
    for m in history:
        if m.role == "user":
            lc_messages.append(HumanMessage(content=m.content))
        elif m.role == "assistant":
            lc_messages.append(AIMessage(content=m.content))

    result = hcp_agent.invoke({"messages": lc_messages})
    final_message = result["messages"][-1]
    reply_text = final_message.content or "Done."

    tool_calls_log = []
    logged_interaction = None
    for m in result["messages"]:
        if getattr(m, "tool_calls", None):
            for tc in m.tool_calls:
                tool_calls_log.append({"tool": tc["name"], "args": tc["args"]})
        # capture the interaction created by log_interaction, if any
        if getattr(m, "name", None) == "log_interaction":
            try:
                data = json.loads(m.content)
                if "id" in data:
                    logged_interaction = (db.query(Interaction)
                                           .filter(Interaction.id == data["id"]).first())
            except (json.JSONDecodeError, TypeError):
                pass

    db.add(ChatMessage(session_id=payload.session_id, role="assistant", content=reply_text))
    db.commit()

    return ChatResponse(
        session_id=payload.session_id,
        reply=reply_text,
        tool_calls=tool_calls_log,
        logged_interaction=logged_interaction,
    )
