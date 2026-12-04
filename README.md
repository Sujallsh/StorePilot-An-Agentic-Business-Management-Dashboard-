# StorePilot

**An e-commerce analytics dashboard with an AI-assisted business manager.**

StorePilot helps small online retailers understand where their profit goes. It turns a fictional clothing store’s orders, products, expenses, marketing spend, and returns into a dashboard that answers questions like “Why did profit fall while revenue increased?”

**Stack:** Astro · React · Recharts · Python · FastAPI · Pydantic · OpenRouter

## Dashboard preview

> **Screenshot placeholder** · Dashboard overview showing the KPI cards, revenue trend, and prioritized insights.

<!-- Add the screenshot at docs/screenshots/dashboard.png, then replace the placeholder above with this image:
![StorePilot dashboard showing KPI cards, the revenue trend, and prioritized business insights](docs/screenshots/dashboard.png)
-->

## What you can do

- **Track performance.** Compare revenue, net profit, profit margin, and expenses across reporting periods.
- **Investigate profit leaks.** Review evidence and estimated impact for issues such as marketing overspend, expensive returns, and low product margins.
- **Inspect products.** Compare revenue, profit, margin, units sold, and stock at the product level.
- **Ask a business question.** Get a plain-language explanation alongside evidence and suggested follow-ups. The dashboard and local Q&A work with the included data and require no API key.

## How it works

1. **Calculate.** The [Python analytics engine](backend/app/services/analytics.py) reads the bundled CSVs, calculates KPIs, and identifies issues using explicit business rules.
2. **Serve and visualize.** [FastAPI](backend/app/main.py) exposes typed dashboard and Q&A endpoints. The [React dashboard](frontend/src/App.jsx) runs inside an Astro page and renders charts with Recharts.
3. **Explain.** The [Q&A service](backend/app/services/agent.py) sends the question and a structured summary of the calculated metrics and findings to OpenRouter. If the provider is unavailable or unconfigured, it uses local rule-based Q&A and returns a warning.

Python owns the financial calculations, so dashboard metrics are reproducible from the same CSVs and the application can still answer common questions without the model. The current demo uses a fixed fictional dataset. CSV upload and live store integrations are outside its current scope.

## Run locally

Use Python 3.10+ and Node.js 24 with npm. The commands below are for PowerShell and assume you’re starting in the repository root.

**Terminal 1 · API**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

**Terminal 2 · Dashboard**

```powershell
cd frontend
npm ci
npm run dev -- --port 5173
```

Open the [dashboard](http://127.0.0.1:5173) or the [interactive API docs](http://127.0.0.1:8000/docs).

### Optional OpenRouter setup

From `backend`, run `Copy-Item .env.example .env`, set `OPENROUTER_API_KEY` in `.env`, and restart the API. The [example configuration](backend/.env.example) includes the primary and fallback model settings. Keep `.env` local. Git already ignores it.

## Two-minute demo

1. Start at the KPI cards and use the revenue trend and expense breakdown to see how sales and costs changed.
2. Read the top insight card and look for the metric behind its recommendation.
3. Select **Ask StorePilot**, then ask **“Why did profit fall while revenue increased?”** and compare the explanation with the dashboard figures.

## Checks

```powershell
# From backend/
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# From frontend/
npm run check
npm run build
```
