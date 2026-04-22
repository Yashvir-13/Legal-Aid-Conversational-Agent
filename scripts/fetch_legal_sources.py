from __future__ import annotations

import csv
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

import requests
from huggingface_hub import snapshot_download


ROOT = Path(__file__).resolve().parents[1]
LEGAL_ROOT = ROOT / "data" / "legal_documents"
REPORT_PATH = LEGAL_ROOT / "download_report.json"
TIMEOUT = 120


@dataclass
class DownloadResult:
    category: str
    name: str
    target: str
    status: str
    source: str
    detail: str = ""


PUBLIC_FILES = [
    {
        "category": "statute",
        "name": "Bharatiya Nyaya Sanhita 2023",
        "source": "https://www.mha.gov.in/sites/default/files/2024-04/250883_english_01042024.pdf",
        "target": LEGAL_ROOT / "statutes" / "bns_2023_official_mha.pdf",
    },
    {
        "category": "statute",
        "name": "Bharatiya Sakshya Adhiniyam 2023",
        "source": "https://www.mha.gov.in/sites/default/files/2024-04/250882_english_01042024_0.pdf",
        "target": LEGAL_ROOT / "statutes" / "bsa_2023_official_mha.pdf",
    },
    {
        "category": "statute",
        "name": "Bharatiya Nagarik Suraksha Sanhita 2023",
        "source": "https://www.mha.gov.in/sites/default/files/2024-04/250884_2_english_01042024.pdf",
        "target": LEGAL_ROOT / "statutes" / "bnss_2023_official_mha.pdf",
    },
    {
        "category": "notification",
        "name": "BNS commencement notification",
        "source": "https://www.mha.gov.in/sites/default/files/BhartiyaNyayaSanhita_24022024.pdf",
        "target": LEGAL_ROOT / "gazette_pdfs" / "bns_commencement_notification_2024-02-23.pdf",
    },
    {
        "category": "notification",
        "name": "BSA commencement notification",
        "source": "https://www.mha.gov.in/sites/default/files/BharatiyaSakshyaAdhiniyam_24022024.pdf",
        "target": LEGAL_ROOT / "gazette_pdfs" / "bsa_commencement_notification_2024-02-23.pdf",
    },
    {
        "category": "notification",
        "name": "BNSS commencement notification",
        "source": "https://www.mha.gov.in/sites/default/files/BharatiyaNagarikSurakshaSanhita_24022024.pdf",
        "target": LEGAL_ROOT / "gazette_pdfs" / "bnss_commencement_notification_2024-02-23.pdf",
    },
    {
        "category": "constitution",
        "name": "Constitution of India 2024 English",
        "source": "https://www.legislative.gov.in/static/uploads/2025/07/86f73abe946eaefe5da5707583fa788a.pdf",
        "target": LEGAL_ROOT / "statutes" / "constitution_of_india_2024_english.pdf",
    },
    {
        "category": "constitution",
        "name": "Constitution of India 2024 diglot Hindi-English",
        "source": "https://www.legislative.gov.in/static/uploads/2025/08/cb1b190ea633a1746368ed1fac35fb30.pdf",
        "target": LEGAL_ROOT / "translations" / "constitution_of_india_2024_diglot_hindi_english.pdf",
    },
    {
        "category": "supporting_act",
        "name": "Legal Services Authorities Act 1987",
        "source": "https://www.indiacode.nic.in/bitstream/123456789/10960/1/the_legal_service_authorities_act%2C_1987.pdf",
        "target": LEGAL_ROOT / "statutes" / "legal_services_authorities_act_1987.pdf",
    },
    # {
    #     "category": "supporting_act",
    #     "name": "Digital Personal Data Protection Act 2023",
    #     "source": "https://www.meity.gov.in/writereaddata/files/Digital%20Personal%20Data%20Protection%20Act%202023.pdf",
    #     "target": LEGAL_ROOT / "statutes" / "digital_personal_data_protection_act_2023.pdf",
    # },
    # {
    #     "category": "supporting_act",
    #     "name": "Information Technology Act 2000",
    #     "source": "https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf",
    #     "target": LEGAL_ROOT / "statutes" / "information_technology_act_2000.pdf",
    # },
    {
        "category": "supporting_act",
        "name": "Protection of Women from Domestic Violence Act 2005",
        "source": "https://www.indiacode.nic.in/bitstream/123456789/2021/5/A2005-43.pdf",
        "target": LEGAL_ROOT / "statutes" / "protection_of_women_from_domestic_violence_act_2005.pdf",
    },
    {
        "category": "supporting_act",
        "name": "Juvenile Justice (Care and Protection of Children) Act 2015",
        "source": "https://www.indiacode.nic.in/bitstream/123456789/2148/1/a2016-2.pdf",
        "target": LEGAL_ROOT / "statutes" / "juvenile_justice_act_2015.pdf",
    },
    # {
    #     "category": "supporting_act",
    #     "name": "SC/ST (Prevention of Atrocities) Act 1989",
    #     "source": "https://legislative.gov.in/sites/default/files/A1989-33.pdf",
    #     "target": LEGAL_ROOT / "statutes" / "sc_st_prevention_of_atrocities_act_1989.pdf",
    # },
    # {
    #     "category": "supporting_act",
    #     "name": "NDPS Act 1985",
    #     "source": "https://legislative.gov.in/sites/default/files/A1985-61.pdf",
    #     "target": LEGAL_ROOT / "statutes" / "ndps_act_1985.pdf",
    # },
    {
        "category": "supporting_act",
        "name": "POCSO Act 2012",
        "source": "https://www.indiacode.nic.in/bitstream/123456789/2079/1/AA2012-32.pdf",
        "target": LEGAL_ROOT / "statutes" / "pocso_act_2012.pdf",
    },
    {
        "category": "supporting_act",
        "name": "Motor Vehicles Act 1988",
        "source": "https://www.indiacode.nic.in/bitstream/123456789/9460/1/a1988-59.pdf",
        "target": LEGAL_ROOT / "statutes" / "motor_vehicles_act_1988.pdf",
    },
]


