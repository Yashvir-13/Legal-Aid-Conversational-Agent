"""Query expansion with Indian legal synonyms.

Maps common colloquial terms to their formal statutory equivalents so the
embedding model can retrieve relevant sections even when the user's
language differs from legislative text.
"""
from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Synonym table: colloquial term → formal expansions
# Each value is appended to the user query before embedding so that the
# vector search can bridge the vocabulary gap.
# ---------------------------------------------------------------------------
LEGAL_SYNONYMS: dict[str, str] = {
    # Criminal procedure (BNSS)
    "fir": "First Information Report information in cognizable cases Section 173 BNSS police complaint registration",
    "zero fir": "Zero FIR any police station jurisdiction Section 173 BNSS transfer",
    "e-fir": "electronic FIR e-FIR online complaint Section 173 BNSS electronic communication",
    "chargesheet": "charge sheet police report Section 193 BNSS final report investigation",
    "bail": "bail bond surety release Section 480 Section 482 BNSS non-bailable bailable",
    "anticipatory bail": "anticipatory bail direction for grant of bail apprehending arrest Section 482 BNSS",
    "arrest": "arrest without warrant cognizable offence Section 35 Section 36 BNSS apprehension",
    "remand": "remand judicial custody police custody Section 187 BNSS magistrate detention",
    "search warrant": "search warrant Section 185 BNSS premises inspection seizure",
    "summons": "summons notice to appear Section 64 BNSS court appearance",
    "cognizable": "cognizable offence police arrest without warrant Section 2 BNSS",
    "non-cognizable": "non-cognizable offence complaint magistrate permission Section 2 BNSS",

    # Substantive criminal law (BNS)
    "murder": "murder culpable homicide Section 101 Section 103 BNS death intention",
    "theft": "theft dishonest intention movable property Section 303 BNS",
    "robbery": "robbery theft extortion force Section 309 BNS",
    "kidnapping": "kidnapping abduction Section 137 Section 138 BNS minor lawful guardian",
    "dowry": "dowry death dowry prohibition Section 80 BNS cruelty husband relatives",
    "rape": "rape sexual assault Section 63 Section 64 BNS consent woman",
    "cheating": "cheating fraud dishonest inducement Section 318 BNS deception",
    "defamation": "defamation imputation reputation Section 356 BNS libel slander",
    "assault": "assault criminal force Section 130 Section 131 BNS hurt grievous",
    "organized crime": "organised crime continuing unlawful activity Section 111 BNS syndicate",
    "mob lynching": "mob lynching murder group Section 103 BNS",
    "terrorism": "terrorist act Section 113 BNS",

    # Evidence (BSA)
    "evidence": "evidence proof witness testimony Section BSA Bharatiya Sakshya Adhiniyam",
    "confession": "confession admission accused statement Section BSA",
    "electronic evidence": "electronic record digital evidence Section 63 BSA certificate",
    "dying declaration": "dying declaration statement cause of death Section 26 BSA",

    # Constitutional and fundamental rights
    "fundamental rights": "fundamental rights Part III Constitution Article 14 19 21 equality freedom life liberty",
    "right to life": "right to life personal liberty Article 21 Constitution",
    "habeas corpus": "habeas corpus writ Article 32 Article 226 unlawful detention",
    "pil": "public interest litigation PIL Article 32 226 Supreme Court High Court",
    "free legal aid": "free legal aid Section 12 Legal Services Authorities Act Article 39A Constitution",

    # Common legal actions
    "complaint": "complaint police station FIR Section 173 BNSS cognizable offence",
    "divorce": "divorce dissolution marriage Hindu Marriage Act Special Marriage Act mutual consent",
    "maintenance": "maintenance alimony Section 125 CrPC Section 144 BNSS wife children parents",
    "custody": "custody child guardian welfare minor Juvenile Justice Act",
    "domestic violence": "domestic violence Protection of Women Domestic Violence Act 2005 protection order",
    "pocso": "POCSO Protection of Children from Sexual Offences Act 2012 child sexual abuse",
    "juvenile": "juvenile child conflict law Juvenile Justice Act 2015 child in need of care",
    "motor accident": "motor accident claim tribunal compensation Motor Vehicles Act 1988 third party insurance",
    "hit and run": "hit and run motor accident Section 161 Motor Vehicles Act compensation",
    "drunk driving": "drunk driving intoxication Section 185 Motor Vehicles Act penalty",
    "cyber crime": "cyber crime information technology hacking identity theft online fraud",
    "stalking": "stalking Section 78 BNS following monitoring woman",
    "sexual harassment": "sexual harassment workplace Section 75 BNS unwelcome physical contact",
}

# Pre-compile a regex for each synonym key for word-boundary matching
_COMPILED_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(rf"\b{re.escape(key)}\b", re.IGNORECASE), expansion)
    for key, expansion in LEGAL_SYNONYMS.items()
]


def expand_query(query: str) -> str:
    """Return the original query with matched legal synonym expansions appended.

    The original query is always preserved verbatim.  Expansions are
    concatenated at the end so the embedding model captures both the
    user's natural language *and* the formal statutory vocabulary.
    """
    expansions: list[str] = []
    for pattern, expansion in _COMPILED_PATTERNS:
        if pattern.search(query):
            expansions.append(expansion)

    if not expansions:
        return query

    expanded = f"{query}  {' '.join(expansions)}"
    logger.debug("Query expanded: %r → %r", query, expanded)
    return expanded
