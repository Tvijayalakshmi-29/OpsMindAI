# OpsMind AI – Self-Learning Incident Response Agent

> **Hack with Hyderabad 4.0** • Built with **Groq** (`openai/gpt-oss-120b` & `qwen/qwen3-32b`), **Hindsight** Persistent Agent Memory (`hindsight-client`), **FastAPI**, and **React + TypeScript**.

OpsMind AI is a self-learning DevOps incident response agent that diagnoses production error logs, recalls similar past incidents and confirmed resolutions from **Hindsight**, asks engineers to verify whether the fix worked, and continuously improves future recommendations from accumulated operational experience.

---

## Problem Statement

Engineering teams repeatedly lose valuable recovery time during production outages because incident postmortems sit idle in wikis or tickets, while stateless AI log analyzers treat every outage as if it happened for the first time.

## Proposed Solution

OpsMind AI closes the operational learning loop:
1. **Sanitize & Ingest:** Redacts API keys, JWTs, bearer tokens, and DB passwords before processing pasted logs or uploaded files (`.log`, `.txt`, `.json`).
2. **Recall Persistent Memory:** Searches **Hindsight** via `arecall` (TEMPR multi-strategy semantic + keyword + graph + temporal retrieval) and `areflect` before forming a diagnosis.
3. **Structured AI Triage:** Uses **Groq** (`openai/gpt-oss-120b` primary, `qwen/qwen3-32b` fallback) with structured tool calling to separate **Retrieved Historical Facts** from **New AI Hypotheses**.
4. **Human-in-the-Loop Feedback:** Prompts engineers to confirm whether the recommended fix succeeded and records the actual resolution + resolution time.
5. **Continuous Memory Retention:** Stores the incident, root cause, and verified outcome in **Hindsight** (`aretain`) so future incidents immediately benefit.

---

## Features

