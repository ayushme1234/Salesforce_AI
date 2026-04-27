# Salesforce AI Assistant — beginner deployment guide

A chatbot that answers Salesforce questions by searching documentation and reasoning step-by-step. This guide walks you through deploying it **completely free** even if you've never deployed anything before.

> **Prefer a printable version?** A full PDF guide with screenshots and visuals is included as `DEPLOYMENT_GUIDE.pdf` in this zip.

---

## What you'll have when you're done

A live website like `https://your-app.vercel.app` that anyone can visit, where they can ask Salesforce questions and get reasoned answers with source citations. **Total monthly cost: $0.** No credit card required anywhere.

---

## What we'll use and why

| Tool | What it does | Why it's free |
| --- | --- | --- |
| **GitHub** | Stores your code | Free forever for public repos |
| **Groq** | Runs the AI model (Llama 3.3 70B) | 14,400 free requests/day, no card needed |
| **Render** | Hosts the backend (Python server) | Free web service (ephemeral storage) |
| **Vercel** | Hosts the frontend (the website you visit) | Free hobby plan |
| **UptimeRobot** | Pings your backend every 5 min so it doesn't sleep | Free for up to 50 monitors |

---

## Architecture (visual)

```
   You type a question on the website
              │
              ▼
   ┌──────────────────────────┐
   │  Frontend on Vercel      │  ← React app, the UI you see
   │  https://*.vercel.app    │
   └──────────────┬───────────┘
                  │  (HTTPS)
                  ▼
   ┌──────────────────────────┐
   │  Backend on Render        │  ← FastAPI server
   │  https://*.onrender.com   │
   └──┬───────────┬────────────┘
      │           │
      │           └──────────► Groq API (the brain — Llama 3.3 70B)
      │
      └──────────► ChromaDB on Render's disk (the memory — your docs)
```

---

## Before you start — what to install on your computer

You only need these to push code to GitHub. After that, everything happens in your web browser.

1. **Git** — for pushing code. Download from <https://git-scm.com/downloads> and install with all defaults.
2. A free **GitHub account** — sign up at <https://github.com/signup> if you don't have one.

That's it. You do NOT need Python, Node.js, Docker, or anything else just to deploy.

---

## Part 1 — Get the code onto GitHub (5 minutes)

GitHub is where your code lives. Render and Vercel will read it from there.

### Step 1.1: Create a new GitHub repository

1. Go to <https://github.com/new>.
2. Repository name: `salesforce-ai-assistant`
3. Keep it **Public** (free deploys require public repos on most plans).
4. **DO NOT** check "Add a README", "Add .gitignore", or "Choose a license". The zip already has these.
5. Click **Create repository**.
6. Leave that page open — you'll need the URL on the next step.

### Step 1.2: Push the code

Open a terminal:
- **Windows**: press `Win`, type `cmd`, press Enter
- **Mac**: press `⌘ + Space`, type `terminal`, press Enter
- **Linux**: open Terminal from your applications

Then run these commands one at a time. Replace `YOUR-USERNAME` with your actual GitHub username on the second-to-last line.

```bash
# Go to wherever you unzipped the project. For example:
cd ~/Downloads/salesforce-ai-assistant-deploy
# (Windows users: cd %USERPROFILE%\Downloads\salesforce-ai-assistant-deploy)

# Initialize git and commit everything
git init
git add .
git commit -m "Initial commit"
git branch -M main

# Connect to your GitHub repo and push
git remote add origin https://github.com/YOUR-USERNAME/salesforce-ai-assistant.git
git push -u origin main
```

If git asks for a username and password, the password is actually a **Personal Access Token**, not your GitHub password. Generate one at <https://github.com/settings/tokens> (Classic, with the "repo" scope checked).

Refresh your GitHub repo page — you should see all the files. ✅

---

## Part 2 — Get a free Groq API key (2 minutes)

Groq runs the Llama 3.3 70B model that powers the agent. The free tier is generous: 14,400 requests/day, no credit card.

1. Go to <https://console.groq.com>.
2. Click **Sign in** → sign up with email or your Google account.
3. Once logged in, click **API Keys** in the left sidebar.
4. Click **Create API Key**, name it `salesforce-ai`, click **Submit**.
5. **Copy the key immediately** — it looks like `gsk_xxxxxxxxxxxxxxxxxxxxxxxx`. You can't see it again after closing the dialog.
6. Paste it into a temporary text file. You'll need it in Part 3.

✅ You now have a Groq API key.

---

## Part 3 — Deploy the backend on Render (10 minutes)

Render hosts Python servers for free. Our backend (FastAPI) goes here. ChromaDB lives in the service's local filesystem — note that on Render's free tier, this storage is ephemeral, so the docs need to be re-ingested whenever the service redeploys (covered in Part 4). It's a 30-second command.

### Step 3.1: Create a Render account

1. Go to <https://dashboard.render.com>.
2. Click **Get Started** → **Sign in with GitHub**.
3. Authorize Render to read your repos.

### Step 3.2: Deploy with the included Blueprint

