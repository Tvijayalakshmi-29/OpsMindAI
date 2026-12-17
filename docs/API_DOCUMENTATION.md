# OpsMind AI — API Documentation

Base URL (local): `http://localhost:8000`  
Interactive OpenAPI Docs: `http://localhost:8000/docs`

---

## Health

### `GET /api/health`
Returns backend database status, Groq configuration status, and live Hindsight connectivity (`hindsight_connected`, `hindsight_bank_id`, `hindsight_error`).

---

## Incidents

### `POST /api/incidents/analyze`
Sanitizes pasted logs, recalls similar Hindsight incidents, runs the Groq tool-calling workflow, retains the incident in Hindsight, and stores metadata in SQLite.

**Request Body:**
```json
{
  "logs": "2026-12-17T08:12:04Z ERROR HikariPool-1 - Connection is not available...",
  "service_name": "checkout-service",
  "deployment_version": "v2.14.0",
  "title": "Optional custom title",
  "is_synthetic_demo": false
}
```

### `POST /api/incidents/upload`
Multipart form upload (`file`: `.log`, `.txt`, `.json`, max 1 MB; `service_name`, `deployment_version`, optional `title`).

### `POST /api/incidents/{incident_id}/feedback`
Records engineer confirmation (`solution_worked`, `actual_resolution`, `engineer_feedback`, `resolution_time_minutes`) and updates Hindsight persistent memory via `aretain`.

### `POST /api/incidents/compare-memory`
**Before Memory vs. After Memory** endpoint. Runs stateless analysis (`without_hindsight`) and memory-augmented analysis (`with_hindsight`) on the same logs.

### `GET /api/incidents`
Supports query filters: `search`, `severity`, `status`, `worked` (`true` | `false`).

### `GET /api/incidents/{incident_id}`
Fetch a single incident record by ID.

---

## Hindsight Memory Center

### `GET /api/memory`
Lists stored memory units from the Hindsight bank (`alist_memories`) alongside local SQLite incident relationships.

### `POST /api/memory/recall`
Body: `{ "query": "...", "budget": "low" | "mid" | "high" }` — invokes Hindsight `arecall`.

### `POST /api/memory/reflect`
Body: `{ "query": "...", "budget": "low" | "mid" | "high", "context": "..." }` — invokes Hindsight `areflect`.

---

## AI Chat Assistant

### `GET /api/chat/history?session_id=default`
Returns stored conversation messages for the active session.

### `POST /api/chat`
Body: `{ "message": "...", "session_id": "default" }` — queries Hindsight `arecall` + `areflect` and synthesizes a grounded answer with Groq.

---

## Analytics & Demo Mode

### `GET /api/analytics/overview`
Returns total, active, resolved, failed, and recurring incident counts, average resolution time, resolution success rate, severity distribution, error categories, and daily trends.

### `GET /api/demo/scenarios`
Returns the 3 synthetic demonstration scenarios (`db_timeout_first`, `db_timeout_recurring`, `db_deadlock_different`).

### `POST /api/demo/run/{scenario_key}`
Executes a synthetic demo scenario through the full live pipeline.

### `DELETE /api/demo/reset`
Deletes synthetic demo records (`is_synthetic_demo=true`) from local SQLite metadata.
