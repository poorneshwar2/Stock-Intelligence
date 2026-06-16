"""OpenTelemetry tracing to Arize AX cloud (Phase 4).

Uses `arize.otel.register()`, which is the integration Arize AX expects: it takes
the Space ID + API key and internally routes spans to Arize's OTLP collector
(https://otlp.arize.com/v1) with the correct headers. (The earlier
phoenix.otel.register + raw x-auth-token approach silently dropped traces on
Arize AX — Arize AX needs the space_id.)

The OpenAI auto-instrumentor hooks every Groq LLM call (Groq uses the OpenAI
SDK), so individual LLM spans appear automatically nested under each agent span.

Tracing is OPTIONAL: it requires BOTH ARIZE_API_KEY and ARIZE_SPACE_ID. If
either is missing we log a warning and the pipeline runs normally without
exporting traces. `init_observability()` must run BEFORE any OpenAI/Groq client
is constructed so the instrumentor can patch the SDK.

Traces appear at app.arize.com under the `stock-intel` project, which Arize
auto-creates when the first span arrives.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from opentelemetry import trace

# init_observability() runs at the very top of main.py, BEFORE backend.config is
# imported — so we cannot rely on config.py to have loaded .env yet. Load it here,
# by absolute path (next to pyproject.toml), so the env vars are present
# regardless of import order or current working directory.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

logger = logging.getLogger("stock-intel.observability")

PROJECT_NAME = "stock-intel"

_INITIALIZED = False


def init_observability() -> bool:
    """Set up Arize AX tracing + OpenAI auto-instrumentation.

    Returns True if tracing was registered, False if skipped (missing creds /
    error). Safe to call more than once — subsequent calls are no-ops.
    """
    global _INITIALIZED
    if _INITIALIZED:
        return True

    api_key = os.getenv("ARIZE_API_KEY", "")
    space_id = os.getenv("ARIZE_SPACE_ID", "")

    if not api_key or not space_id:
        missing = ", ".join(
            n for n, v in (("ARIZE_API_KEY", api_key), ("ARIZE_SPACE_ID", space_id)) if not v
        )
        logger.warning(
            "Observability disabled — missing %s. The pipeline runs normally but "
            "no traces are exported. Set both ARIZE_API_KEY and ARIZE_SPACE_ID in "
            ".env to enable Arize tracing.",
            missing,
        )
        return False

    try:
        from arize.otel import register
        from openinference.instrumentation.openai import OpenAIInstrumentor

        # register() returns a tracer provider and routes to Arize's collector
        # internally — no endpoint argument is passed.
        tracer_provider = register(
            space_id=space_id,
            api_key=api_key,
            project_name=PROJECT_NAME,
        )
        # Must run before any Groq/OpenAI client is created. Bind to the same
        # provider so LLM spans nest under our agent spans.
        OpenAIInstrumentor().instrument(tracer_provider=tracer_provider)
        _INITIALIZED = True
        logger.info("Arize observability initialized — traces -> project '%s'.", PROJECT_NAME)
        return True
    except Exception as e:  # never let tracing setup break the app
        logger.warning("Failed to initialize Arize observability (%s) — continuing without tracing.", e)
        return False


def get_tracer():
    """Return the 'stock-intel' tracer.

    If tracing was never initialized, this returns OpenTelemetry's no-op tracer,
    so span context managers in the nodes are safe to use unconditionally.
    """
    return trace.get_tracer("stock-intel")
