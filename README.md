<div align="center">

# Brand Guardian AI (`ComplianceQAPipeline`)

**Automated Multimodal Video Brand-Compliance QA Pipeline**

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.128%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.0%2B-1C3C3C)](https://github.com/langchain-ai/langgraph)
[![Azure OpenAI](https://img.shields.io/badge/Azure-OpenAI-0078D4?logo=microsoftazure&logoColor=white)](https://azure.microsoft.com/)
[![Azure AI Search](https://img.shields.io/badge/Azure-AI%20Search-0078D4?logo=microsoftazure&logoColor=white)](https://azure.microsoft.com/)
[![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-Azure%20Monitor-F5A800?logo=opentelemetry&logoColor=white)](https://opentelemetry.io/)

Audit marketing and influencer videos (YouTube URLs) against regulatory guidelines using **Azure Video Indexer** (speech-to-text + OCR), **Retrieval-Augmented Generation (RAG)** on **Azure AI Search**, and a stateful **LangGraph** workflow powered by **Azure OpenAI** — exposed via **FastAPI** with **Azure Monitor OpenTelemetry** observability.

</div>

---

## Key Features

- **Multimodal Video Extraction** — Downloads YouTube videos via `yt-dlp`, authenticates with `DefaultAzureCredential` (ARM token → scoped Video Indexer account token), uploads to **Azure Video Indexer**, and extracts **spoken transcripts**, **on-screen OCR text**, and **video metadata** (`duration`, `platform`).
- **Regulatory RAG Knowledge Base** — Parses compliance PDFs (`1001a-influencer-guide-508_1.pdf`, `youtube-ad-specs.pdf`) with `PyPDFLoader`, splits them into overlapping chunks (`chunk_size=1000`, `chunk_overlap=200`), embeds them via `AzureOpenAIEmbeddings` (`text-embedding-3-small`), and indexes them into **Azure AI Search** (37 chunks total: 11 + 26).
- **Stateful Agentic Workflow (LangGraph)** — Compiles a `StateGraph(VideoAuditState)` (`indexer` → `auditor` → `END`) using `operator.add` reducers so `compliance_results` and system `errors` accumulate cleanly without overwriting state.
- **Deterministic Compliance Auditing** — Retrieves the top `k=3` relevant regulatory rules for the combined transcript + OCR query, prompts `AzureChatOpenAI` at `temperature=0.0`, strips optional Markdown code fences, and parses strict JSON into `PASS`/`FAIL` verdicts with structured findings and a summary report.
- **Production-Style API & CLI** — Run audits via a Pydantic-validated **FastAPI** server (`POST /audit`, `GET /health`, Swagger UI at `/docs`) or directly through the **CLI simulation runner** (`main.py`).
- **Graceful Observability** — Integrates **Azure Monitor OpenTelemetry** (`azure-monitor-opentelemetry`) before app initialization to capture requests, latency, and dependencies, safely degrading (logging a warning rather than crashing) if `APPLICATIONINSIGHTS_CONNECTION_STRING` is unset.

---

## Architecture

### 1. Offline Knowledge Base Indexing

```mermaid
flowchart LR
    A["backend/data PDFs (FTC & YouTube Specs)"] --> B["PyPDFLoader"]
    B --> C["RecursiveCharacterTextSplitter (1000 / 200)"]
    C --> D["AzureOpenAIEmbeddings (text-embedding-3-small)"]
    D --> E[("Azure AI Search (37 chunks)")]
```

### 2. Online Video Compliance Audit

```mermaid
flowchart LR
    subgraph Entry["Entry Points"]
        CLI["main.py (CLI)"]
        API["FastAPI POST /audit"]
    end

    OTEL["Azure Monitor OpenTelemetry"] -.->|"Auto-instrumentation"| API

    Entry --> START(["START"])
    START --> N1["indexer node (index_video_node)"]
    N1 -->|"yt-dlp + Azure Video Indexer"| N1OUT["Transcript + OCR + Metadata"]
    N1OUT --> N2["auditor node (audit_content_node)"]
    KB[("Azure AI Search Vector Index")] -->|"similarity_search (k=3)"| N2
    N2 -->|"AzureChatOpenAI (temp=0.0)"| ENDNODE(["END"])
    ENDNODE --> RESP["Structured Audit Response"]
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Language & Package Manager** | Python 3.12+, `uv` (`pyproject.toml`, `uv.lock`) |
| **Agent & RAG Orchestration** | `langgraph`, `langchain`, `langchain-community`, `langchain-openai`, `langsmith` |
| **Cloud & AI Services** | Azure OpenAI (`AzureChatOpenAI`, `AzureOpenAIEmbeddings`), Azure AI Search (`azure-search-documents`), Azure Video Indexer, Azure Identity (`DefaultAzureCredential`) |
| **Video & Document Ingestion** | `yt-dlp`, `pypdf`, `requests` |
| **API & Validation** | `fastapi`, `uvicorn`, `pydantic` |
| **Observability** | `azure-monitor-opentelemetry`, `opentelemetry-instrumentation-fastapi`, Python `logging` |

---

## Project Structure

```text
ComplianceQAPipeline/
├── main.py                               # CLI simulation runner for the compliance graph
├── pyproject.toml                        # Project metadata & dependencies (Python >=3.12)
├── requirements.txt                      # Pip-compatible dependency list
├── uv.lock                               # Locked dependency graph for uv
├── azure_functions/                      # [placeholder] Serverless Azure Functions scaffold
│   ├── function_app.py
│   ├── host.json
│   ├── local.settings.json
│   └── requirements.txt
└── backend/
    ├── Dockerfile                        # [placeholder] Containerization scaffold
    ├── data/
    │   ├── 1001a-influencer-guide-508_1.pdf
    │   └── youtube-ad-specs.pdf
    ├── scripts/
    │   ├── index_documents.py            # ETL script: PDFs -> chunks -> embeddings -> Azure AI Search
    │   └── explanation.txt               # Sample indexing run walkthrough & logs
    └── src/
        ├── api/
        │   ├── server.py                 # FastAPI app (/audit, /health, OpenAPI docs)
        │   └── telemetry.py              # Azure Monitor OpenTelemetry initialization
        ├── graph/
        │   ├── state.py                  # ComplianceIssue & VideoAuditState (operator.add reducers)
        │   ├── nodes.py                  # index_video_node & audit_content_node
        │   └── workflow.py               # Compiled LangGraph StateGraph (indexer -> auditor -> END)
        └── services/
            └── video_indexer.py          # VideoIndexerService (yt-dlp, ARM->VI token exchange, polling)
```

---

## Environment Variables

Create a `.env` file in the repository root (**do not commit `.env` to Git**):

```env
# Azure OpenAI
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
AZURE_OPENAI_API_KEY=<your-azure-openai-key>
AZURE_OPENAI_API_VERSION=2024-02-01
AZURE_OPENAI_CHAT_DEPLOYMENT=<your-chat-deployment>
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small

# Azure AI Search
AZURE_SEARCH_ENDPOINT=https://<your-search-service>.search.windows.net
AZURE_SEARCH_API_KEY=<your-azure-search-key>
AZURE_SEARCH_INDEX_NAME=<your-index-name>

# Azure Video Indexer & ARM Auth (used with DefaultAzureCredential)
AZURE_SUBSCRIPTION_ID=<your-subscription-id>
AZURE_RESOURCE_GROUP=<your-resource-group>
AZURE_VI_ACCOUNT_ID=<your-video-indexer-account-id>
AZURE_VI_LOCATION=<your-region>
AZURE_VI_NAME=project-brand-guardian-001

# Observability (optional — telemetry degrades gracefully if omitted)
APPLICATIONINSIGHTS_CONNECTION_STRING=<your-app-insights-connection-string>
```

> Make sure your local environment is authenticated for `DefaultAzureCredential` (e.g., via `az login`) so `VideoIndexerService` can request an ARM token and exchange it for a Video Indexer account token.

---

## Getting Started

### 1. Install Dependencies

Using **`uv`** (recommended):

```bash
uv sync
```

Or using **`pip`**:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Index the Regulatory Knowledge Base

Run the ETL script once to chunk, embed, and upload the PDFs in `backend/data/` into Azure AI Search:

```bash
uv run python backend/scripts/index_documents.py
```

### 3. Run the Pipeline (CLI)

Execute the end-to-end compliance audit simulation in `main.py`:

```bash
uv run python main.py
```

### 4. Start the FastAPI Server

```bash
uv run uvicorn backend.src.api.server:app --reload
```

- **Swagger UI:** `http://localhost:8000/docs`
- **Health Check:** `GET http://localhost:8000/health`
- **Audit Endpoint:** `POST http://localhost:8000/audit`

---

## API Reference

### `GET /health`

```json
{
  "status": "healthy",
  "service": "Brand Guardian AI"
}
```

### `POST /audit`

**Request Body:**

```json
{
  "video_url": "https://youtu.be/dT7S75eYhcQ"
}
```

**Response (`200 OK`):**

```json
{
  "session_id": "ce6c43bb-c71a-4f16-a377-8b493502fee2",
  "video_id": "vid_ce6c43bb",
  "status": "FAIL",
  "final_report": "Summary of compliance findings...",
  "compliance_results": [
    {
      "category": "Claim Validation",
      "severity": "CRITICAL",
      "description": "Explanation of the detected violation..."
    }
  ]
}
```

*(Example payload based on `AuditResponse` and `ComplianceIssue` models in `backend/src/api/server.py`.)*

---

## Known Limitations & Roadmap

- **Async / Background Processing:** `POST /audit` currently calls synchronous `compliance_graph.invoke()` inside an `async def` handler. Next step: offload long-running Video Indexer polling to a queue/worker (returning `202 Accepted` + job ID) or use `ainvoke()`.
- **Concurrency-Safe Temp Files & Polling Guardrails:** Replace the hardcoded `temp_audit_video.mp4` path with a UUID/tempfile cleaned up in a `finally` block, and add a max timeout/retry limit and token caching in `VideoIndexerService.wait_for_processing`.
- **Structured LLM Outputs:** Replace regex + `json.loads` parsing with `llm.with_structured_output()` (Pydantic) and align the prompt schema to include `timestamp` and `WARNING` severity (matching `ComplianceIssue` in `state.py`).
- **Enhanced RAG & OCR-Only Support:** Chunk long transcripts instead of querying with the entire `transcript + ocr_text`, tune `k` / explore hybrid (BM25 + vector) search with reranking, and audit `ocr_text` even when a video has no spoken transcript.
- **Deployment & Testing:** Complete the scaffolded `backend/Dockerfile` and `azure_functions/` worker, and add unit tests plus golden-set RAG compliance evaluations.
- **Repository Hygiene:** Keep `.env` in `.gitignore` and never commit live API keys or connection strings.

---

<div align="center">
Built with LangGraph, FastAPI, Azure AI Search, Azure Video Indexer & Azure OpenAI.
</div>
