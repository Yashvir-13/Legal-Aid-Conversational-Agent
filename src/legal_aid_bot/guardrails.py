from __future__ import annotations

import re

from legal_aid_bot.vector_index import SearchHit


LEGAL_DISCLAIMER = (
    "This chatbot provides legal information and draft assistance, not legal advice. "
    "Please have a qualified lawyer or legal aid professional review any important action."
)

# ---------------------------------------------------------------------------
# Off-topic detection
# ---------------------------------------------------------------------------
_LEGAL_KEYWORDS = {
    "law", "legal", "act", "section", "article", "court", "judge", "bail",
    "fir", "police", "arrest", "crime", "offence", "offense", "murder",
    "theft", "robbery", "fraud", "complaint", "petition", "writ", "habeas",
    "constitution", "fundamental", "rights", "bns", "bnss", "bsa", "ipc",
    "crpc", "evidence", "witness", "testimony", "trial", "verdict",
    "sentence", "punishment", "penalty", "fine", "imprisonment", "custody",
    "warrant", "summons", "magistrate", "advocate", "lawyer", "attorney",
    "plaintiff", "defendant", "accused", "victim", "prosecution",
    "affidavit", "notice", "divorce", "maintenance", "alimony", "dowry",
    "domestic", "violence", "pocso", "juvenile", "minor", "child",
    "motor", "vehicle", "accident", "insurance", "compensation",
    "property", "landlord", "tenant", "rent", "agreement", "contract",
    "tax", "gst", "income", "rti", "information", "passport", "visa",
    "cyber", "defamation", "cheating", "kidnapping", "rape", "sexual",
    "harassment", "stalking", "reservation", "caste", "sc", "st",
    "obc", "pil", "ngo", "tribunal", "appeal", "supreme", "high",
    "district", "sessions", "chargesheet", "remand", "cognizable",
    "non-cognizable", "bailable", "non-bailable", "anticipatory",
    "surety", "bond", "parole", "probation", "extradition",
    "draft", "rental", "stamp", "notary", "deed", "heir", "will",
    "succession", "intestate", "probate", "guardian", "adoption",
}


def is_off_topic(query: str) -> bool:
    """Return True if the query has no apparent legal relevance."""
    words = set(re.findall(r"[a-zA-Z]+", query.lower()))
    return not words.intersection(_LEGAL_KEYWORDS)


# ---------------------------------------------------------------------------
# Rejection logic
# ---------------------------------------------------------------------------
def should_reject(hits: list[SearchHit], min_relevance_score: float) -> tuple[bool, str]:
    if not hits:
        return True, "No supporting material was retrieved from the verified knowledge base."

    # Use the average of top-3 scores (or fewer if less than 3 hits)
    top_scores = [h.score for h in hits[:3]]
    avg_score = sum(top_scores) / len(top_scores)

    if avg_score < min_relevance_score:
        return True, (
            f"The retrieved material is too weak to support a grounded answer "
            f"(avg relevance {avg_score:.3f} < {min_relevance_score})."
        )

    return False, ""
