import asyncio
import traceback


async def run_chat_smoke() -> bool:
    from app.orchestrator import orchestrator

    try:
        result = await orchestrator.route_and_execute(
            "ayesha",
            (
                "I got admission in Christ University Bangalore. My monthly budget is Rs 15,000. "
                "I need affordable hostel, scholarship help, internship prep for AI roles, "
                "and a study plan for my first semester."
            ),
        )
        print("\nSUCCESS!")
        print("Agents:", result["agents_activated"])
        print("Actions:", result["total_actions"])

        academic = result.get("results", {}).get("academic", {})
        cal = academic.get("calendar_events", [])
        print("Calendar events:", len(cal))
    except Exception:
        print("\nFAILED!")
        traceback.print_exc()
        return False
    return True


def test_chat_smoke_script_is_import_safe():
    assert callable(run_chat_smoke)


if __name__ == "__main__":
    raise SystemExit(0 if asyncio.run(run_chat_smoke()) else 1)
