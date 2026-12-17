# OpsMind AI — Public Deployment Guide

This guide explains how to deploy **OpsMind AI** to a public URL so anyone (judges, teammates, or users) can access it online.

---

## Option 1: Single-URL Public Deployment on Render (Recommended — Free Tier)

[render.yaml](../render.yaml) is pre-configured to build both the React frontend and FastAPI backend into **one single public HTTPS URL** (`https://opsmind-ai.onrender.com`), with `SERVE_STATIC_FRONTEND=true` so FastAPI serves `/api/*` and the React SPA together with zero CORS headaches.

### Steps:
1. Push this repository to **GitHub** (ensure `.env` is **not** committed — it is already in `.gitignore`).
2. Go to **[https://dashboard.render.com](https://dashboard.render.com)** → **New +** → **Blueprint**.
3. Connect your GitHub repository (`OpsMind-AI`). Render reads `render.yaml` automatically.
4. Enter the two secret environment variables when prompted:
   - `GROQ_API_KEY`: Your Groq API key
   - `HINDSIGHT_API_KEY`: Your Hindsight Cloud API key
5. Click **Apply** and wait for the build to finish.
6. Open your public Render URL and verify `/api/health` returns `"status": "healthy"`.

---

## Option 2: Split Deployment (Vercel Frontend + Render/Railway Backend)

1. Deploy `backend/` on **Render** or **Railway** with:
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Env vars: `GROQ_API_KEY`, `HINDSIGHT_API_KEY`, `HINDSIGHT_API_URL=https://api.hindsight.ai`, `CORS_ORIGINS=https://your-vercel-app.vercel.app`
2. Deploy `frontend/` on **Vercel** ([vercel.json](../frontend/vercel.json) is included for SPA routes):
   - Root directory: `frontend`
   - Env var: `VITE_API_BASE_URL=https://your-backend-url.onrender.com`

---

## Option 3: Quick Public Share via Cloudflare Tunnel (Zero Cloud Setup)

If you want to expose your currently running local machine immediately for a live demo:
1. Install `cloudflared` (`winget install Cloudflare.cloudflared`).
2. Run OpsMind locally with `SERVE_STATIC_FRONTEND=true` (after `npm run build` in `frontend/`):
   ```powershell
   $env:SERVE_STATIC_FRONTEND="true"
   backend\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --host 0.0.0.0 --port 8000
   ```
3. Expose port `8000`:
   ```powershell
   cloudflared tunnel --url http://127.0.0.1:8000
   ```
4. Share the generated `https://*.trycloudflare.com` URL.
