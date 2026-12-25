"""Saving and loading analyses, through the API, with no LLM calls.

Uses a throwaway SQLite file unless TEST_DATABASE_URL points somewhere else.
"""

import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

# These tests drop the tables, so refuse anything that isn't clearly a test database.
if "TEST_DATABASE_URL" in os.environ and not os.environ["TEST_DATABASE_URL"].split("?")[0].endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL must name a database ending in _test")
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["ARIZE_API_KEY"] = ""  # no tracing from tests

import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.data.schemas import InvestorContext, QualBreakdown, QuantBreakdown, RedTeamReport, StockScore
from backend.db import store
from backend.db.models import Base

PROFILE = {"market": "us", "risk_appetite": "moderate", "budget": 10000, "style": "growth", "sectors": ["technology"]}


def _drop_tables():
    engine = store._sessions().kw["bind"]
    Base.metadata.drop_all(engine)
    engine.dispose()
    store._sessions.cache_clear()


@pytest.fixture(scope="module", autouse=True)
def leave_nothing_behind():
    yield
    _drop_tables()


def _stock(ticker, score, red_team=True):
    return StockScore(
        ticker=ticker,
        company_name=f"{ticker} Inc",
        quant=QuantBreakdown(score=score, pe_ratio=20.5, reasoning="₹ and “quotes”"),
        qual=QualBreakdown(score=score),
        final_score=score,
        red_team=RedTeamReport(ticker=ticker, thesis_fragility=4.5, key_risks=["a", "b"]) if red_team else None,
    )


@pytest.fixture
def client(monkeypatch):
    class FakeWorkflow:
        def invoke(self, state):
            return {
                "investor_context": InvestorContext(summary="A growth investor", profile=state["profile"]),
                "tickers": ["BBB", "AAA"],
                "final_ranking": [_stock("AAA", 8.5), _stock("BBB", 6.0, red_team=False)],
            }

    monkeypatch.setattr(main, "_workflow", FakeWorkflow())
    return TestClient(main.app)


def test_saved_run_reopens_exactly_as_shown(client):
    shown = client.post("/analyze", json=PROFILE).json()
    assert shown["analysis_id"]
    assert client.get(f"/analyses/{shown['analysis_id']}").json() == shown


def test_list_is_newest_first_with_ranked_tickers(client):
    first, second = (client.post("/analyze", json=PROFILE).json()["analysis_id"] for _ in range(2))
    rows = client.get("/analyses").json()
    assert [r["id"] for r in rows[:2]] == [second, first]
    assert rows[0]["tickers"] == ["AAA", "BBB"]
    assert rows[0]["top_score"] == 8.5
    assert rows[0]["created_at"].endswith(("Z", "+00:00"))


def test_unknown_analysis_is_404(client):
    assert client.get("/analyses/99999999").status_code == 404


def test_result_is_still_returned_when_saving_fails(client, monkeypatch):
    def broken(_):
        raise RuntimeError("database down")

    monkeypatch.setattr(store, "save_analysis", broken)
    response = client.post("/analyze", json=PROFILE)
    assert response.status_code == 200
    assert response.json()["analysis_id"] is None
    assert len(response.json()["rankings"]) == 2


def test_times_are_utc_whichever_database_returned_them():
    utc = datetime(2026, 12, 25, 17, 0, tzinfo=timezone.utc)
    from_postgres = utc.astimezone(timezone(timedelta(hours=8)))
    from_sqlite = utc.replace(tzinfo=None)
    for value in (from_postgres, from_sqlite):
        assert store._utc(value).isoformat() == "2026-12-25T17:00:00+00:00"


def test_simultaneous_first_requests_create_tables_once():
    for _ in range(10):  # a race, so give it several chances to show up
        _drop_tables()
        with ThreadPoolExecutor(8) as pool:
            assert list(pool.map(lambda _: store.list_analyses(), range(8))) == [[]] * 8
