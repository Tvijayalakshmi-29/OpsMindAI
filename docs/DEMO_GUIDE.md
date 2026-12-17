# OpsMind AI — Demo Guide

> **Note:** All built-in demo incidents are explicitly labeled `[SYNTHETIC DEMO DATA]` and do not require access to any live production server.

---

## Prerequisites for Live Demo
1. `.env` configured with valid `GROQ_API_KEY` and `HINDSIGHT_API_KEY` (or self-hosted Hindsight at `http://localhost:8888`).
2. Backend running on `http://localhost:8000` and Frontend running on `http://localhost:5173`.
3. Verify the sidebar status badges show **Hindsight Memory: Connected** and **Groq LLM: Configured**.

---

## 3-Step Self-Learning Demonstration

### Step 1: First Incident — Cold Memory (`db_timeout_first`)
1. Open **Incident Analyzer** (`/analyzer`).
2. Click **Run Step 1** in the **Guided Demo Mode** panel (`checkout-service v2.14.0` HikariCP connection timeout).
3. **Observe:**
   - Similar Hindsight Memories Recalled: `0` (cold start).
   - **New AI Hypotheses** proposes connection pool exhaustion.
   - **Retrieved Historical Facts** is empty.
4. Scroll to **Close the Learning Loop**:
   - Keep **Yes, Solution Worked** selected.
   - Confirm the pre-filled resolution (increasing `maximumPoolSize` from 10 to 30 + fixing unclosed SQLAlchemy/JPA session).
   - Click **Confirm Outcome & Retain in Hindsight**.
   - Verify the badge updates to **Retained in Hindsight**.

### Step 2: Second Incident — Memory Recall (`db_timeout_recurring`)
1. Click **Run Step 2** (`checkout-service v2.15.2` recurring HikariCP timeout).
2. **Observe the difference:**
   - **Similar Incidents Recalled from Hindsight** displays Incident #1's verified memory.
   - **Retrieved Historical Facts** cites Incident #1's confirmed resolution.
   - **Recommended Troubleshooting Steps** prioritizes investigating HikariCP pool limits and session leaks first.

### Step 3: Third Incident — Nuanced Differentiation (`db_deadlock_different`)
1. Click **Run Step 3** (`inventory-service v3.1.0` PostgreSQL `SQLSTATE 40P01` deadlock, where `HikariPool active=6/30 idle=24 waiting=0`).
2. **Observe:**
   - OpsMind recalls previous PostgreSQL memories from Hindsight.
   - Because `idle=24` and `waiting=0`, OpsMind **avoids blindly repeating the connection-pool fix** and diagnoses inconsistent row-lock ordering on `inventory_reservations`.

---

## Judges' Feature: Before Memory vs. After Memory
1. Open **Before vs After** (`/compare`).
2. Click **Step 2: checkout-service** to load the recurring HikariCP timeout logs.
3. Click **Run Before vs After Comparison**.
4. Point out:
   - **Left Card (Without Hindsight):** Generic stateless analysis with `0` historical facts.
   - **Right Card (With Hindsight):** Recalls Incident #1, displays confirmed resolution outcomes, and explains how memory changed triage priority.

---

## Memory Persistence Across Restarts
1. Stop the FastAPI backend (`Ctrl+C`) and restart it (`uvicorn app.main:app --port 8000`).
2. Open **Hindsight Memory** (`/memory`) and run a Recall query (`HikariPool connection timeout`).
3. Confirm memories persist independently of backend process restarts because Hindsight stores them persistently.
