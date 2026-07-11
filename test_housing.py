import asyncio


async def run_housing_smoke() -> dict:
    from app.agents.housing import HousingAgent

    agent = HousingAgent()
    result = await agent.act("test", "I need a hostel near Christ University Bangalore")
    print("Routes count:", len(result.get("routes", [])))
    print("Plan empty?:", result.get("recommendations", "") == "")
    if result.get("routes"):
        print("First route:", result["routes"][0]["walking_route"])
    return result


def test_housing_smoke_script_is_import_safe():
    assert callable(run_housing_smoke)


if __name__ == "__main__":
    asyncio.run(run_housing_smoke())
