# Legal Documents Folder Guide

This folder is the ground-truth source area for the legal chatbot. Keep only authoritative or carefully curated material here.

## Folder Layout

- `statutes/`: cleaned machine-readable laws in CSV or JSON
- `gazette_pdfs/`: official Gazette PDFs and original statutory PDFs
- `judgments/`: curated judgments and case-law datasets
- `research_datasets/`: downloaded dataset repositories and benchmark corpora
- `benchmarks/`: evaluation datasets and benchmark-specific files
- `forms_and_templates/`: affidavit, notice, complaint, bail, and agreement templates
- `translations/`: trusted translations for multilingual support
- `ocr_inbox/`: scanned PDFs waiting for OCR and cleanup

## Priority 1: Must-Have Core Legal Sources

These are the minimum documents you should collect first.

### 1. New Criminal Laws (official text + structured version)

Keep both the original PDF and a clean structured copy for each:

- Bharatiya Nyaya Sanhita, 2023 (`BNS`)
- Bharatiya Nagarik Suraksha Sanhita, 2023 (`BNSS`)
- Bharatiya Sakshya Adhiniyam, 2023 (`BSA`)

Recommended files:

- official Gazette or India Code PDF
- cleaned `.json`
- cleaned `.csv`
- metadata file with source URL, publication date, and version date

### 2. Commencement / enforcement notifications

Keep the official notifications that brought the new criminal laws into force in July 2024.

Recommended files:

- Gazette notification PDFs
- a small metadata note describing effective dates

### 3. Constitution of India

Keep a current official copy because many citizen-rights and criminal-procedure questions depend on constitutional rights.

Recommended files:

- latest official PDF
- if possible, article-wise structured JSON/CSV

### 4. High-value supporting bare acts for legal aid

These are not optional if you want the chatbot to answer realistic citizen questions safely:

- Legal Services Authorities Act, 1987
- Digital Personal Data Protection Act, 2023
- Information Technology Act, 2000
- Protection of Women from Domestic Violence Act, 2005
- Juvenile Justice (Care and Protection of Children) Act, 2015
- Scheduled Castes and Scheduled Tribes (Prevention of Atrocities) Act, 1989
- Narcotic Drugs and Psychotropic Substances Act, 1985
- Protection of Children from Sexual Offences Act, 2012
- Motor Vehicles Act, 1988

If your first version is focused strictly on criminal-law help, prioritize the first five of these after BNS/BNSS/BSA.

## Priority 2: Research and Retrieval Datasets

Place or link curated datasets here after verifying their license and provenance:

- Aalap instructions dataset
- NyayaAnumana corpus
- IndianBailJudgments-1200
- AIBE benchmark data
- IL-TUR evaluation material

For each dataset, keep:

- raw download
- license or usage terms
- a short note on fields, split, and preprocessing status

## Priority 3: Templates for Assisted Drafting

Add reusable, reviewable templates for:

- affidavits
- legal notices
- rental agreements
- police complaints
- bail application drafts
- consumer complaint drafts

Every template should include:

- jurisdiction or state notes if relevant
- placeholders clearly marked
- disclaimer that human review is required

## Priority 4: Multilingual and OCR Inputs

Add source material for Hindi and other Indian-language support:

- trusted bilingual statutes or summaries
- legal glossary files for English-Hindi and other target languages
- scanned district-level notices or forms that need OCR

## Automated Fetching

The script `scripts/fetch_legal_sources.py` downloads the official public PDFs and any Hugging Face datasets that are publicly accessible with your current token permissions.

The script also records:

- successful downloads
- gated or access-controlled resources
- failed URLs that may need a retry

## Naming Convention

Use stable, searchable names such as:

- `bns_2023_official_gazette.pdf`
- `bns_2023_sections_clean.json`
- `constitution_of_india_latest.pdf`
- `bnss_commencement_notification_2024-07-01.pdf`

## Minimum Metadata To Track

For every source document, record:

- title
- short code (`BNS`, `BNSS`, `BSA`, etc.)
- source URL
- issuing authority
- publication date
- effective date
- language
- file type
- whether it is official, curated, translated, or OCR-derived

Use the `source_manifest.csv` file in this folder to track this consistently.
