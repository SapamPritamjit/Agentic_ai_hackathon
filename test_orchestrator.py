import asyncio
import traceback


async def run_orchestrator_smoke() -> bool:
    from app.orchestrator import orchestrator

    try:
        print("Starting test...")
        result = await orchestrator.route_and_execute(
            "test_user",
            "I need a budget for Bangalore, 15000 rupees",
        )
        print("SUCCESS!")
        print(f"Agents: {result.get('agents_activated', [])}")
        print(f"Actions: {result.get('total_actions', 0)}")
    except Exception:
        print("FAILED!")
        traceback.print_exc()
        return False
    return True


def test_orchestrator_smoke_script_is_import_safe():
    assert callable(run_orchestrator_smoke)


if __name__ == "__main__":
    raise SystemExit(0 if asyncio.run(run_orchestrator_smoke()) else 1)
