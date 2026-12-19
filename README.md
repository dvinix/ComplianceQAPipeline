# ComplianceQAPipeline (`brand-guardian`)

An agentic **Video Brand-Compliance QA Pipeline** built with **LangGraph**, **LangChain**, **Azure AI Search**, and **Azure OpenAI**. It is designed to ingest video content (currently YouTube URLs), extract spoken transcripts and on-screen text (OCR) via Azure Video Indexer, retrieve relevant regulatory guidelines using **Retrieval-Augmented Generation (RAG)**, and generate structured compliance audit reports flagging policy violations.

> **Project Status:** Work in progress. The LangGraph state schema (`state.py`), core workflow nodes (`nodes.py`), dependency configuration, and regulatory reference PDFs are implemented. The service, graph wiring, API, telemetry, and PDF indexing modules are currently scaffolded as empty placeholder files (see [Current Implementation Status](#current-implementation-status)).

---

## Architecture

```mermaid
flowchart LR
    A["YouTube URL + Video ID"] --> B["index_video_node<br/>(Video Ingestion)"]
    B -->|"Download via yt-dlp,<br/>upload to Azure Video Indexer,<br/>extract transcript & OCR"| C["VideoAuditState<br/>(LangGraph State)"]
    C --> D["audit_content_node<br/>(RAG Compliance Auditor)"]
    E["backend/data PDFs<br/>(FTC & YouTube Ad Specs)"] -.->|"Planned: index_documents.py"| F[("Azure AI Search<br/>Vector Index")]
    F -->|"similarity_search (k=3)"| D
    D -->|"ChatOpenAI (Azure OpenAI v1)<br/>temperature=0.0"| G["Structured JSON Audit<br/>PASS/FAIL + Issues + Report"]
```

---

## Current Implementation Status

| Component | Path | Status | Details |
| :--- | :--- | :--- | :--- |
| Graph State Schema | `backend/src/graph/state.py` | **Implemented** | `ComplianceIssue` and `VideoAuditState` `TypedDict`s with `operator.add` reducers for `compliance_results` and `errors`. |
| Workflow Nodes | `backend/src/graph/nodes.py` | **Implemented** | `index_video_node`, `_get_azure_openai_v1_base_url`, and `audit_content_node` (RAG + LLM JSON audit). |
| Regulatory PDFs | `backend/data/` | **Included** | `1001a-influencer-guide-508_1.pdf` and `youtube-ad-specs.pdf`. |
| Dependencies | `pyproject.toml`, `requirements.txt`, `uv.lock` | **Configured** | Targets Python `>=3.13` with `uv` lockfile. |
| Video Indexer Service | `backend/src/services/video_indexer.py` | Placeholder | Expected by `nodes.py` (`VideoIndexerService`: `download_youtube_video`, `upload_video`, `wait_for_processing`, `extract_data`). |
| LangGraph Wiring | `backend/src/graph/workflow.py` | Placeholder | Intended to compile `StateGraph(VideoAuditState)` and connect nodes/edges. |
| API Server | `backend/src/api/server.py` | Placeholder | Intended FastAPI entrypoint (`fastapi`, `uvicorn`). |
| Telemetry | `backend/src/api/telemetry.py` | Placeholder | Intended Azure Monitor / OpenTelemetry instrumentation. |
| Document Indexer | `backend/scripts/index_documents.py` | Placeholder | Intended to chunk, embed, and index PDFs from `backend/data/` into Azure AI Search. |

---

## Key Features (Implemented)

### 1. Typed Agentic State (`backend/src/graph/state.py`)
- **`ComplianceIssue`**: Structured violation schema containing `category`, `description`, `severity` (`CRITICAL | WARNING`), and optional `timestamp`.
- **`VideoAuditState`**: Shared LangGraph execution state tracking:
  - Inputs: `video_url`, `video_id`
  - Extracted media context: `local_file_path`, `video_metadata`, `transcript`, `ocr_text`
  - Outputs: `compliance_results` (`Annotated[List[ComplianceIssue], operator.add]`), `final_status` (`Pass | Fail`), `final_report` (Markdown/summary string)
  - Observability: `errors` (`Annotated[List[str], operator.add]`)
- Uses `operator.add` list reducers so nodes accumulate findings and errors instead of overwriting prior state.

### 2. Video Ingestion Node (`index_video_node`)
- Validates YouTube URLs (`youtube.com` / `youtu.be`).
- Delegates downloading, uploading to Azure Video Indexer, polling for completion, and extracting `transcript`, `ocr_text`, and metadata to `VideoIndexerService`.
- Removes the temporary local file (`temp_audit_video.mp4`) after upload.
- Fails gracefully on exceptions by recording the error in `errors`, setting `final_status` to `"FAIL"`, and returning empty `transcript` / `ocr_text`.

### 3. RAG Compliance Auditor Node (`audit_content_node`)
- Short-circuits with `final_status: "FAIL"` when no transcript is present.
- Connects to **Azure OpenAI via the v1 OpenAI-compatible base URL** (`{AZURE_OPENAI_ENDPOINT}/openai/v1/`), removing the need for legacy `api_version` management.
- Embeds the combined `transcript` and `ocr_text` query and retrieves the top `k=3` regulatory chunks from **Azure AI Search** (`similarity_search`).
- Evaluates metadata, spoken transcript, and on-screen OCR text deterministically (`temperature=0.0`) against retrieved rules.
- Strips optional Markdown code fences (`` ```json ... ``` ``) and parses strict JSON into `compliance_results`, `final_status`, and `final_report`, logging raw LLM responses on failure.

---

## Tech Stack

- **Language & Tooling:** Python 3.13+, `uv`, `python-dotenv`, `pydantic`
- **Agent & RAG Orchestration:** `langgraph`, `langchain`, `langchain-community`, `langchain-openai`, `langsmith`
- **Azure Services:** Azure OpenAI (v1 endpoint), Azure AI Search (`azure-search-documents`), Azure Identity (`azure-identity`), Azure Blob Storage (`azure-storage-blob`), Azure Monitor / OpenTelemetry (`azure-monitor-opentelemetry`)
- **Video & Document Ingestion:** `yt-dlp`, `pypdf`, `firecrawl-py`, `requests`, `pandas`
- **API, UI & Data (declared for full pipeline):** `fastapi`, `uvicorn`, `streamlit`, `opentelemetry-instrumentation-fastapi`, `sqlalchemy`, `psycopg2-binary`, `redis`

---

## Project Structure

```text
ComplianceQAPipeline/
├── backend/
│   ├── data/
│   │   ├── 1001a-influencer-guide-508_1.pdf
│   │   └── youtube-ad-specs.pdf
│   ├── scripts/
│   │   └── index_documents.py          # [placeholder] PDF -> Azure AI Search ingestion
│   └── src/
│       ├── api/
│       │   ├── server.py               # [placeholder] FastAPI server
│       │   └── telemetry.py            # [placeholder] OpenTelemetry / Azure Monitor
│       ├── graph/
│       │   ├── nodes.py                # [implemented] index_video_node, audit_content_node
│       │   ├── state.py                # [implemented] VideoAuditState, ComplianceIssue
│       │   └── workflow.py             # [placeholder] LangGraph workflow definition
│       └── services/
│           ├── __init__.py
│           └── video_indexer.py        # [placeholder] VideoIndexerService implementation
├── .gitignore
├── .python-version
├── pyproject.toml
├── requirements.txt
├── uv.lock
└── README.md
```

---

## Environment Variables

Based on `backend/src/graph/nodes.py`, the following environment variables are required for `audit_content_node`:

```env
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com
AZURE_OPENAI_API_KEY=<your-azure-openai-key>
AZURE_OPENAI_CHAT_DEPLOYMENT=<your-chat-deployment-name>
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=<your-embedding-deployment-name>

AZURE_SEARCH_ENDPOINT=https://<your-search-service>.search.windows.net
AZURE_SEARCH_API_KEY=<your-azure-search-admin-or-query-key>
AZURE_SEARCH_INDEX_NAME=<your-index-name>
```

*(Additional variables for Azure Video Indexer, Azure Monitor, PostgreSQL, or Redis will be added as the placeholder modules are implemented.)*

---

## Setup

Using `uv` (recommended, matches `uv.lock`):

```bash
uv sync
```

Or using `pip`:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

> **Note:** End-to-end execution requires implementing `backend/src/services/video_indexer.py`, `backend/src/graph/workflow.py`, `backend/scripts/index_documents.py`, and `backend/src/api/server.py`.

---

## Regulatory Knowledge Base

Reference documents stored in `backend/data/` (to be indexed into Azure AI Search via `backend/scripts/index_documents.py`):
- `1001a-influencer-guide-508_1.pdf` — influencer marketing/disclosure guidelines
- `youtube-ad-specs.pdf` — YouTube advertising specifications

---

## Known Limitations & Planned Improvements

- **Complete core placeholders:** Implement `VideoIndexerService`, LangGraph `workflow.py`, `index_documents.py`, FastAPI `server.py`, and `telemetry.py`.
- **Concurrency-safe temp files:** Replace the hardcoded `temp_audit_video.mp4` path with `tempfile.NamedTemporaryFile` / UUID-scoped paths and delete inside a `finally` block.
- **Structured LLM output:** Replace prompt + regex JSON extraction with `llm.with_structured_output(...)` using Pydantic models (and align the schema to include `timestamp` and `WARNING` severity).
- **OCR-only / silent videos:** Avoid skipping `audit_content_node` solely when `transcript` is empty if `ocr_text` is non-empty.
- **RAG quality & scaling:** Chunk or summarize long transcripts before embedding instead of passing the entire `transcript + ocr_text` as a single search query, increase/tune `k`, and evaluate hybrid (BM25 + vector) search with reranking.
- **Error handling & client reuse:** Wrap Azure client initialization and `similarity_search` in error handling, and reuse LLM/embedding/vector store clients across requests.
- **Observability & evaluation:** Wire `langsmith` tracing and `azure-monitor-opentelemetry` telemetry; add automated unit tests and golden-set compliance evaluation.
