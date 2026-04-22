from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from legal_aid_bot.rag_service import LegalAidService  # noqa: E402
from legal_aid_bot.settings import get_settings  # noqa: E402


def main() -> None:
    service = LegalAidService(get_settings())
    result = service.rebuild_index()
    print(json.dumps(result.model_dump(), indent=2))


if __name__ == "__main__":
    main()

