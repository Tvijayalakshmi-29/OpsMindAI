# OpsMind AI — Setup Guide

## 1. Prerequisites
- **Python 3.11+** (tested on Python 3.13.7)
- **Node.js 20+** and **npm 10+** (tested on Node v22.19.0)
- **Groq API Key** — [console.groq.com/keys](https://console.groq.com/keys)
- **Hindsight Account or Self-Hosted Server** — [ui.hindsight.vectorize.io](https://ui.hindsight.vectorize.io) / [hindsight.vectorize.io](https://hindsight.vectorize.io/)
- **Band AI Desktop** (Hackathon participant requirement) — [band.ai](https://www.band.ai)

---

## 2. Configure Band AI Desktop
1. Download and install **Band AI Desktop** from [https://www.band.ai](https://www.band.ai).
2. Sign in with your hackathon participant account and keep Band AI Desktop running alongside your local development environment for multi-agent collaboration workflows.

---

## 3. Configure Hindsight Persistent Memory

### Option A: Hindsight Cloud (Recommended for Hackathon)
1. Sign up / log in at [https://ui.hindsight.vectorize.io](https://ui.hindsight.vectorize.io) (or [https://ui.hindsight.ai](https://ui.hindsight.ai)).
2. Create an API key (starts with `hs_...`).
3. Set in `.env`:
   ```env
   HINDSIGHT_API_URL=https://api.hindsight.ai
   HINDSIGHT_API_KEY=hs_your_actual_key_here
   HINDSIGHT_BANK_ID=opsmind-incidents
   ```

### Option B: Self-Hosted Hindsight (Docker or Bare Metal)
- **Docker:**
  ```bash
  docker run -it -p 8888:8888 -p 9999:9999 \
    -e HINDSIGHT_API_LLM_PROVIDER=groq \
    -e HINDSIGHT_API_LLM_API_KEY=$GROQ_API_KEY \
    -v hindsight-data:/home/hindsight/.pg0 \
    images.hindsight.ai/hindsight:latest
  ```
- **Bare Metal Python:**
  ```bash
  pip install hindsight-api
  export HINDSIGHT_API_LLM_PROVIDER=groq
  export HINDSIGHT_API_LLM_API_KEY=gsk_your_key
  hindsight-api
  ```
- Set in `.env`:
  ```env
  HINDSIGHT_API_URL=http://localhost:8888
  HINDSIGHT_API_KEY=
  HINDSIGHT_BANK_ID=opsmind-incidents
  ```

---

## 4. Configure `.env`

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace:
- `GROQ_API_KEY=your_groq_api_key_here`
- `HINDSIGHT_API_KEY=your_hindsight_api_key_here`

---

## 5. Install & Run Locally

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
```

Verify health at `http://localhost:8000/api/health` and open the UI at `http://localhost:5173`.