Your project includes a `render.yaml` file that tells Render exactly how to deploy.

1. In Render, click **New +** (top right) → **Blueprint**.
2. Click **Connect a repository**, find `salesforce-ai-assistant`, and click **Connect**.
3. Render reads `render.yaml` and shows you the planned services. You should see:
   - 1 Web Service: `salesforce-ai-backend` (Free plan, Python 3)

### Step 3.3: Fill in the environment variables

Render will prompt you for the variables marked `sync: false` in `render.yaml`. Fill them in:

| Variable | What to type |
| --- | --- |
| `GROQ_API_KEY` | The `gsk_…` key you copied in Part 2 |
| `CORS_ORIGINS` | `*` for now — we'll tighten this in Part 5 |
| `INGEST_TOKEN` | Any random string. Pick something like `mysecret123!@#` and save it somewhere — you'll need it in Part 4. |

Click **Apply**. Render starts building. **First build takes 6–10 minutes** because it has to download the embedding model (~80 MB) and PyTorch CPU (~200 MB).

### Step 3.4: Wait for the green status

Watch the **Logs** tab. When you see `Uvicorn running on http://0.0.0.0:10000` and the status badge in the top right turns **Live** (green), you're done.

Copy your backend URL. It looks like:
```
https://salesforce-ai-backend-xxxx.onrender.com
```

### Step 3.5: Test it

Open this URL in your browser, replacing the placeholder:
```
https://salesforce-ai-backend-xxxx.onrender.com/health
```

You should see something like:
```json
{
  "status": "ok",
  "groq_configured": true,
  "model": "llama-3.3-70b-versatile",
  "chunk_count": 0
}
```

`chunk_count: 0` is expected — we haven't loaded the docs yet. That's Part 4.

✅ Backend deployed.

---

## Part 4 — Load the documentation (3 minutes)

The vector store is empty right after deploy. We need to load the bundled Salesforce guide into it.

### Easiest method: use the built-in API docs

1. Open `https://salesforce-ai-backend-xxxx.onrender.com/docs` in your browser. This is a free interactive API explorer FastAPI generates automatically.
2. Click on **POST /ingest** to expand it.
3. Click **Try it out**.
4. In the **Request body** field, paste the JSON below. **Replace the `documents` field** by opening `backend/data/sample_docs/salesforce_guide.txt` from the unzipped folder, copying the entire file, and pasting it as a single string (escape any quotes, OR use the second method below for less hassle).

If pasting the doc into a JSON field feels fiddly, use this method instead:

### Easier method: use the bundled Python script

