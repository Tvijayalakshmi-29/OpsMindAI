# OpsMind AI — Testing Guide

## 1. Automated Test Suites

### Backend Tests (`pytest`)
Located in `backend/tests/`:
- `test_sanitizer.py`: Secret/JWT/DB-URI redaction, file extension/size/UTF-8 upload validation.
- `test_hindsight_service.py`: `retain_incident`, `recall_similar`, `reflect_lessons`, secret stripping before Hindsight retain, and explicit error surfacing when Hindsight fails (`FakeHindsightSDKClient`).
- `test_agent_workflow.py`: JSON extraction (`<think>` tag & fence stripping), malformed/missing tool-call argument handling, Groq rate-limit error propagation, malformed JSON retries, and Before/After Memory differentiation (`FakeGroqClient`).
- `test_api_endpoints.py`: Full HTTP lifecycle (`GET /api/health`, `POST /api/demo/run/...`, `POST /api/incidents/{id}/feedback`, `POST /api/incidents/compare-memory`, `POST /api/chat`, `GET /api/memory`, `GET /api/analytics/overview`, invalid inputs returning 422/400/404).

Run backend tests:
```powershell
cd backend
.\.venv\Scripts\pytest.exe tests -v
```

### Frontend Tests (`Vitest` + React Testing Library)
Located in `frontend/src/tests/`:
- `App.test.tsx`: Dashboard KPI rendering and dark/light theme toggle.
- `IncidentAnalyzer.test.tsx`: Log input, analysis submission, diagnosis rendering, and feedback confirmation form.

Run frontend build + tests:
```powershell
cd frontend
npm run build
npm test
```

## 2. Test Doubles vs. Live Integration
- Automated tests use documented test doubles (`FakeHindsightSDKClient`, `FakeGroqClient`, and mocked `fetch`) so they run deterministically offline without consuming external API quota.
- Live integration against **Groq Cloud** and **Hindsight Cloud / Self-Hosted** is verified via `/api/health` and the Guided Demo walkthrough once valid `GROQ_API_KEY` and `HINDSIGHT_API_KEY` values are configured in `.env`.
