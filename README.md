# NyayaBot — AI-Powered Legal Aid Chatbot

An intelligent legal information chatbot for Indian law, built with a **Retrieval-Augmented Generation (RAG)** pipeline. NyayaBot provides grounded answers by searching through indexed Indian statutes, codes, and legal documents — never inventing information.

---

## How It Works

NyayaBot follows a classic **Retrieve → Ground → Generate** architecture. Instead of relying on an LLM's parametric memory (which hallucinates legal details), every answer is anchored to passages retrieved from verified legal documents that you control.

```
User Query
    │
    ├─── Off-topic filter (keyword classifier) ──► Instant rejection if non-legal
    │
    ▼
Query Expansion
    │   "FIR" → "First Information Report Section 173 BNSS police complaint"
    ▼
Embedding (all-MiniLM-L6-v2, 384-dim)
    │
    ▼
Vector Search (ChromaDB, cosine similarity, top-K=6)
    │
    ├─── Relevance Check (avg top-3 score ≥ 0.35) ──► Rejected if too weak
    │
    ▼
Prompt Assembly
    │   System prompt + conversation history + retrieved context + user query
    ▼
LLM Generation (Qwen2.5-72B-Instruct via HF Inference API)
    │
    ├─── Fallback: extractive summary from top hits if API unavailable
    │
    ▼
Response + Citations + Disclaimer
```

---

## The RAG Pipeline — In Depth

### 1. Document Ingestion & Validation

The system ingests legal documents from organized source folders, supporting **PDF, CSV, JSON, TXT, and Markdown** formats. Each format has a dedicated loader:

| Format  | Loader | What it produces |
|---------|--------|------------------|
| PDF     | `pypdf.PdfReader` | One `SourceDocument` per page, with page number metadata |
| CSV     | `pandas.read_csv` | One `SourceDocument` per row, with column values joined |
| JSON    | `json.loads` + recursive flattening | One `SourceDocument` per record |
| TXT/MD  | Direct file read | One `SourceDocument` for the entire file |

Before a PDF is even opened, a **magic-bytes check** (`%PDF-` header) catches corrupt downloads and misnamed HTML files. After loading, a **content-hash deduplication** step (MD5 over the full text) removes any identical documents that appear across multiple files — common when the same statute is in both a gazette PDF and a standalone copy.

### 2. Section-Aware Chunking

Legal texts have strong structural markers (`Section 42.`, `CHAPTER IV`, `Article 21`) that should be respected during chunking. NyayaBot uses a **two-tier chunking strategy**:

1. **Structure detection** — For PDF documents, the chunker tries three regex patterns (Section, Chapter, Article boundaries). If at least 2 segments are found, the text is split at those boundaries.
2. **Sliding window** — Each structural segment (or the whole document if no structure was found) is then subdivided into overlapping word-count windows (default: 220 words with 50-word overlap).

This produces chunks that align with legal provisions rather than cutting mid-sentence or mid-section. For example, Section 173 of BNSS stays as one coherent chunk about FIR registration, rather than being split across two fragments that each lack context.

### 3. Embedding Model

Embeddings are generated using **`sentence-transformers/all-MiniLM-L6-v2`**, a compact 384-dimensional model (~90MB) that runs locally with no API calls required. It was chosen for:

- **Zero-cost** — No API credits needed for embedding; works entirely offline
- **Speed** — Embeds thousands of chunks in seconds on CPU
- **Quality** — Strong performance on semantic similarity benchmarks despite its small size
- **Normalization** — Embeddings are L2-normalized for cosine similarity search

The system also supports an **HF API embedding mode** (configurable via `embedding_backend`), which can be useful for environments where local GPU acceleration isn't available and API latency is acceptable.

### 4. Vector Index (ChromaDB)

Chunks and their embeddings are stored in a **ChromaDB** persistent collection. During a chat query:

1. The user's (expanded) query is embedded into a 384-dim vector
2. ChromaDB performs a **cosine similarity search** and returns the top-K nearest chunks (default K=6)
3. Each hit includes its text, metadata (source file, page number, title), and a cosine distance converted to a relevance score (`score = 1 - distance`)

