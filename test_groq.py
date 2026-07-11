import requests
from app.core.config import get_settings


def run_groq_health_check() -> bool:
    key = get_settings().groq_api_key
    if not key:
        print("GROQ_API_KEY is not configured")
        return False

    response = requests.get(
        "https://api.groq.com/openai/v1/models",
        headers={"Authorization": f"Bearer {key}"},
        timeout=20,
    )

    print("Status:", response.status_code)
    print(response.text)
    return response.ok


def test_groq_script_is_import_safe():
    assert callable(run_groq_health_check)


if __name__ == "__main__":
    raise SystemExit(0 if run_groq_health_check() else 1)
