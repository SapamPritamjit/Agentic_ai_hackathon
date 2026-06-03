import asyncio
from app.agents.housing import HousingAgent

async def test():
    agent = HousingAgent()
    result = await agent.act('test', 'I need a hostel near Christ University Bangalore')
    print('Routes count:', len(result.get('routes', [])))
    print('Plan empty?:', result.get('recommendations', '') == '')
    if result.get('routes'):
        print('First route:', result['routes'][0]['walking_route'])

asyncio.run(test())