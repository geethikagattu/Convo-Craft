# Agentic AI Command Center

A focused multi-agent Python project demonstrating:

- Autonomous planning and task decomposition
- Parallel execution with `asyncio.gather`
- Agent roles: planner, researcher, analyst, and critic
- Tool use through a typed, allowlisted tool registry
- A quality gate that reviews unsupported claims
- A CLI and FastAPI HTTP interface

This starter intentionally uses deterministic agent behavior. It can be connected to any model provider by replacing agent methods with model calls; orchestration and tool boundaries remain the same.

## Run

```bash
python3 -m agentic_ai.cli "Analyze market risk and calculate launch revenue"
```

Start the API:

```bash
uvicorn agentic_ai.api:app --reload
```

Create a run:

```bash
curl -X POST http://127.0.0.1:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"objective":"Compare renewable energy markets and recommend a launch strategy"}'
```

## Test

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```