Open a terminal and run (you do need Python 3.10+ installed for this one-time step — get it from <https://www.python.org/downloads/> if you don't have it):

```bash
# From inside the unzipped project folder
python scripts/push_docs_to_backend.py \
  --url https://salesforce-ai-backend-xxxx.onrender.com \
  --dir backend/data/sample_docs \
  --token mysecret123!@#
```

(Use the same `INGEST_TOKEN` value you set in Part 3.)

You should see:
```
▶ Posting 1 document(s) to https://salesforce-ai-backend-xxxx.onrender.com/ingest …
✓ 200 {"ingested":14,"collection":"salesforce_docs","message":"Successfully ingested 14 chunk(s)..."}
```

Confirm it worked by refreshing the `/health` endpoint — `chunk_count` should now be **14**.

✅ Documents loaded.

---

## Part 5 — Deploy the frontend on Vercel (5 minutes)

Vercel hosts the website (the React UI). It's the URL your users will visit.

### Step 5.1: Create a Vercel account

1. Go to <https://vercel.com/signup>.
2. Click **Continue with GitHub** → authorize.

### Step 5.2: Import the project

1. On the Vercel dashboard, click **Add New…** → **Project**.
2. Find `salesforce-ai-assistant` in the list and click **Import**.
3. Configure the project:
   - **Framework Preset**: Vite (auto-detected)
   - **Root Directory**: click **Edit** → select `frontend`
   - Leave Build Command, Output Directory, and Install Command at their defaults
4. Expand **Environment Variables** and add:
   - **Key**: `VITE_API_BASE_URL`
   - **Value**: your Render backend URL from Part 3 (e.g. `https://salesforce-ai-backend-xxxx.onrender.com`) — no trailing slash!
5. Click **Deploy**.

After ~2 minutes you'll see a confetti animation and your live URL, like `https://salesforce-ai-assistant.vercel.app`. Click it.

### Step 5.3: Lock down CORS

You set `CORS_ORIGINS=*` in Part 3 to get going. Now restrict it to only your Vercel URL.

1. Go back to Render → click your `salesforce-ai-backend` service → **Environment** (left sidebar).
2. Edit `CORS_ORIGINS` → change `*` to your full Vercel URL, e.g. `https://salesforce-ai-assistant.vercel.app`.
3. **Save Changes**. Render will auto-redeploy in ~1 minute.

✅ Frontend deployed and locked down.

---

## Part 6 — Keep the backend awake (2 minutes)

Render's free tier puts your backend to sleep after 15 minutes with no traffic. Cold-starting again takes 30–60 seconds. We fix this with a free pinger.

1. Go to <https://uptimerobot.com/signUp>. Sign up (free, no card).
2. After verifying your email, click **+ New monitor**.
3. Set:
   - **Monitor Type**: HTTPS
   - **Friendly Name**: Salesforce AI backend
   - **URL**: `https://salesforce-ai-backend-xxxx.onrender.com/health`
   - **Monitoring Interval**: 5 minutes
4. **Create Monitor**.

UptimeRobot will now ping your backend every 5 minutes. Render counts that as traffic and never sleeps the service.

✅ All done.

---

## You did it 🎉

Visit your Vercel URL and click one of the four sample prompts. You should see:

1. The agent reasoning trace stream in (Thought → Tool used → Tool result)
2. The final answer typewriter into place
3. Source citation chips appear underneath

---

## Troubleshooting

| What you see | What's wrong | Fix |
| --- | --- | --- |
| Frontend says **"groq key missing"** | `GROQ_API_KEY` env var didn't save on Render | Render → service → Environment → re-add it → save |
| Frontend shows **"0 chunks"** | Either you skipped Part 4, or the service was redeployed (free tier storage is ephemeral) | Run the ingest script from Part 4 again |
| **CORS error** in browser console | Vercel URL doesn't match the one you pasted into `CORS_ORIGINS` | Check for typos, no trailing slash, no `http://` (must be `https://`) |
| First request hangs **30–60 seconds** | Backend was sleeping | UptimeRobot monitor not set up yet — do Part 6 |
| **401 Unauthorized** when ingesting | Wrong `INGEST_TOKEN` | Use the same value you set on Render |
| **429 Too Many Requests** from Groq | You hit the daily limit (14,400 requests) | Wait until midnight UTC, or add a card on Groq for pay-as-you-go |
| `git push` asks for password | GitHub doesn't accept passwords | Use a Personal Access Token from <https://github.com/settings/tokens> |
| Render build fails on `torch` | Out of memory on free tier (rare) | The included pin uses CPU-only torch. If still failing, see "Manual deploy" below. |

If you get truly stuck, every step in this guide has a corresponding screenshot in the included `DEPLOYMENT_GUIDE.pdf`.

---

## Cost summary (verified)

| Service | What it costs | Limits we'll likely hit |
| --- | --- | --- |
| GitHub | $0/month | None for public repos |
| Groq | $0/month | 14,400 requests/day |
| Render Web Service | $0/month | Sleeps after 15 min idle (UptimeRobot fixes this); storage is ephemeral, re-ingest on redeploy |
| Vercel | $0/month | 100 GB bandwidth, plenty for any demo |
| UptimeRobot | $0/month | Up to 50 monitors at 5-min intervals |
| **TOTAL** | **$0/month** | No card on file anywhere |

---

## What's actually in this project

```
salesforce-ai-assistant-deploy/
├── README.md                       ← this file
├── DEPLOYMENT_GUIDE.pdf            ← printable visual walkthrough
├── render.yaml                     ← Render auto-config
│
├── frontend/                       ← React app, deploys to Vercel
│   ├── src/components/             ← ChatWindow, MessageBubble, AgentTrace, ...
│   ├── src/hooks/                  ← useChat, useStreamingResponse
│   ├── package.json · vite.config.js · tailwind.config.js · vercel.json
│
├── backend/                        ← Python FastAPI app, deploys to Render
│   ├── app/agent/executor.py       ← LangChain ReAct agent (uses Groq)
│   ├── app/agent/tools/            ← search_docs, get_code_snippet, direct_answer
│   ├── app/vectorstore/            ← ChromaDB + local HuggingFace embeddings
│   ├── app/routes/                 ← /chat (SSE streaming), /ingest, /health
│   ├── app/main.py                 ← FastAPI entry point + CORS
│   ├── requirements.txt · runtime.txt · .env.example · Dockerfile
│   └── data/sample_docs/salesforce_guide.txt
│
└── scripts/
    ├── push_docs_to_backend.py     ← upload docs to your live backend
    ├── ingest_docs.py              ← upload docs to a local backend
    ├── test_agent.py               ← run agent locally (one message)
    └── setup.sh                    ← one-command local dev setup
```

---

## Want to run it locally first?

Optional — you can totally just deploy without ever running it on your machine. But if you want to:

```bash
# 1) Make sure Python 3.10+ and Node 18+ are installed
# 2) Run the bundled setup script
chmod +x scripts/setup.sh && ./scripts/setup.sh

# 3) Edit backend/.env and paste your GROQ_API_KEY
# 4) Load the docs
python scripts/ingest_docs.py --dir backend/data/sample_docs

# 5) Backend (terminal 1)
cd backend && source .venv/bin/activate && uvicorn app.main:app --reload

# 6) Frontend (terminal 2)
cd frontend && npm run dev
```

Open <http://localhost:5173>.

---

## License

MIT — do whatever you want with this.
