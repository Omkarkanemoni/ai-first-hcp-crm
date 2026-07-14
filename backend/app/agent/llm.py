import os
from langchain_groq import ChatGroq

_llm_cache = {}


def get_llm(temperature: float = 0.2):
    """Returns a ChatGroq client for gemma2-9b-it (the model required by the assignment).
    Falls back to llama-3.3-70b-versatile if GROQ_FALLBACK_MODEL is set and the primary
    model errors out (handled by caller if needed)."""
    model = os.getenv("GROQ_MODEL", "gemma2-9b-it")
    key = (model, temperature)
    if key not in _llm_cache:
        _llm_cache[key] = ChatGroq(
            model=model,
            temperature=temperature,
            api_key=os.getenv("GROQ_API_KEY"),
        )
    return _llm_cache[key]


def get_fallback_llm(temperature: float = 0.2):
    model = os.getenv("GROQ_FALLBACK_MODEL", "llama-3.3-70b-versatile")
    return ChatGroq(model=model, temperature=temperature, api_key=os.getenv("GROQ_API_KEY"))
