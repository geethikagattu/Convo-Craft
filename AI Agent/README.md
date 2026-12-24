# Agentic AI Command Center

A small Python project that demonstrates the building blocks of an agentic workflow: planning, delegating work to specialized agents, running independent work in parallel, using tools, and reviewing the result.

> **Demo limitation:** The agents are deterministic examples, not connected to an LLM or live research sources. The researcher returns an evidence checklist, and the analyst returns a basic objective profile; they do not fetch or verify real-world facts. Treat this as an orchestration starter, not as an autonomous source of factual advice.

## What it demonstrates

- **Task planning:** The planner decomposes an objective into a short plan.
- **Multi-agent collaboration:** Researcher and analyst agents work on the objective independently.
- **Parallel execution:** The orchestrator runs those workers concurrently with `asyncio.gather`.
- **Tool use:** Agents call tools from an allowlisted registry (`utc_time`, `word_count`, and a restricted arithmetic calculator).
- **Review step:** A critic agent adds a quality checklist before the final result is assembled.
- **Interfaces:** Run objectives from the command line or submit them through a FastAPI service.

## Workflow

```text
Objective
   |
Planner
   |
   +---- Researcher ----+
   |                    |  (parallel)
   +---- Analyst -------+
   |
Critic
   |
Combined result
```

The main components are in `agentic_ai/`:

- `agents.py` defines the four agent roles.
- `orchestrator.py` coordinates the plan, parallel workers, critic, and result.
- `tools.py` defines the callable tool registry.
- `api.py` exposes the HTTP endpoints, and `cli.py` provides the command-line entry point.

## Requirements and setup

Python 3.11 or newer is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]"
```

## Run from the command line

```bash
python3 -m agentic_ai.cli "Analyze market risk and calculate launch revenue"
```

The command prints a run ID, status, plan, agent outputs, and review checklist.

## Run the API

Start the server from this directory:

```bash
uvicorn agentic_ai.api:app --reload
```

Submit an objective:

```bash
curl -X POST http://127.0.0.1:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"objective":"Compare renewable energy markets and recommend a launch strategy"}'
```

The response includes the run ID, status, final result, and each agent step, including tool calls. Other endpoints:

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check that the API is running |
| `GET` | `/tools` | List registered tools |
| `POST` | `/runs` | Execute an objective |
| `GET` | `/runs/{run_id}` | Retrieve a run in the current server process |

Run records are held in memory and are lost when the server stops.

## Run tests

```bash
python3 -m pytest
```

The tests cover the orchestration flow, empty-objective validation, and calculator input restrictions.

## Extending the demo

To connect a model provider, replace the deterministic logic in the agent `run` methods with provider calls while keeping tool access explicit through `ToolRegistry`. For production use, also consider persistent run storage, timeouts and cancellation, authentication, rate limits, and validation of model-requested tool arguments.
