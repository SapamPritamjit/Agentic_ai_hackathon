import asyncio
import traceback


async def run_travel_smoke() -> bool:
    from app.agents.travel import TravelAgent

    try:
        agent = TravelAgent()
        result = await agent.act("test", "Plan a 3-day trip to Goa. Budget 20000.")
        print("Plan length:", len(result.get("full_plan", "")))
        print("Hotels:", result.get("hotels_found"))
        print("Maps:", "yes" if result.get("maps") else "no")
    except Exception:
        print("CRASHED:")
        traceback.print_exc()
        return False
    return True


def test_travel_smoke_script_is_import_safe():
    assert callable(run_travel_smoke)


if __name__ == "__main__":
    raise SystemExit(0 if asyncio.run(run_travel_smoke()) else 1)
