import asyncio


async def run_quick_api_smoke(base_url: str = "http://localhost:8000") -> bool:
    try:
        import httpx
    except ImportError:
        print("httpx is not installed. Run: pip install -r requirements.txt")
        return False

    try:
        resp = httpx.get(f"{base_url}/health", timeout=5)
        resp.raise_for_status()
        print(f"Server OK: {resp.json()}")
    except Exception:
        print("Server not running. Start with: uvicorn app.main:app --reload")
        return False

    task = {
        "user_id": "student_6sem",
        "task": (
            "I am a 6th semester CSE student planning to go to Bangalore for an AI/ML internship. "
            "My monthly budget is Rs 15,000. I need a place to stay and internship opportunities."
        ),
        "auto_execute": True,
        "demo": True,
    }

    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(f"{base_url}/task", json=task)
        resp.raise_for_status()
        result = resp.json()

    print(f"\nAgents activated: {result.get('agents_activated', [])}")
    print(f"Total actions: {result.get('total_actions', 0)}")

    housing = result.get("results", {}).get("housing", {})
    if housing.get("data", {}).get("routes"):
        print(f"\nHousing: Found {len(housing['data']['routes'])} options")

    career = result.get("results", {}).get("career", {})
    if career.get("data", {}).get("internships"):
        print(f"Career: Found {len(career['data']['internships'])} internships")

    return True


def test_quick_api_smoke_script_is_import_safe():
    assert callable(run_quick_api_smoke)


if __name__ == "__main__":
    raise SystemExit(0 if asyncio.run(run_quick_api_smoke()) else 1)
