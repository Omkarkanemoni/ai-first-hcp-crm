"""
The 5 LangGraph tools for the HCP sales agent.

Required by the assignment:
  1. log_interaction   (mandatory)
  2. edit_interaction  (mandatory)
Additional tools chosen for this implementation:
  3. search_materials
  4. record_sample_distributed
  5. suggest_followups
"""
import json
from typing import List, Optional

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app.database import SessionLocal, Interaction, Material
from app.agent.llm import get_llm

# ---------------------------------------------------------------------------
# Tool 1: Log Interaction
# ---------------------------------------------------------------------------
EXTRACTION_PROMPT = """You are a CRM assistant for pharmaceutical field reps.
Extract structured fields from the rep's free-text description of an HCP (Healthcare
Professional) interaction. Return STRICT JSON only, no prose, no markdown fences,
matching this schema exactly:

{{
  "hcp_name": string,
  "interaction_type": one of ["Meeting", "Call", "Email", "Conference"],
  "topics_discussed": string,
  "materials_shared": [string],
  "samples_distributed": [string],
  "sentiment": one of ["Positive", "Neutral", "Negative"],
  "outcomes": string
}}

If a field isn't mentioned, use a sensible empty default ("" or []).
Text: {text}
"""


@tool("log_interaction")
def log_interaction(free_text: str, date: Optional[str] = None, time: Optional[str] = None) -> str:
    """Log a new HCP interaction from a free-text description (from chat or a voice-note
    transcript). Uses the LLM to extract entities (HCP name, sentiment, topics,
    materials/samples shared, outcomes) and saves a structured record to the database.
    Returns the saved interaction as JSON."""
    llm = get_llm()
    extraction = llm.invoke(EXTRACTION_PROMPT.format(text=free_text))
    raw = extraction.content.strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        fields = json.loads(raw)
    except json.JSONDecodeError:
        # graceful fallback if the LLM doesn't return clean JSON
        fields = {
            "hcp_name": "Unknown HCP",
            "interaction_type": "Meeting",
            "topics_discussed": free_text,
            "materials_shared": [],
            "samples_distributed": [],
            "sentiment": "Neutral",
            "outcomes": "",
        }

    db: Session = SessionLocal()
    try:
        interaction = Interaction(
            hcp_name=fields.get("hcp_name") or "Unknown HCP",
            interaction_type=fields.get("interaction_type", "Meeting"),
            date=date,
            time=time,
            topics_discussed=fields.get("topics_discussed", ""),
            materials_shared=fields.get("materials_shared", []),
            samples_distributed=fields.get("samples_distributed", []),
            sentiment=fields.get("sentiment", "Neutral"),
            outcomes=fields.get("outcomes", ""),
            source="chat",
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)
        return json.dumps({
            "id": interaction.id,
            "hcp_name": interaction.hcp_name,
            "interaction_type": interaction.interaction_type,
            "sentiment": interaction.sentiment,
            "topics_discussed": interaction.topics_discussed,
            "outcomes": interaction.outcomes,
        })
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 2: Edit Interaction
# ---------------------------------------------------------------------------
@tool("edit_interaction")
def edit_interaction(interaction_id: int, updates_json: str) -> str:
    """Edit/modify a previously logged interaction. `updates_json` is a JSON object
    string containing only the fields to change, e.g.
    '{"sentiment": "Positive", "outcomes": "Agreed to Phase III review"}'.
    Returns the updated interaction as JSON, or an error message if not found."""
    db: Session = SessionLocal()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"error": f"Interaction {interaction_id} not found"})
        try:
            updates = json.loads(updates_json)
        except json.JSONDecodeError:
            return json.dumps({"error": "updates_json was not valid JSON"})

        for field, value in updates.items():
            if hasattr(interaction, field):
                setattr(interaction, field, value)
        db.commit()
        db.refresh(interaction)
        return json.dumps({
            "id": interaction.id,
            "hcp_name": interaction.hcp_name,
            "sentiment": interaction.sentiment,
            "outcomes": interaction.outcomes,
            "topics_discussed": interaction.topics_discussed,
        })
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 3: Search Materials (marketing collateral catalog lookup)
# ---------------------------------------------------------------------------
@tool("search_materials")
def search_materials(query: str) -> str:
    """Search the approved marketing materials / brochures catalog by keyword
    (e.g. product name). Returns a JSON list of matching material names."""
    db: Session = SessionLocal()
    try:
        results = db.query(Material).filter(
            Material.category == "brochure",
            Material.name.ilike(f"%{query}%")
        ).all()
        return json.dumps([m.name for m in results])
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 4: Record Sample Distributed (compliance-aware sample tracking)
# ---------------------------------------------------------------------------
@tool("record_sample_distributed")
def record_sample_distributed(interaction_id: int, sample_name: str, quantity: int = 1) -> str:
    """Record that a drug sample was distributed to an HCP during a given interaction,
    for regulatory/compliance tracking. Appends to that interaction's samples_distributed
    list. Returns confirmation JSON."""
    db: Session = SessionLocal()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"error": f"Interaction {interaction_id} not found"})
        samples = list(interaction.samples_distributed or [])
        samples.append(f"{sample_name} x{quantity}")
        interaction.samples_distributed = samples
        db.commit()
        return json.dumps({"interaction_id": interaction_id, "samples_distributed": samples})
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 5: Suggest Follow-ups (LLM-generated next best actions)
# ---------------------------------------------------------------------------
FOLLOWUP_PROMPT = """Based on this HCP interaction summary, suggest 2-4 concrete,
short follow-up actions a pharma field rep should take next (e.g. scheduling a
follow-up meeting, sending literature, adding to an advisory board list).
Return STRICT JSON: a list of short strings, no prose, no markdown fences.

Interaction summary: {summary}
"""


@tool("suggest_followups")
def suggest_followups(interaction_id: int) -> str:
    """Generate AI-suggested follow-up actions for a logged interaction using the LLM,
    and save them onto that interaction record. Returns the list of suggestions as JSON."""
    db: Session = SessionLocal()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"error": f"Interaction {interaction_id} not found"})

        summary = (f"HCP: {interaction.hcp_name}, Sentiment: {interaction.sentiment}, "
                   f"Topics: {interaction.topics_discussed}, Outcomes: {interaction.outcomes}")
        llm = get_llm()
        result = llm.invoke(FOLLOWUP_PROMPT.format(summary=summary))
        raw = result.content.strip()
        raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            suggestions = json.loads(raw)
        except json.JSONDecodeError:
            suggestions = [raw]

        interaction.ai_suggested_followups = suggestions
        db.commit()
        return json.dumps(suggestions)
    finally:
        db.close()


ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    search_materials,
    record_sample_distributed,
    suggest_followups,
]