The collection name, top-K value, and persistence directory are all configurable via environment variables or `settings.py`.

### 5. Query Expansion

A critical challenge in legal information retrieval is the **vocabulary gap**: users ask about "FIR" or "bail", but the statutes use formal language like "information in cognizable cases under Section 173 of the Bharatiya Nagarik Suraksha Sanhita". A simple cosine search over these mismatched vocabularies produces poor retrieval.

NyayaBot bridges this gap with a **pre-retrieval query expansion** module containing 60+ Indian legal synonym mappings:

```
User Query                     Expanded Query (sent to embedding model)
─────────────────────────────────────────────────────────────────────
"tell me about fir"     →     "tell me about fir  First Information
                               Report information in cognizable cases
                               Section 173 BNSS police complaint
                               registration"

"domestic violence"     →     "domestic violence  Protection of Women
                               Domestic Violence Act 2005 protection
                               order"

"how to get bail"       →     "how to get bail  bail bond surety
                               release Section 480 Section 482 BNSS
                               non-bailable bailable"
```

The original query is always preserved verbatim — expansions are **appended** so the embedding captures both the user's natural language and the formal statutory vocabulary. The expansion module covers:

- **Criminal procedure (BNSS)** — FIR, zero FIR, e-FIR, chargesheet, bail, anticipatory bail, arrest, remand, search warrant, summons, cognizable/non-cognizable offences
- **Substantive criminal law (BNS)** — Murder, theft, robbery, kidnapping, dowry, rape, cheating, defamation, assault, organized crime, mob lynching, terrorism
- **Evidence (BSA)** — Confession, electronic evidence, dying declaration
- **Constitutional rights** — Fundamental rights, right to life, habeas corpus, PIL, free legal aid
- **Special acts** — POCSO, juvenile justice, motor vehicle claims, hit-and-run, drunk driving, cyber crime, stalking, sexual harassment, domestic violence, divorce, maintenance

### 6. LLM Generation

Answers are generated using **Qwen/Qwen2.5-72B-Instruct** via the Hugging Face Inference API. The model was chosen because:

- **Free tier availability** — Supported on HF Inference Providers without requiring a paid plan
- **Strong instruction following** — Reliably adheres to the grounding constraint ("answer only from the supplied context")
- **Quality** — 72B parameters produce detailed, well-structured legal explanations

The LLM receives a carefully constructed prompt with three components:

1. **System prompt** — Establishes the persona ("You are an Indian legal information assistant"), enforces grounding rules ("Do not invent statutes, sections, facts"), and sets the tone ("Use plain language. Mention practical next steps without presenting them as formal legal advice")
2. **Conversation history** — Up to 4 previous Q&A turns for multi-turn coherence
3. **User prompt** — The original query + all retrieved context passages with source labels and relevance scores, followed by the generation instruction

**Fallback mechanism**: When the HF API is unavailable (rate limits, timeouts, outages), the system automatically falls back to an **extractive grounded summary** — it formats the top retrieved passages directly as bullet points without LLM rewriting. This ensures the user always gets *something* useful, even without generation.

### 7. Guardrails & Safety

NyayaBot implements multiple safety layers:

#### Off-Topic Detection
Before any embedding or retrieval, the query is checked against a **140+ word legal keyword dictionary**. If no legal-relevant word is found (e.g., "how to bake a cake"), the query is instantly rejected with a helpful message suggesting legal topics to ask about. This prevents unnecessary compute and API calls.

#### Relevance Rejection
After retrieval, the system computes the **average relevance score of the top 3 hits** (not just the single best). If this average falls below a configurable threshold (default: 0.35), the answer is rejected with an honest "I don't know based on the verified materials" response and the reason is returned to the user. Using the top-3 average prevents a single lucky partial match from producing low-quality answers.

#### Legal Disclaimer
Every response — whether accepted, rejected, or fallback — includes a mandatory disclaimer: *"This chatbot provides legal information and draft assistance, not legal advice. Please have a qualified lawyer or legal aid professional review any important action."*