- **Incident Command Dashboard:** Live KPIs (Total, Active, Resolved, Recurring incidents, Average Resolution Time, AI Recommendations), incident trend charts, and recent activity feed.
- **Incident Analyzer:** Log paste + secure file upload, AI diagnosis, root cause, severity badge, confidence meter with rationale, advisory troubleshooting steps (human approval flagged), recalled Hindsight memories, and inline confirmation feedback form.
- **Before Memory vs. After Memory (Judges' Feature):** Side-by-side comparison running the exact same log through a stateless LLM vs. Hindsight-augmented analysis, displaying retrieved memory count, historical outcomes, and memory influence explanation.
- **Hindsight Memory Center:** Inspect live memories in the Hindsight bank (`alist_memories`), execute interactive `arecall` and `areflect` queries, compare successful vs. failed resolutions, and view historical incident/service relationships.
- **Incident History:** Search and filter by Incident ID, category, severity, resolution status, and whether the solution worked.
- **AI Chat Assistant:** Conversational SRE assistant grounded in Hindsight `arecall` + `areflect`.
- **Analytics:** Error category breakdown, severity distribution, resolution success rates, and historical trends.
- **Guided Demo Mode:** 3-step synthetic database incident sequence demonstrating cold start -> memory recall -> nuanced differentiation (avoiding blindly repeating an inapplicable fix).

---

## Architecture

```mermaid
flowchart LR
    UI["React + TypeScript Dashboard\n(Tailwind, Recharts, Lucide)"] -->|REST JSON / Multipart| API["FastAPI Backend\n(Pydantic, Rate Limiter, Log Sanitizer)"]
    API --> Agent["OpsMind Agent Workflow\n(7 Structured Tool Capabilities)"]
    Agent -->|Primary: openai/gpt-oss-120b\nFallback: qwen/qwen3-32b| Groq["Groq Inference API"]
    Agent -->|aretain / arecall / areflect| Hindsight["Hindsight Memory Engine\n(Cloud or Self-Hosted)"]
    API -->|App Metadata & Audit Trail| SQLite[("SQLite (aiosqlite)")]
```

See [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) for full details.

---

## Technology Stack

- **Frontend:** React 18, TypeScript, Tailwind CSS, Recharts, Lucide Icons, React Router, Vite, Vitest
- **Backend:** Python 3.12/3.13, FastAPI, Pydantic v2, SQLAlchemy (async), aiosqlite, pytest
- **LLM Provider:** Groq (`groq` Python SDK) — `openai/gpt-oss-120b` (primary), `qwen/qwen3-32b` (configurable fallback)
- **Persistent Agent Memory:** Hindsight (`hindsight-client` 1.3.2) — Hindsight Cloud (`https://api.hindsight.ai`) or self-hosted Hindsight (`http://localhost:8888`)
- **Collaboration Companion (Hackathon Requirement):** Band AI Desktop (`https://www.band.ai`)

---

## Hindsight Integration

OpsMind AI uses the official `hindsight-client` Python SDK (`Hindsight` async methods):
- `acreate_bank` — initializes the `opsmind-incidents` bank with diagnostic disposition traits (`skepticism=4, literalism=4, empathy=2`).
- `aretain` — stores sanitized incident summaries, root causes, services, deployment versions, confirmed vs. failed resolutions, and `document_id=f"incident-{incident_id}"`.
- `arecall` — retrieves relevant past incidents across `world`, `experience`, and `observation` memory pathways.
- `areflect` — synthesizes lessons across historical incidents for the Memory Center and AI Chat Assistant.
- `alist_memories` — inspects stored memory units in the Hindsight bank.

> **Failure Transparency:** If Hindsight is unconfigured or unreachable, OpsMind AI never fabricates memories or reports a retain operation as succeeded—it explicitly surfaces `hindsight_memory_stored: false` and the exact connection error.

---

## Environment Variables

Copy `.env.example` to `.env` in the repository root:

```bash
cp .env.example .env
```

Required variables:
- `GROQ_API_KEY`: Your Groq API key from `https://console.groq.com/keys`
- `GROQ_PRIMARY_MODEL`: `openai/gpt-oss-120b`
- `GROQ_FALLBACK_MODEL`: `qwen/qwen3-32b`
- `HINDSIGHT_API_URL`: `https://api.hindsight.ai` (Hindsight Cloud) or `http://localhost:8888` (self-hosted)
- `HINDSIGHT_API_KEY`: Your Hindsight API key from `https://ui.hindsight.vectorize.io` / `https://ui.hindsight.ai` (required for Hindsight Cloud)
- `HINDSIGHT_BANK_ID`: `opsmind-incidents`

---

## Running Backend & Frontend

### 1. Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser. Backend Swagger docs are at **http://localhost:8000/docs**.

### 3. Docker Compose (Optional)

```bash
docker compose up --build
```

---

## Demo Instructions

1. Navigate to **Incident Analyzer**.
2. Click **Run Step 1** (`checkout-service` HikariCP timeout — cold start). Confirm the suggested resolution and click **Confirm Outcome & Retain in Hindsight**.
3. Click **Run Step 2** (recurring HikariCP timeout in `v2.15.2`). Observe OpsMind AI recalling Step 1 from Hindsight and prioritizing the connection-pool playbook.
4. Click **Run Step 3** (`inventory-service` PostgreSQL deadlock `SQLSTATE 40P01`). Observe OpsMind AI reviewing DB memories while refusing to blindly repeat the connection-pool fix.
5. Open **Before vs After** and run the side-by-side comparison to demonstrate stateless vs. Hindsight-augmented diagnosis.

See [docs/DEMO_GUIDE.md](./docs/DEMO_GUIDE.md) for the full walkthrough.

---

## Testing

```powershell
# Backend tests (pytest)
cd backend
.\.venv\Scripts\pytest.exe tests -v

# Frontend tests & build (Vitest + TypeScript)
cd frontend
npm run build
npm test
```

See [docs/TESTING.md](./docs/TESTING.md) for test coverage details.

---

## Additional Documentation

- [Architecture Guide](./docs/ARCHITECTURE.md)
- [Setup Guide (including Band AI Desktop & Hindsight Cloud)](./docs/SETUP_GUIDE.md)
- [Deployment Guide (Render, Vercel & Public URL)](./docs/DEPLOYMENT.md)
- [API Documentation](./docs/API_DOCUMENTATION.md)
- [Demo Guide](./docs/DEMO_GUIDE.md)
- [Testing Guide](./docs/TESTING.md)
- [Hackathon Presentation & Submission Deliverables](./docs/HACKATHON_PRESENTATION.md)
