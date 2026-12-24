import asyncio
import uuid
from collections.abc import Iterable

from .agents import AnalysisAgent, CriticAgent, PlannerAgent, ResearchAgent
from .models import AgentRun, AgentStep, RunStatus
from .tools import ToolRegistry


class Orchestrator:
    def __init__(self, tools: ToolRegistry | None = None) -> None:
        self.tools = tools or ToolRegistry()
        self.runs: dict[str, AgentRun] = {}

    async def run(self, objective: str) -> AgentRun:
        objective = objective.strip()
        if not objective:
            raise ValueError("objective must not be empty")

        run_id = str(uuid.uuid4())
        run = AgentRun(id=run_id, objective=objective)
        self.runs[run_id] = run

        try:
            planner = PlannerAgent(self.tools)
            plan_step = await planner.run(objective)
            run.steps.append(plan_step)

            # Research and analysis run concurrently rather than blocking each other.
            worker_steps = await asyncio.gather(
                ResearchAgent(self.tools).run(objective),
                AnalysisAgent(self.tools).run(objective),
            )
            run.steps.extend(worker_steps)

            critic_step = await CriticAgent(self.tools).run(objective)
            run.steps.append(critic_step)

            run.result = self._synthesize(objective, run.steps)
            run.status = RunStatus.COMPLETED
        except Exception as exc:
            run.status = RunStatus.FAILED
            run.metadata["error"] = str(exc)
        finally:
            run.completed_at = __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ).isoformat()
        return run

    @staticmethod
    def _synthesize(objective: str, steps: Iterable[AgentStep]) -> str:
        plan = next((step.output for step in steps if step.agent == "planner"), "")
        research = next((step.output for step in steps if step.agent == "researcher"), "")
        analysis = next((step.output for step in steps if step.agent == "analyst"), "")
        critique = next((step.output for step in steps if step.agent == "critic"), "")
        return (
            f"Objective: {objective}\n\n"
            f"Execution plan:\n{plan}\n\n"
            f"Research: {research}\n\n"
            f"Analysis: {analysis}\n\n"
            f"Quality gate: {critique}"
        )
