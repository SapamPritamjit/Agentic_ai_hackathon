import asyncio
import traceback
from app.agents.travel import TravelAgent

async def test():
    try:
        agent = TravelAgent()
        result = await agent.act('test', 'Plan a 3-day trip to Goa. Budget 20000.')
        print('Plan length:', len(result.get('full_plan', '')))
        print('Hotels:', result.get('hotels_found'))
        print('Maps:', 'yes' if result.get('maps') else 'no')
    except Exception as e:
        print('CRASHED:')
        traceback.print_exc()

asyncio.run(test())