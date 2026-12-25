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

# --- OpenAI (single provider for all agents) ---
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

# --- Arize observability (optional; needs BOTH key + space_id, else skipped) ---
ARIZE_API_KEY: str = os.getenv("ARIZE_API_KEY", "")
ARIZE_SPACE_ID: str = os.getenv("ARIZE_SPACE_ID", "")

# Model routing — override either one in .env to switch models without code changes
MODEL_REASONING: str = os.getenv("MODEL_REASONING", "gpt-6-luna")  # quant, qual, red_team
MODEL_BASIC: str = os.getenv("MODEL_BASIC", "gpt-6-luna")          # personal, stock_picker

# --- Database ---
# Default: a local SQLite file, so nothing has to be running during development.
# On the Mac Mini, .env points this at the shared Postgres.
DATABASE_URL: str = os.getenv("DATABASE_URL") or f"sqlite:///{_ENV_PATH.parent / 'stock_intel.db'}"
if DATABASE_URL.startswith("postgresql://"):  # use the psycopg 3 driver
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

# --- Pipeline constants ---
NUM_PICKS: int = 5   # stock-picker selects this many tickers

# --- API ---
ALLOWED_ORIGINS: list[str] = [
    "http://localhost:5173",   # Vite dev server (Phase 3 frontend)
    "http://localhost:3000",
]
