"""Central configuration for CampusOS."""

import os
from functools import lru_cache

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

if load_dotenv:
    load_dotenv()


def _groq_chat_url() -> str:
    url = os.getenv("GROQ_URL", "https://api.groq.com/openai/v1/chat/completions").rstrip("/")
    if url.endswith("/chat/completions"):
        return url
    return f"{url}/chat/completions"


class Settings:
    app_name: str = "CampusOS"
    app_version: str = "2.1.0"
    debug: bool = os.getenv("CAMPUSOS_DEBUG", "false").lower() == "true"
    log_level: str = os.getenv("CAMPUSOS_LOG_LEVEL", "INFO").upper()

    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")

    groq_fast_model: str = os.getenv("GROQ_FAST_MODEL", "llama3-8b-8192")
    groq_deep_model: str = os.getenv("GROQ_DEEP_MODEL", "llama3-8b-8192")
    groq_fallback_model: str = os.getenv("GROQ_FALLBACK_MODEL", "llama3-8b-8192")
    groq_model_options: list[str] = [
        m.strip()
        for m in os.getenv(
            "GROQ_MODEL_OPTIONS",
            "llama-3.1-8b-instant,llama3-8b-8192,gemma2-9b-it,mixtral-8x7b-32768,llama-3.3-70b-versatile",
        ).split(",")
        if m.strip()
    ]
    use_large_model: bool = os.getenv("CAMPUSOS_USE_LARGE_MODEL", "false").lower() == "true"
    demo_mode: bool = os.getenv("CAMPUSOS_DEMO_MODE", "false").lower() == "true"
    groq_url: str = _groq_chat_url()

    max_prompt_chars: int = int(os.getenv("CAMPUSOS_MAX_PROMPT_CHARS", "12000"))
    agent_stagger_seconds: float = float(os.getenv("CAMPUSOS_AGENT_STAGGER", "1.5"))
    cache_ttl_seconds: int = int(os.getenv("CAMPUSOS_CACHE_TTL", "300"))

    chroma_path: str = os.getenv("CAMPUSOS_CHROMA_PATH", "./campusos_memory")

    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
