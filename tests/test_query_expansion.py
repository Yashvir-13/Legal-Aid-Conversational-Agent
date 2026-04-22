from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from legal_aid_bot.query_expansion import expand_query  # noqa: E402


def test_fir_expands():
    result = expand_query("tell me about fir")
    assert "First Information Report" in result
    assert "Section 173" in result
    assert "tell me about fir" in result  # original preserved


def test_bail_expands():
    result = expand_query("how to get bail")
    assert "Section 480" in result or "Section 482" in result


def test_no_expansion_for_unrelated():
    query = "what is the weather today"
    result = expand_query(query)
    assert result == query  # no expansion added


def test_multiple_terms_expand():
    result = expand_query("I want to file an fir for domestic violence")
    assert "First Information Report" in result
    assert "Protection of Women" in result


def test_case_insensitive():
    result = expand_query("Tell me about FIR")
    assert "First Information Report" in result


def test_pocso_expands():
    result = expand_query("what is pocso act")
    assert "Protection of Children" in result


def test_motor_accident_expands():
    result = expand_query("motor accident claim")
    assert "Motor Vehicles Act" in result
