"""
The LangGraph agent that manages HCP interactions.

Role of this agent:
  It sits behind the chat panel of the Log Interaction screen. Field reps can describe
  an interaction in plain language ("Met Dr. Sharma, discussed OncoBoost efficacy,
  she was positive, shared the Phase III deck"). The agent decides which of its 5
  tools to call - typically `log_interaction` to persist a structured record via LLM
  entity extraction, then `suggest_followups` to propose next-best-actions, or
  `edit_interaction` / `record_sample_distributed` / `search_materials` when the rep
  is correcting a record, logging a sample drop, or looking up approved collateral.
  The graph is a simple ReAct-style loop: agent (LLM w/ tool-calling) -> tools -> agent,
  looping until the LLM responds without further tool calls.
"""
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_core.messages import SystemMessage

from app.agent.llm import get_llm
from app.agent.tools import ALL_TOOLS

SYSTEM_PROMPT = """You are the AI assistant embedded in an HCP (Healthcare Professional)
CRM for pharmaceutical field representatives. You help reps log interactions with
doctors either by chatting naturally or via a structured form.

You have 5 tools available: log_interaction, edit_interaction, search_materials,
record_sample_distributed, suggest_followups.

Rules:
- When the rep describes a new interaction in free text, call log_interaction.
- After successfully logging an interaction, proactively call suggest_followups
  using the returned interaction id, unless the rep says not to.
- When the rep wants to change something about an interaction already logged
  (they'll usually reference it or you'll have the id from earlier in the
  conversation), call edit_interaction.
- Use search_materials when the rep asks what collateral is available for a product.
- Use record_sample_distributed when the rep mentions leaving physical drug samples.
- Always confirm back to the rep in plain, concise language what you did.
- Never invent HCP names or data that weren't mentioned.
"""


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def agent_node(state: AgentState):
    llm = get_llm().bind_tools(ALL_TOOLS)
    messages = state["messages"]
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
    response = llm.invoke(messages)
    return {"messages": [response]}


def should_continue(state: AgentState):
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", None):
        return "tools"
    return END


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")
    return graph.compile()


# compiled once at import time
hcp_agent = build_graph()
