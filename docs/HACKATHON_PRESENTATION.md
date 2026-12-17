# OpsMind AI — Hackathon Presentation & Submission Deliverables

> **Status Note:** All drafts below (presentation outline, demo script, storyboard, article draft, and social post draft) are prepared for Hack with Hyderabad 4.0 and have **not** been published or submitted externally.

---

## 1. Presentation Content (Slide Deck Outline)

### Slide 1: Title
- **OpsMind AI – Self-Learning Incident Response Agent**
- Built for **Hack with Hyderabad 4.0**
- Stack: Groq (`openai/gpt-oss-120b` + `qwen/qwen3-32b`), Hindsight Persistent Memory, FastAPI, React + TypeScript

### Slide 2: The Problem
- On-call engineers waste critical MTTR re-investigating recurring outages.
- Postmortems sit unsearched in docs; stateless LLM log analyzers suffer from amnesia on every new incident.

### Slide 3: Our Solution — OpsMind AI
- Sanitizes production logs -> Recalls similar incidents from **Hindsight** -> Diagnoses root cause via **Groq** tool calling -> Confirms with the engineer whether the fix worked -> Retains the verified outcome in **Hindsight** so the next outage is faster and smarter.

### Slide 4: Why Hindsight (vs. Ordinary RAG / Chat History)
- **Retain (`aretain`):** Extracts structured World Facts, Experiences, and Consolidated Observations into an isolated `opsmind-incidents` bank.
- **Recall (`arecall`):** Runs TEMPR multi-strategy retrieval (semantic + BM25 keyword + entity graph + temporal) with cross-encoder reranking.
- **Reflect (`areflect`):** Synthesizes cross-incident engineering lessons with calibrated diagnostic disposition (`skepticism=4, literalism=4`).

### Slide 5: Architecture & Safety
- Backend: FastAPI + Pydantic validation + Groq fallback chain (`openai/gpt-oss-120b` -> `qwen/qwen3-32b`) + secret redaction + SQLite metadata.
- Safety: Never auto-executes shell commands; every remediation requires human approval.

### Slide 6: Live Demo Highlights
- **Incident #1:** Cold-start HikariCP timeout -> engineer confirms pool fix -> retained in Hindsight.
- **Incident #2:** Recurring timeout -> Hindsight recalls Incident #1 -> prioritizes pool investigation first.
- **Incident #3:** PostgreSQL `SQLSTATE 40P01` deadlock -> contrasts DB logs and refuses to blindly repeat the pool fix.
- **Judges' Feature:** Side-by-side **Before Memory vs. After Memory** view.

---

## 2. Live 3-Minute Demo Script

