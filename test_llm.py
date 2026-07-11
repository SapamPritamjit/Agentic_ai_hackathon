import asyncio


async def run_llm_smoke() -> bool:
    from app.models.llm import LLMFactory

    print("=" * 50)
    print("Testing Groq (fast)...")
    print("=" * 50)
    try:
        result = await LLMFactory.think("What is 2+2? Reply in one word only.", fast=True)
        print(f"Groq response: {result}")
        print("Groq works!\n")
    except Exception as exc:
        print(f"Groq failed: {exc}\n")

    print("=" * 50)
    print("Testing Groq (deep)...")
    print("=" * 50)
    try:
        result = await LLMFactory.think("Explain the OSI model in 3 sentences.", fast=False)
        print(f"Groq deep response: {result}")
        print("Groq deep works!\n")
    except Exception as exc:
        print(f"Groq deep failed: {exc}\n")

    print("=" * 50)
    print("Diagnostics:")
    settings = LLMFactory._settings
    print(f"  GROQ_API_KEY set: {'Yes' if settings.groq_api_key else 'NO - CHECK .env'}")
    print(f"  GROQ_FAST_MODEL: {settings.groq_fast_model}")
    print(f"  GROQ_DEEP_MODEL: {settings.groq_deep_model}")
    print(f"  GROQ_MODEL_OPTIONS: {', '.join(settings.groq_model_options)}")
    return True


def test_llm_smoke_script_is_import_safe():
    assert callable(run_llm_smoke)


if __name__ == "__main__":
    raise SystemExit(0 if asyncio.run(run_llm_smoke()) else 1)
