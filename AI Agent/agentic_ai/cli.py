import argparse
import asyncio

from .orchestrator import Orchestrator


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Agentic AI command center")
    parser.add_argument("objective", nargs="+", help="Objective for the agent team")
    args = parser.parse_args()

    orchestrator = Orchestrator()
    run = asyncio.run(orchestrator.run(" ".join(args.objective)))
    print(f"Run: {run.id}")
    print(f"Status: {run.status.value}")
    print()
    print(run.result)


if __name__ == "__main__":
    main()
