import asyncio

from agentic_ai.orchestrator import Orchestrator
from agentic_ai.tools import ToolError, ToolRegistry


def test_orchestrator_completes_parallel_run():
    run = asyncio.run(
        Orchestrator().run("Analyze market risk and calculate revenue for a new launch")
    )
    assert run.status.value == "completed"
    assert {step.agent for step in run.steps} == {
        "planner",
        "researcher",
        "analyst",
        "critic",
    }
    assert "Objective:" in run.result


def test_empty_objective_is_rejected():
    async def execute():
        await Orchestrator().run("   ")

    try:
        asyncio.run(execute())
    except ValueError as exc:
        assert "objective" in str(exc)
    else:
        raise AssertionError("Empty objective should fail")


def test_calculator_tool_rejects_code():
    registry = ToolRegistry()
    assert registry.call("calculator", expression="10 + 5 * 2") == 20
    try:
        registry.call("calculator", expression="__import__('os').getcwd()")
    except ToolError:
        pass
    else:
        raise AssertionError("Unsafe calculator input should fail")
