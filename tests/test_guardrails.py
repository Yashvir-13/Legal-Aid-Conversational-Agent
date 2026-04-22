from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from legal_aid_bot.guardrails import is_off_topic, should_reject  # noqa: E402
from legal_aid_bot.vector_index import SearchHit  # noqa: E402


# ---------------------------------------------------------------------------
# should_reject — now uses average of top-3 scores
# ---------------------------------------------------------------------------
def test_reject_when_no_hits():
    reject, reason = should_reject([], 0.35)
    assert reject is True
    assert "No supporting material" in reason


def test_reject_when_avg_score_too_low():
    hits = [
        SearchHit(text="a", metadata={}, distance=0.8, score=0.2),
        SearchHit(text="b", metadata={}, distance=0.85, score=0.15),
        SearchHit(text="c", metadata={}, distance=0.9, score=0.1),
    ]
    reject, reason = should_reject(hits, 0.35)
    assert reject is True
    assert "too weak" in reason


def test_accept_when_avg_score_above_threshold():
    hits = [
        SearchHit(text="a", metadata={}, distance=0.3, score=0.7),
        SearchHit(text="b", metadata={}, distance=0.5, score=0.5),
        SearchHit(text="c", metadata={}, distance=0.6, score=0.4),
    ]
    # avg = (0.7 + 0.5 + 0.4) / 3 = 0.533
    reject, reason = should_reject(hits, 0.35)
    assert reject is False
    assert reason == ""


def test_single_strong_hit_with_weak_companions():
    """Even if top hit is strong, weak companions can lower the average below threshold."""
    hits = [
        SearchHit(text="a", metadata={}, distance=0.2, score=0.8),
        SearchHit(text="b", metadata={}, distance=0.9, score=0.1),
        SearchHit(text="c", metadata={}, distance=0.95, score=0.05),
    ]
    # avg = (0.8 + 0.1 + 0.05) / 3 ≈ 0.317
    reject, reason = should_reject(hits, 0.35)
    assert reject is True


def test_single_hit_uses_its_own_score():
    hits = [SearchHit(text="a", metadata={}, distance=0.3, score=0.7)]
    reject, reason = should_reject(hits, 0.35)
    assert reject is False


# ---------------------------------------------------------------------------
# is_off_topic
# ---------------------------------------------------------------------------
def test_off_topic_rejects_weather():
    assert is_off_topic("what is the weather today") is True


def test_off_topic_allows_legal_query():
    assert is_off_topic("how to file an FIR") is False


def test_off_topic_allows_bail_question():
    assert is_off_topic("bail procedure for theft") is False


def test_off_topic_rejects_recipe():
    assert is_off_topic("how to bake a chocolate cake") is True


def test_off_topic_allows_constitution():
    assert is_off_topic("fundamental rights under the constitution") is False


def test_off_topic_allows_domestic_violence():
    assert is_off_topic("domestic violence protection") is False
