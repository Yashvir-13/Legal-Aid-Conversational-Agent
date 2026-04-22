from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from legal_aid_bot.drafting import generate_draft  # noqa: E402
from legal_aid_bot.schemas import DraftRequest  # noqa: E402


def test_generate_affidavit():
    request = DraftRequest(
        document_type="affidavit",
        fields={
            "deponent_name": "Asha Sharma",
            "address": "Pune",
            "facts": "1. The applicant seeks certified copies.\n2. The records were requested on time.",
            "purpose": "supporting an application",
            "place": "Pune",
            "date": "19 April 2026",
        },
    )

    result = generate_draft(request)

    assert "Asha Sharma" in result.body
    assert result.document_type == "affidavit"

