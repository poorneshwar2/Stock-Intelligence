"""OpenAI LLM client — single provider for all agents.

The scoring agents (quant, qual, red_team) use MODEL_REASONING with medium
reasoning effort; the lighter agents (personal, stock_picker) use MODEL_BASIC
with low effort. Both models are set in backend/config.py.

Helpers provided:
  - load_prompt(name)      -> read a system prompt from backend/prompts/<name>.md
  - chat(agent, ...)       -> one chat completion, returns text
  - chat_json(agent, ...)  -> chat + robust JSON extraction, retry once on failure
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Optional

from openai import OpenAI

from backend.config import MODEL_BASIC, MODEL_REASONING, OPENAI_API_KEY

# Agents whose job is judgement; they get the reasoning model and more effort.
_REASONING_AGENTS = {"quant", "qual", "red_team"}

_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


@lru_cache(maxsize=1)
def _client() -> OpenAI:
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is not set. Copy .env.example to .env and fill it in.")
    return OpenAI(api_key=OPENAI_API_KEY)


@lru_cache(maxsize=16)
def load_prompt(name: str) -> str:
    """Load a system prompt markdown file by stem (e.g. 'quant_analyst')."""
    path = _PROMPTS_DIR / f"{name}.md"
    return path.read_text(encoding="utf-8")


def model_for(agent: str) -> str:
    """Scoring agents -> MODEL_REASONING; everything else -> MODEL_BASIC."""
    return MODEL_REASONING if agent in _REASONING_AGENTS else MODEL_BASIC


def chat(agent: str, system: str, user: str, **kwargs) -> str:
    """Run a chat completion and return the message text.

    GPT-6 Luna rejects a custom temperature, so reasoning effort is set instead.
    """
    resp = _client().chat.completions.create(
        model=model_for(agent),
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        reasoning_effort="medium" if agent in _REASONING_AGENTS else "low",
        **kwargs,
    )
    return resp.choices[0].message.content or ""


def _extract_json(text: str) -> Optional[dict | list]:
    """Pull the first JSON object/array out of an LLM response.

    Handles ```json fences, leading prose, and (for local thinking models like Qwen)
    <think>...</think> blocks before the JSON.
    """
    if not text:
        return None
    # Strip <think> blocks (Qwen3 thinking mode)
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    # Strip code fences
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL)
    candidate = fenced.group(1) if fenced else text
    candidate = candidate.strip()

    # Try direct parse first
    try:
        return json.loads(candidate)
    except Exception:
        pass

    # Fall back to the first balanced {...} or [...] span
    for opener, closer in (("{", "}"), ("[", "]")):
        start = candidate.find(opener)
        end = candidate.rfind(closer)
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(candidate[start : end + 1])
            except Exception:
                continue
    return None


def chat_json(
    agent: str,
    system: str,
    user: str,
    *,
    retries: int = 1,
) -> Optional[dict | list]:
    """Chat and return parsed JSON. Retries `retries` times on malformed output.

    Returns None if every attempt fails to yield parseable JSON — callers must
    handle this by falling back to a default value.
    """
    attempts = retries + 1
    last_text = ""
    for i in range(attempts):
        try:
            last_text = chat(agent, system, user)
        except Exception:
            # Network / API error — treat like a parse failure and retry.
            if i == attempts - 1:
                return None
            continue
        parsed = _extract_json(last_text)
        if parsed is not None:
            return parsed
        # Nudge the model toward strict JSON on the retry.
        user = (
            f"{user}\n\nYour previous reply was not valid JSON. "
            f"Respond with ONLY a single valid JSON value, no prose, no markdown."
        )
    return None
