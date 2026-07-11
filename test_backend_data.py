import time

import requests


def run_backend_data_smoke(base_url: str = "http://localhost:8000") -> bool:
    print("=" * 60)
    print("Testing CampusOS Backend Data Flow")
    print("=" * 60)

    print("\n1. Health Check:")
    try:
        resp = requests.get(f"{base_url}/health", timeout=5)
        resp.raise_for_status()
        print(f"   Backend running: {resp.json()}")
    except Exception as exc:
        print(f"   Backend not running: {exc}")
        return False

    print("\n2. Executing Task:")
    task = {
        "user_id": "rahul",
        "task": (
            "I got admission at Christ University Bangalore. My monthly budget is Rs 15,000. "
            "I need a safe hostel near campus."
        ),
        "auto_execute": True,
        "demo": True,
    }

    start = time.time()
    resp = requests.post(f"{base_url}/task", json=task, timeout=120)
    elapsed = time.time() - start

    if resp.status_code != 200:
        print(f"   Task failed: {resp.status_code}")
        print(f"   {resp.text}")
        return False

    result = resp.json()
    print(f"   Task completed in {elapsed:.1f}s")
    print(f"   Agents: {result.get('agents_activated', [])}")
    print(f"   Actions: {result.get('total_actions', 0)}")
    print(f"   Summary: {result.get('summary', '')[:150]}")

    print("\n3. Fetching Formatted Results:")
    resp = requests.get(f"{base_url}/task/rahul/formatted", timeout=30)
    if resp.status_code != 200:
        print(f"   Failed: {resp.status_code}")
        print(f"   {resp.text}")
        return False

    data = resp.json()
    print("   Formatted data received")
    print(f"   Housing options: {len(data.get('housing', []))}")
    print(f"   Internships: {len(data.get('internships', []))}")

    print("\n" + "=" * 60)
    print("Test complete")
    print("=" * 60)
    return True


def test_backend_data_smoke_script_is_import_safe():
    assert callable(run_backend_data_smoke)


if __name__ == "__main__":
    raise SystemExit(0 if run_backend_data_smoke() else 1)
