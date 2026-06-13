# AI-Powered Collections Next Best Action (NBA) Engine

A production-grade Proof of Concept for a **Collections Intelligence and Next Best Action (NBA) Engine**. The system analyzes multi-channel data — WhatsApp conversations, recovery call transcripts, OCR payment proof receipts, and loan contexts — to determine the optimal recovery action while minimising outreach frequency and compliance risk.

---

## ⚡ Quick Start

### 1. Prerequisites

- Python 3.10+
- A **free** [NVIDIA NIM](https://build.nvidia.com/) account and API key

### 2. Clone & Install

```bash
git clone <repo-url>
cd nba

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate       # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure API Keys

Open [`src/config.py`](src/config.py) and replace the two API key values with **your** NVIDIA NIM API key:

```python
OPENAI_API_KEY: Optional[str] = "nvapi-YOUR_KEY_HERE"
OCR_API_KEY: Optional[str] = "nvapi-YOUR_KEY_HERE"
```

> **Get your key**: Sign up at [build.nvidia.com](https://build.nvidia.com/), navigate to **API Keys**, and generate one for free.

Alternatively, you can set keys via environment variables or a `.env` file at the project root:
```bash
OPENAI_API_KEY=nvapi-YOUR_KEY_HERE
OCR_API_KEY=nvapi-YOUR_KEY_HERE
```

### 4. Run the Server

```bash
PYTHONPATH=. .venv/bin/python -m uvicorn src.main:app --host 127.0.0.1 --port 8088 --reload
```

### 5. Open the Dashboard

Visit **[http://localhost:8088/](http://localhost:8088/)** in your browser.

---

## 🤖 Models Used

All models are served via **NVIDIA NIM** at `https://integrate.api.nvidia.com/v1` — no GPU required.

| Role | Model | Used By |
|------|-------|---------|
| **Fast LLM** | `meta/llama-3.1-8b-instruct` | Chat Analyzer, Call Analyzer, Lead State Agent, NBA Agent, Summary Agent |
| **Reasoning LLM** | `meta/llama-3.1-8b-instruct` | Fusion Agent (cross-channel contradiction analysis) |
| **Vision / OCR** | `google/gemma-3n-e2b-it` | OCR Analyzer (receipt image extraction) |

> **Performance note**: We deliberately use the **8B model** for all agents. The 70B model triggers NIM rate limits (HTTP 429) very quickly under concurrent load, causing 2-3 minute stalls. The 8B model completes the full 7-agent pipeline in **~15 seconds** without rate limit issues.

To switch to the 70B model for higher reasoning quality, update `src/config.py`:
```python
REASONING_LLM_MODEL: str = "meta/llama-3.1-70b-instruct"
```

---

## 🏗️ System Architecture

The pipeline executes in two phases:

1. **Parallel Extraction (Concurrent)**: WhatsApp chat, call transcript, and OCR receipt are all analyzed simultaneously in separate threads.
2. **Sequential Reasoning**: Fusion → Lead State → NBA → Summary Agent, each building on the previous.

```
WhatsApp Chat      ──► [Agent 1: Chat Analyzer] ──┐
Call Transcript    ──► [Agent 2: Call Analyzer]   ├──► [Agent 4: Fusion] ──► [Agent 5: Lead State] ──► [Agent 6: NBA] ──► [Agent 7: Summary]
Receipt Screenshot ──► [Agent 3: OCR Analyzer]  ──┘
```

---

## 📁 Folder Structure

```
nba/
├── README.md                  # This file
├── requirements.txt           # Python dependencies
├── eval_framework.py          # Batch evaluation script
├── src/
│   ├── config.py              # API keys & model configuration
│   ├── main.py                # FastAPI entry point (UI + API routes)
│   ├── models/
│   │   ├── input.py           # Request payload schemas
│   │   ├── output.py          # Structured agent output schemas
│   │   └── observability.py   # Telemetry & metrics schemas
│   ├── services/
│   │   ├── base.py            # Abstract service interfaces
│   │   ├── openai_provider.py # NVIDIA NIM / OpenAI-compatible wrapper
│   │   ├── gemini_provider.py # Google Gemini REST client
│   │   ├── mock_provider.py   # High-fidelity mock LLMs for testing
│   │   └── llm_factory.py     # Runtime provider resolver
│   ├── agents/
│   │   ├── base_agent.py      # JSON cleaning, retry loops, telemetry
│   │   ├── chat_analyzer.py   # WhatsApp transcript parser
│   │   ├── call_analyzer.py   # Call transcript parser
│   │   ├── ocr_analyzer.py    # Vision receipt verifier
│   │   ├── fusion_agent.py    # Cross-channel contradiction detector
│   │   ├── lead_state_agent.py# Lead status classifier
│   │   ├── nba_agent.py       # Next best action prioritizer
│   │   └── summary_agent.py   # Executive brief writer
│   ├── pipeline/
│   │   └── orchestrator.py    # Concurrency & pipeline orchestration engine
│   └── api/
│       └── endpoints.py       # FastAPI route handlers
└── tests/
    ├── test_agents.py         # Unit tests per agent
    └── test_orchestrator.py   # E2E & retry scenario tests
```

---

## 🖥️ Using the Dashboard

1. Fill in the **Loan Context** (Loan ID, DPD, outstanding amount, bucket).
2. Paste the **WhatsApp transcript** in Section 2.
3. Paste the **Call transcript** in Section 3.
4. Optionally add a **Receipt Image URL** or upload a screenshot in Section 4.
5. Click **Run Actions Intelligence**.
6. Results appear in two views:
   - **Output Main** — NBA recommendation + executive brief.
   - **Other Details** — Per-agent facts, OCR extraction, trace logs.

---

## 🔌 API Reference

### POST `/api/v1/nba/analyze`
Runs the full 7-agent pipeline.

**Content-Type**: `application/json`

```json
{
  "loan_context": {
    "loan_id": "loan_101",
    "outstanding_amount": 5000.0,
    "dpd": 12,
    "bucket": "B1"
  },
  "whatsapp_data": {
    "wa_text": "Khushi: I paid 5000 yesterday. Reference is UPI1298471."
  },
  "call_data": {
    "call_text": "Agent: Confirming payment. Customer: Yes, shared UPI1298471.",
    "call_date": "2026-06-13",
    "call_duration": 35,
    "call_agent": "AGT01"
  },
  "ocr_image_url": "https://example.com/receipt.jpeg",
  "model_provider": "openai"
}
```

> Use `"model_provider": "mock"` to test the full pipeline without consuming API quota.

### GET `/api/v1/nba/health`
Returns service health status.

### Swagger UI
Interactive API documentation available at **[http://localhost:8088/docs](http://localhost:8088/docs)**.

---

## 🧪 Testing

### Run unit + integration tests

```bash
PYTHONPATH=. .venv/bin/pytest -v
```

### Batch evaluation harness

```bash
PYTHONPATH=. .venv/bin/python eval_framework.py
```

---

## 🛡️ NBA Action Reference

The engine selects one of the following actions as the **Next Best Action**:

| Action | Description |
|--------|-------------|
| `WAIT` | Payment verified, no action needed |
| `SEND_WHATSAPP` | Send a WhatsApp follow-up message |
| `SEND_PAYMENT_LINK` | Send a payment link via WhatsApp |
| `VOICEBOT_CALL` | Trigger automated voicebot call |
| `AGENT_CALL` | Escalate to a live agent call |
| `REQUEST_PAYMENT_PROOF` | Ask customer to provide payment receipt |
| `FIELD_VISIT` | Schedule a field collection visit |
| `SETTLEMENT_DISCUSSION` | Initiate settlement offer conversation |
| `STOP_COLLECTIONS` | Halt all collections activity |

---

## 🚀 Production Migration Plan

### Phase 1: Microservice Extraction
- Decouple OCR Verification into an independent async microservice.
- Keep the FastAPI orchestrator stateless and horizontally scalable.

### Phase 2: Event-Driven Flows
- Use message queues (e.g. Kafka, SQS) for event-driven batch processing.
- Manage state transitions via Temporal or AWS Step Functions.

### Phase 3: Observability
- Export token usage, agent latencies, retry failure rates to Prometheus + Grafana.
- Store prompt-response traces in Elasticsearch for audit and fine-tuning.

### Phase 4: Rate Limiting & Fallback
- Enforce token bucket rate limiting at the API Gateway level.
- Configure primary/secondary model fallbacks to handle NIM 429/500 responses gracefully.