#### Rate Limiting
An in-memory token-bucket rate limiter enforces **10 requests per minute per IP address** on the `/chat` endpoint, returning a clear `429 Too Many Requests` response when exceeded. This prevents accidental or malicious API credit exhaustion.

---

## Features

### Core RAG Pipeline
- **Document Ingestion** — Loads PDFs, CSVs, JSONs, and text files with magic-bytes validation and content-hash deduplication
- **Section-Aware Chunking** — Splits at Section/Chapter/Article boundaries before overlapping sliding windows
- **Local Embeddings** — all-MiniLM-L6-v2 (384-dim, ~90MB, runs on CPU) with optional HF API fallback
- **Vector Search** — ChromaDB cosine similarity, configurable top-K
- **Query Expansion** — 60+ Indian legal synonym mappings bridge the vocabulary gap
- **LLM Generation** — Qwen2.5-72B-Instruct with extractive fallback
- **Multi-Turn Conversations** — Last 4 turns sent as context for coherent follow-ups

### Guardrails & Safety
- **Top-3 Average Relevance Rejection** — Rejects when average score is below threshold
- **Off-Topic Detection** — 140+ keyword classifier rejects non-legal queries instantly
- **Legal Disclaimer** — Mandatory on every response
- **Rate Limiting** — 10 req/min per IP on `/chat`

### Legal Document Drafting
- **Template-Based Drafts** — Affidavits, legal notices, rental agreements, police complaints, bail application notes
- **Dynamic Form UI** — Auto-generated labelled fields per document type
- **Validation** — Missing fields caught before generation

### Frontend
- **Dark/Light Theme** with localStorage persistence
- **Sidebar Navigation** — Chat, Knowledge Base, Drafts
- **Chat UI** — Animated loading, scrollable history, grounded/rejected badges, citation cards
- **Copy to Clipboard** on answers and drafts
- **Clear Chat** button
- **Responsive** desktop and mobile layout

### Observability
- **Structured Logging** — Timestamped logs across all modules
- **Batch Progress** — Index rebuild progress in server logs
- **Health Check** — `GET /health`

---

## Quick Start

### Prerequisites
- Python 3.11+
- A Hugging Face API token (optional but recommended for LLM generation)

### Installation
```bash
git clone <repo-url>
cd "AI & Society"
python -m venv venv
source venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
```

### Configuration
Create a `.env` file in the project root:
```env
HF_TOKEN=hf_your_token_here
HF_LLM_MODEL_ID=Qwen/Qwen2.5-72B-Instruct
```

All configuration options (with defaults):

| Variable | Default | Description |
|----------|---------|-------------|
| `HF_TOKEN` | — | Hugging Face API token for LLM generation |
| `HF_LLM_MODEL_ID` | `Qwen/Qwen2.5-72B-Instruct` | Model used for answer generation |
| `HF_EMBEDDING_MODEL_ID` | `sentence-transformers/all-MiniLM-L6-v2` | Embedding model |
| `VECTOR_DB_DIR` | `data/processed/chroma` | ChromaDB persistence directory |
| `embedding_backend` | `local` | `local` or `hf_api` |
| `retrieval_top_k` | `6` | Number of chunks retrieved per query |
| `response_citation_count` | `3` | Number of citations shown to the user |
| `chunk_size_words` | `220` | Words per chunk |
| `chunk_overlap_words` | `50` | Overlap between consecutive chunks |
| `min_relevance_score` | `0.35` | Avg top-3 score threshold for rejection |
| `max_generation_tokens` | `800` | Max tokens in LLM response |

### Add Legal Documents
Place PDF/CSV/JSON/TXT files in the source folders:
```
data/legal_documents/
├── statutes/          # BNS, BNSS, BSA, Motor Vehicles Act, etc.
├── judgments/          # Court judgments and case law
├── gazette_pdfs/      # Official gazette notifications
├── forms_and_templates/
└── translations/
```

