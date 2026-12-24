from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .orchestrator import Orchestrator

app = FastAPI(
    title="Agentic AI Command Center",
    version="0.1.0",
    description="Parallel multi-agent orchestration with tool use",
)
orchestrator = Orchestrator()


class RunRequest(BaseModel):
    objective: str


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/tools")
async def tools() -> dict[str, list[str]]:
    return {"tools": list(orchestrator.tools.names)}


@app.post("/runs", status_code=202)
async def create_run(request: RunRequest) -> dict:
    run = await orchestrator.run(request.objective)
    return as_dict(run)


@app.get("/runs/{run_id}")
async def get_run(run_id: str) -> dict:
    run = orchestrator.runs.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return as_dict(run)


def as_dict(run) -> dict:
    result = {
        "id": run.id,
        "objective": run.objective,
        "status": run.status.value,
        "result": run.result,
        "steps": [
            {
                "agent": step.agent,
                "action": step.action,
                "output": step.output,
                "tool_calls": step.tool_calls,
                "started_at": step.started_at,
                "completed_at": step.completed_at,
            }
            for step in run.steps
        ],
        "created_at": run.created_at,
        "completed_at": run.completed_at,
        "metadata": run.metadata,
    }
    return result
