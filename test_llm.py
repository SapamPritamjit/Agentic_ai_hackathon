import asyncio
import sys
sys.path.insert(0, '.')
from app.models.llm import LLMFactory

async def test():
    print("=" * 50)
    print("Testing Groq (fast)...")
    print("=" * 50)
    try:
        result = await LLMFactory.think("What is 2+2? Reply in one word only.", fast=True)
        print(f"Groq response: {result}")
        print("✅ Groq works!\n")
    except Exception as e:
        print(f"❌ Groq failed: {e}\n")
    
    print("=" * 50)
    print("Testing OpenRouter (deep)...")
    print("=" * 50)
    try:
        result = await LLMFactory.think("Explain the OSI model in 3 sentences.", fast=False)
        print(f"OpenRouter response: {result}")
        print("✅ OpenRouter works!\n")
    except Exception as e:
        print(f"❌ OpenRouter failed: {e}\n")
    
    print("=" * 50)
    print("Diagnostics:")
    print(f"  GROQ_KEY set: {'Yes' if LLMFactory.GROQ_KEY else 'NO - CHECK .env'}")
    print(f"  OPENROUTER_KEY set: {'Yes' if LLMFactory.OPENROUTER_KEY else 'NO - CHECK .env'}")
    print(f"  OPENROUTER_MODEL: {LLMFactory.OPENROUTER_MODEL}")

if __name__ == "__main__":
    asyncio.run(test())