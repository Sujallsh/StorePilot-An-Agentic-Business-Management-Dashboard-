# StorePilot

**StorePilot: An Agentic Business Management Dashboard** helps small e-commerce owners understand performance, detect profit leaks and prioritize improvements.

StorePilot combines deterministic business calculations with `LiquidAI/LFM3-1.7B` through Hugging Face Inference Providers. The model explains calculated evidence and answers the owner's specific question; Python performs all financial calculations.

## Current features

- Revenue, profit, margin and expense KPIs
- Revenue trend and expense breakdown
- Product-level revenue, margin and stock analysis
- Detection of marketing overspend, costly returns and weak product margins
- Manager Q&A backed by calculated evidence
- Hugging Face response generation with an explicit local fallback
- Fictional clothing-store dataset for repeatable demonstrations
- FastAPI documentation at `http://localhost:8000/docs`

## Project structure

```text
StorePilot/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models.py
│   │   └── services/analytics.py
│   ├── data/
│   ├── tests/
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   └── styles.css
    └── package.json
```

## Run the backend

```powershell
cd C:\Users\sujal\AfnaiProjects\StorePilot\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

## Run the dashboard

Open another PowerShell window:

```powershell
cd C:\Users\sujal\AfnaiProjects\StorePilot\frontend
npm run dev
```

Then open `http://localhost:5173`.

## Run checks

```powershell
cd C:\Users\sujal\AfnaiProjects\StorePilot\backend
.\.venv\Scripts\python -m unittest discover -s tests -v

cd ..\frontend
npm run build
```

## Configure Hugging Face

Copy `.env.example` to `.env`, then place your private token in `.env`:

```env
STOREPILOT_MODEL=LiquidAI/LFM3-1.7B
HF_TOKEN=your_private_token
```

Never commit `.env`. The repository already ignores it.

## Next milestone

1. Expose each analytics function as a typed agent tool.
2. Add a manager, analyst and verification workflow.
3. Store investigation traces and recommendations.
4. Add CSV upload and schema validation.

