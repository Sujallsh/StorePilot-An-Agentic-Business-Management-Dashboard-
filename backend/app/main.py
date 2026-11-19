from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models import AgentStatus, DashboardResponse, ManagerAnswer, ManagerQuestion
from app.services.agent import StorePilotAgent
from app.services.analytics import BusinessAnalytics


app = FastAPI(
    title="StorePilot API",
    description="Business analytics and agent tools for the StorePilot dashboard.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "StorePilot API"}


@app.get("/api/dashboard", response_model=DashboardResponse)
def dashboard() -> DashboardResponse:
    return BusinessAnalytics().dashboard()


@app.post("/api/manager/ask", response_model=ManagerAnswer)
def ask_manager(payload: ManagerQuestion) -> ManagerAnswer:
    return StorePilotAgent().answer(payload.question)


@app.get("/api/manager/status", response_model=AgentStatus)
def manager_status() -> AgentStatus:
    agent = StorePilotAgent()
    return AgentStatus(configured=agent.configured, model=agent.model)