HF_DATASETS = [
    {
        "name": "IndianBailJudgments-1200",
        "repo_id": "SnehaDeshmukh/IndianBailJudgments-1200",
        "target": LEGAL_ROOT / "research_datasets" / "IndianBailJudgments-1200",
        "allow_patterns": [
            "dataset_card.md",
            "indian_bail_judgments.csv",
            "indian_bail_judgments.json",
            "summarized_stats.txt",
            "IndianBailJudgments-1200_PDFS.zip",
        ],
    },
    {
        "name": "Aalap Instruction Dataset",
        "repo_id": "opennyaiorg/aalap_instruction_dataset",
        "target": LEGAL_ROOT / "research_datasets" / "aalap_instruction_dataset",
        "allow_patterns": ["*"],
    },
    {
        "name": "IL-TUR",
        "repo_id": "Exploration-Lab/IL-TUR",
        "target": LEGAL_ROOT / "benchmarks" / "IL-TUR",
        "allow_patterns": ["*"],
    },
]


ACCESS_REQUIRED = [
    {
        "category": "dataset_access",
        "name": "NyayaAnumana corpus",
        "target": str(LEGAL_ROOT / "research_datasets" / "NyayaAnumana"),
        "source": "https://github.com/ShubhamKumarNigam/NyayaAnumana-and-INLegalLlama",
        "detail": "The public repository points to a Google Form for dataset access rather than a direct downloadable corpus.",
    }
]


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def download_file(session: requests.Session, item: dict) -> DownloadResult:
    target = Path(item["target"])
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with session.get(item["source"], timeout=TIMEOUT, stream=True) as response:
            response.raise_for_status()
            with target.open("wb") as handle:
                for chunk in response.iter_content(chunk_size=1024 * 128):
                    if chunk:
                        handle.write(chunk)
        return DownloadResult(
            category=item["category"],
            name=item["name"],
            target=str(target),
            status="downloaded",
            source=item["source"],
        )
    except Exception as exc:
        return DownloadResult(
            category=item["category"],
            name=item["name"],
            target=str(target),
            status="failed",
            source=item["source"],
            detail=str(exc),
        )


def download_hf_dataset(item: dict, token: str | None) -> DownloadResult:
    target = Path(item["target"])
    target.mkdir(parents=True, exist_ok=True)
    try:
        snapshot_download(
            repo_id=item["repo_id"],
            repo_type="dataset",
            local_dir=str(target),
            local_dir_use_symlinks=False,
            allow_patterns=item["allow_patterns"],
            token=token,
        )
        return DownloadResult(
            category="huggingface_dataset",
            name=item["name"],
            target=str(target),
            status="downloaded",
            source=f"https://huggingface.co/datasets/{item['repo_id']}",
        )
    except Exception as exc:
        message = str(exc)
        status = "access_required" if "gated" in message.lower() or "access" in message.lower() or "401" in message or "403" in message else "failed"
        return DownloadResult(
            category="huggingface_dataset",
            name=item["name"],
            target=str(target),
            status=status,
            source=f"https://huggingface.co/datasets/{item['repo_id']}",
            detail=message,
        )


def write_report(results: Iterable[DownloadResult]) -> None:
    payload = [asdict(result) for result in results]
    REPORT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    env = load_env(ROOT / ".env")
    token = env.get("HF_TOKEN")
    if token in {"", "paste_your_huggingface_token_here", "your_huggingface_token_here"}:
        token = None

    results: list[DownloadResult] = []

    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"})

    for item in PUBLIC_FILES:
        results.append(download_file(session, item))

    for item in HF_DATASETS:
        results.append(download_hf_dataset(item, token))

    for item in ACCESS_REQUIRED:
        results.append(
            DownloadResult(
                category=item["category"],
                name=item["name"],
                target=item["target"],
                status="access_required",
                source=item["source"],
                detail=item["detail"],
            )
        )

    write_report(results)

    downloaded = sum(1 for item in results if item.status == "downloaded")
    gated = sum(1 for item in results if item.status == "access_required")
    failed = sum(1 for item in results if item.status == "failed")
    print(f"Downloaded: {downloaded}")
    print(f"Access required: {gated}")
    print(f"Failed: {failed}")
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
