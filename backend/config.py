"""Environment configuration and constants."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load the .env that sits at the project root (next to pyproject.toml), resolved
# relative to THIS file — not the current working directory. Bare load_dotenv()
# only searches the cwd, so traces silently failed when uvicorn was launched
# from anywhere other than the project root.
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_ENV_PATH)

# --- Groq (single provider for all agents) ---
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"

# --- Arize observability (optional; needs BOTH key + space_id, else skipped) ---
ARIZE_API_KEY: str = os.getenv("ARIZE_API_KEY", "")
ARIZE_SPACE_ID: str = os.getenv("ARIZE_SPACE_ID", "")

# Model routing
MODEL_QUANT: str = "qwen/qwen3-32b"            # quant agent: structured financial reasoning
MODEL_OTHER: str = "llama-3.3-70b-versatile"   # all other agents

# --- Pipeline constants ---
NUM_PICKS: int = 5   # stock-picker selects this many tickers

# --- API ---
ALLOWED_ORIGINS: list[str] = [
    "http://localhost:5173",   # Vite dev server (Phase 3 frontend)
    "http://localhost:3000",
]