- **0:00–0:30 (Hook):** "Every SRE team has fixed the same outage twice because AI tools forget between sessions. OpsMind AI fixes that using Groq for fast reasoning and Hindsight for persistent, self-learning memory."
- **0:30–1:15 (Incident #1 — Cold Start):** Open Incident Analyzer, click **Run Step 1**. Show `0` recalled memories, generic pool hypothesis, then confirm the resolution (`maximumPoolSize` 10 -> 30) and store it in Hindsight.
- **1:15–2:00 (Incident #2 + Before/After):** Run **Step 2** and open **Before vs After**. Show side-by-side how stateless LLM gives a generic checklist while Hindsight recalls Incident #1 and surfaces the confirmed fix immediately.
- **2:00–2:35 (Incident #3 — Nuanced Reasoning):** Run **Step 3** (PostgreSQL deadlock `40P01`). Show OpsMind checks Hindsight DB memories, notes `idle=24`, and explicitly avoids blindly repeating the pool fix.
- **2:35–3:00 (Memory Center & Chat):** Open **Hindsight Memory** and **AI Chat Assistant** to show `arecall`, `areflect`, and persistent memory surviving backend restarts.

---

## 3. Demo Video Storyboard

| Scene | Duration | Visual | Narration / Key Callout |
|---|---|---|---|
| 1 | 0:00–0:20 | OpsMind Command Dashboard (Dark Mode) | Introduce problem: recurring outages + stateless AI amnesia. |
| 2 | 0:20–0:45 | Architecture slide + Band AI Desktop companion | Show FastAPI + Groq (`gpt-oss-120b`) + Hindsight (`retain/recall/reflect`). |
| 3 | 0:45–1:25 | Incident Analyzer -> Run Step 1 -> Submit Feedback | Cold start diagnosis + engineer confirms fix -> Retained in Hindsight. |
| 4 | 1:25–2:05 | Incident Analyzer -> Run Step 2 -> Before vs After page | Side-by-side contrast: Without Hindsight vs With Hindsight. |
| 5 | 2:05–2:40 | Incident Analyzer -> Run Step 3 (`SQLSTATE 40P01`) | Agent avoids blindly repeating pool fix; diagnoses lock ordering. |
| 6 | 2:40–3:10 | Hindsight Memory Center + AI Chat Assistant + Terminal restart | Show `arecall`/`areflect` and persistence across server restart. |

---

## 4. Technical Explanation of Hindsight Memory

Unlike flat vector stores or ephemeral conversation buffers, OpsMind AI organizes operational knowledge in a dedicated Hindsight memory bank (`opsmind-incidents`) using `hindsight-client`:
1. **Epistemic Separation:** Every prompt and UI card separates **Retrieved Historical Facts** (sourced directly from Hindsight `arecall` results) from **New AI Hypotheses** (inferred from current logs).
2. **Closed-Loop Retention:** Initial incident triage and engineer-verified outcomes (`SUCCEEDED` vs. `FAILED`) are retained under a deterministic `document_id=f"incident-{incident_id}"` so feedback enriches rather than duplicates records.
3. **Failure Honesty:** If Hindsight is disconnected or misconfigured, OpsMind AI surfaces `hindsight_memory_stored: false` and the explicit error instead of simulating memory locally.

---

## 5. Individual Article Draft (Blog / Dev.to / LinkedIn Long-Form)

**Title:** *Building OpsMind AI: Giving DevOps Incident Response Agents Long-Term Memory with Hindsight and Groq*

Modern incident response is full of déjà vu. A microservice throws a `HikariPool` timeout at 2 AM, an engineer spends 40 minutes tracing an unclosed database session, writes a quick Slack message, and moves on. Two releases later, the same symptom returns—and both the team and their AI tools start from zero.

For **Hack with Hyderabad 4.0**, I built **OpsMind AI**, a self-learning incident response agent powered by **Groq** (`openai/gpt-oss-120b` with `qwen/qwen3-32b` fallback) and **Hindsight** persistent agent memory.

### Why Stateless Log Analysis Isn't Enough
Standard LLM log analyzers only see the stack trace in front of them. By integrating Hindsight's three core operations—`aretain`, `arecall`, and `areflect`—OpsMind AI turns every resolved outage into durable institutional memory:
- Before diagnosing a new log, OpsMind queries Hindsight (`arecall`) across semantic, keyword, entity-graph, and temporal signals.
- It presents **Retrieved Historical Facts** separately from **New AI Hypotheses**, ensuring engineers know what is proven history versus speculation.
- Crucially, memory doesn't mean blind repetition: when faced with a PostgreSQL `SQLSTATE 40P01` deadlock where the connection pool has 24 idle connections, OpsMind contrasts the new evidence against past pool-exhaustion memories and avoids recommending the wrong fix.
- Finally, engineers confirm whether the fix actually worked, retaining the outcome in Hindsight (`aretain`) so future incidents improve continuously.

### Engineering for Reliability
Production DevOps tools must fail safely. OpsMind AI automatically redacts API keys, JWTs, and database connection passwords before logs leave the backend, validates every Groq tool call with Pydantic schemas, falls back cleanly between `openai/gpt-oss-120b` and `qwen/qwen3-32b`, and never auto-executes destructive commands without human approval.

---

## 6. Social Media Post Draft (X / LinkedIn)

> **Draft Post (Ready for Review — Not Published):**
>
> Built **OpsMind AI** for **#HackWithHyderabad4** — a self-learning DevOps incident response agent that remembers past outages instead of starting from scratch every time.
>
> - Fast triage & structured tool calling via **Groq** (`openai/gpt-oss-120b` + `qwen/qwen3-32b`)
> - Persistent agent memory via **Hindsight** (`retain`, `recall`, `reflect`)
> - **Before Memory vs. After Memory** side-by-side comparison
> - Secret redaction + human-in-the-loop feedback confirmation
>
> #AI #DevOps #SRE #Groq #Hindsight #BandAI #HackWithHyderabad

---

## 7. Video Content Outline

1. **Intro (20s):** The recurring production outage problem & project goal.
2. **Tech Stack & Setup (25s):** React + FastAPI + Groq + Hindsight + Band AI Desktop.
3. **Demo Step 1 (40s):** First DB timeout -> cold diagnosis -> engineer feedback -> retain in Hindsight.
4. **Demo Step 2 & Judges' Feature (45s):** Recurring timeout -> Before vs. After Memory comparison.
5. **Demo Step 3 (35s):** Deadlock `40P01` -> memory-informed differentiation without blind repetition.
6. **Memory Center, Chat & Persistence (35s):** Live `arecall`/`areflect` + restart durability + closing takeaway.
