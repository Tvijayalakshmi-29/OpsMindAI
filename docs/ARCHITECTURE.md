# OpsMind AI — Architecture Specification

## 1. High-Level System Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend (React 18 + TypeScript + Tailwind + Recharts)"]
        Dash["Dashboard"]
        Ana["Incident Analyzer"]
        Comp["Before vs After Memory"]
        Mem["Hindsight Memory Center"]
        Hist["Incident History"]
        Chat["AI Chat Assistant"]
        Stats["Analytics"]
    end

    subgraph Server["FastAPI Backend (Python Async)"]
        RL["Rate Limiter & CORS"]
        San["Log Sanitizer & Upload Guard"]
        Agent["OpsMindAgentWorkflow\n(7 Structured Capabilities)"]
        GroqWrap["GroqClientWrapper\n(Retry, Timeout, Model Fallback)"]
        HS["HindsightMemoryService\n(hindsight-client SDK)"]
        DB[("SQLite Metadata Store\n(incidents, chat_messages)")]
    end

    subgraph External["External AI & Memory Services"]
        GroqAPI["Groq Cloud\nopenai/gpt-oss-120b -> qwen/qwen3-32b"]
        HindsightAPI["Hindsight Engine\n(Cloud or Self-Hosted)"]
    end

    Client -->|HTTP / JSON| RL
    RL --> San
    San --> Agent
    Agent --> GroqWrap
    Agent --> HS
    GroqWrap --> GroqAPI
    HS -->|acreate_bank / aretain / arecall / areflect / alist_memories| HindsightAPI
    Server --> DB
```

## 2. Self-Learning Incident Sequence

```mermaid
sequenceDiagram
    actor Engineer
    participant UI as React UI
    participant API as FastAPI + Sanitizer
    participant HS as Hindsight (hindsight-client)
    participant Groq as Groq LLM (gpt-oss-120b / qwen3-32b)

    Engineer->>UI: Paste logs / upload .log file
    UI->>API: POST /api/incidents/analyze
    API->>API: Redact secrets, JWTs, DB passwords
    API->>HS: arecall(bank_id="opsmind-incidents", query=...)
    HS-->>API: Recalled historical incidents + outcomes
    API->>Groq: Structured tool-calling loop + JSON synthesis
    Groq-->>API: Diagnosis, root cause, confidence, historical_facts vs new_hypotheses
    API->>HS: aretain(document_id="incident-...", content=...)
    API-->>UI: Return analysis + ask engineer for outcome confirmation
    Engineer->>UI: Confirm "Solution Worked" + actual resolution
    UI->>API: POST /api/incidents/{id}/feedback
    API->>HS: aretain(document_id="incident-...", outcome="SUCCEEDED")
    API-->>UI: Persisted for future incidents
```

## 3. Agent Capabilities & Reliability Design

`OpsMindAgentWorkflow` (`backend/app/services/agent_workflow.py`) implements 7 discrete capabilities:
1. `analyze_incident(logs)`
2. `recall_similar_incidents(incident)`
3. `identify_root_cause(logs, memories)`
4. `recommend_resolution(incident, memories)`
5. `save_incident_memory(incident, resolution)`
6. `update_resolution_feedback(incident_id, feedback)`
7. `retrieve_historical_lessons(query)`

### Error Handling Guarantees
- **Invalid / Missing Tool Arguments:** Validated via Pydantic (`AnalyzeIncidentArgs`, `RecallSimilarArgs`, etc.); errors return structured JSON tool errors back to the model without crashing the request.
- **Malformed JSON Output:** `extract_json_object` strips `<think>` reasoning tags (from `qwen3-32b`) and markdown fences, retries once with explicit JSON repair instructions, and raises HTTP 422 if still invalid.
- **Rate Limits & Timeouts:** `GroqClientWrapper` implements exponential backoff with jitter on HTTP 429, bounded per-request `asyncio.wait_for` timeouts, and automatic fallback from `openai/gpt-oss-120b` to `qwen/qwen3-32b`.
- **Hindsight Failures:** Every `HindsightMemoryService` call catches transport/auth/timeout errors and explicitly surfaces `hindsight_memory_stored=False` and `hindsight_error` rather than silently succeeding or returning fake memories.
- **Safety Boundary:** Destructive commands are never executed automatically; all recommended steps carry `requires_human_approval=True`.
