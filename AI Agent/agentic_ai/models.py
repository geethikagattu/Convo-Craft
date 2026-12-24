from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class RunStatus(str, Enum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class AgentStep:
    agent: str
    action: str
    output: str
    tool_calls: list[str] = field(default_factory=list)
    started_at: str = field(default_factory=utc_now)
    completed_at: str | None = None


@dataclass
class TaskPlan:
    objective: str
    tasks: list[str]
    rationale: str


@dataclass
class AgentRun:
    id: str
    objective: str
    status: RunStatus = RunStatus.RUNNING
    result: str = ""
    steps: list[AgentStep] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)
    completed_at: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

