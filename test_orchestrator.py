import asyncio
import traceback
from app.orchestrator import orchestrator

async def test():
    try:
        print("Starting test...")
        result = await orchestrator.route_and_execute('test_user', 'I need a budget for Bangalore, 15000 rupees')
        print("SUCCESS!")
        print(f"Agents: {result.get('agents_activated', [])}")
        print(f"Actions: {result.get('total_actions', 0)}")
    except Exception as e:
        print("FAILED!")
        traceback.print_exc()

asyncio.run(test())