### Run
```bash
uvicorn main:app --reload
```
Visit `http://127.0.0.1:8000` and click **Rebuild Index** in the Knowledge Base panel.

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Web UI |
| `GET` | `/health` | System health check |
| `GET` | `/documents/scan` | Scan source folders for supported files |
| `POST` | `/ingest/rebuild` | Rebuild the entire vector index |
| `POST` | `/chat` | Send a legal query with optional conversation history |
| `POST` | `/drafts/generate` | Generate a legal document draft |
| `GET` | `/drafts/fields` | Get required fields for each draft type |

### Chat Request Example
```json
{
  "query": "How do I file an FIR?",
  "history": [
    { "query": "What is a cognizable offence?", "answer": "A cognizable offence is..." }
  ]
}
```

### Chat Response Example
```json
{
  "answer": "To file a First Information Report (FIR)...",
  "disclaimer": "This chatbot provides legal information...",
  "citations": [
    {
      "source": "bnss_2023_official_mha page 42",
      "excerpt": "Section 173. Information in cognizable cases...",
      "score": 0.6821,
      "metadata": { "file_name": "bnss_2023_official_mha.pdf", "page_number": 42 }
    }
  ],
  "rejected": false,
  "reason": "",
  "used_fallback_generation": false
}
```

---

## Testing
```bash
python -m pytest tests/ -v
```

The test suite (30 tests) covers:
- **Chunking** — Sliding window overlap, section-aware splitting, chapter splitting, plain text fallback, empty document edge case
- **Document Loader** — Text file loading, empty files, PDF magic-bytes validation, content deduplication
- **Guardrails** — Top-3 average scoring, empty hits, single-hit edge cases, off-topic detection (weather, recipes vs. FIR, bail, constitution, domestic violence)
- **Query Expansion** — FIR, bail, POCSO, motor accident, case-insensitive matching, multi-term expansion, no-op for unrelated queries
- **Drafting** — Affidavit generation with field substitution

---

## Architecture

```
src/legal_aid_bot/
├── app.py              # FastAPI app, routes, rate limiting, CORS
├── rag_service.py      # Orchestrates the full RAG pipeline
├── document_loader.py  # PDF/CSV/JSON/TXT loading, validation, dedup
├── chunking.py         # Section-aware + sliding-window chunking
├── vector_index.py     # ChromaDB wrapper for indexing and search
├── hf_client.py        # HF API client for embeddings + generation
├── query_expansion.py  # Legal synonym dictionary (60+ terms)
├── guardrails.py       # Relevance rejection + off-topic detection
├── drafting.py         # Template-based document drafting
├── schemas.py          # Pydantic request/response models
├── settings.py         # Configuration via pydantic-settings + .env
├── static/             # CSS, JS frontend assets
└── templates/          # Jinja2 HTML template
```

### Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Web Framework | FastAPI + Uvicorn | Async-ready API server with auto-docs |
| Templating | Jinja2 | Server-side HTML rendering |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) | 384-dim local vector embeddings |
| Vector DB | ChromaDB | Persistent cosine similarity search |
| LLM | Qwen2.5-72B-Instruct (via HF Inference API) | Grounded answer generation |
| PDF Parsing | pypdf | Page-level text extraction |
| Data Parsing | pandas | CSV/tabular data loading |
| Configuration | pydantic-settings | Type-safe settings from `.env` |
| Frontend | Vanilla HTML/CSS/JS | Dark/light theme, sidebar nav, chat UI |

---

## Indexed Statutes

The system currently supports (based on what's in `data/legal_documents/statutes/`):
- **Bharatiya Nyaya Sanhita (BNS) 2023** — Replaced IPC
- **Bharatiya Nagarik Suraksha Sanhita (BNSS) 2023** — Replaced CrPC
- **Bharatiya Sakshya Adhiniyam (BSA) 2023** — Replaced Indian Evidence Act
- **Motor Vehicles Act, 1988**
- **Protection of Women from Domestic Violence Act, 2005**
- **POCSO Act, 2012**
- **Juvenile Justice Act, 2015**
- And any additional PDFs you add to the source folders

---

## License

This project is for educational and research purposes. Legal information provided is not a substitute for professional legal advice.
