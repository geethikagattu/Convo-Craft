import asyncio
from dataclasses import replace

from .models import AgentStep
from .tools import ToolRegistry


class BaseAgent:
    name: str

    def __init__(self, tools: ToolRegistry) -> None:
        self.tools = tools

    async def run(self, objective: str) -> AgentStep:
        raise NotImplementedError


class PlannerAgent(BaseAgent):
    name = "planner"

    async def run(self, objective: str) -> AgentStep:
        await asyncio.sleep(0.02)
        words = objective.lower()
        tasks = ["Clarify the intended audience and success criteria"]
        if any(term in words for term in ("market", "company", "competitor", "trend")):
            tasks.append("Research relevant facts and compare alternatives")
        if any(term in words for term in ("calculate", "number", "cost", "revenue", "risk")):
            tasks.append("Perform quantitative analysis and identify assumptions")
        tasks.append("Draft a concise recommendation")
        tasks.append("Critically review unsupported claims")

        tool_time = self.tools.call("utc_time")
        step = AgentStep(
            agent=self.name,
            action="Created execution plan",
            output="\n".join(f"{index + 1}. {task}" for index, task in enumerate(tasks)),
            tool_calls=["utc_time"],
        )
        step.completed_at = tool_time
        return step


class ResearchAgent(BaseAgent):
    name = "researcher"

    async def run(self, objective: str) -> AgentStep:
        await asyncio.sleep(0.08)
        time = self.tools.call("utc_time")
        output = (
            f"Research perspective: break '{objective}' into evidence requirements. "
            "Validate sources, distinguish observations from assumptions, and record confidence."
        )
        step = AgentStep(
            agent=self.name,
            action="Gathered evidence framework",
            output=output,
            tool_calls=["utc_time"],
        )
        step.completed_at = time
        return step


class AnalysisAgent(BaseAgent):
    name = "analyst"

    async def run(self, objective: str) -> AgentStep:
        await asyncio.sleep(0.06)
        count = self.tools.call("word_count", text=objective)
        output = (
            f"Analysis profile: the objective contains {count} words. "
            "Focus on constraints, trade-offs, dependencies, and measurable outcomes."
        )
        step = AgentStep(
            agent=self.name,
            action="Analyzed objective",
            output=output,
            tool_calls=["word_count"],
        )
        step.completed_at = self.tools.call("utc_time")
        return step


class CriticAgent(BaseAgent):
    name = "critic"

    async def run(self, objective: str) -> AgentStep:
        await asyncio.sleep(0.04)
        return AgentStep(
            agent=self.name,
            action="Critiqued draft",
            output=(
                "Review the result for unsupported certainty, missing constraints, "
                "and a fallback plan before presenting it as final."
            ),
        )
