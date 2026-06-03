import asyncio
import traceback
from app.orchestrator import orchestrator

async def test():
    try:
        result = await orchestrator.route_and_execute(
            'ayesha',
            'I got admission in Christ University Bangalore. My monthly budget is ₹15,000. I need affordable hostel, scholarship help, internship prep for AI roles, and a study plan for my first semester.'
        )
        print('\n✅ SUCCESS!')
        print('Agents:', result['agents_activated'])
        print('Actions:', result['total_actions'])
        
        academic = result.get('results', {}).get('academic', {})
        cal = academic.get('calendar_events', [])
        print('Calendar events:', len(cal))
        
    except Exception as e:
        print('\n❌ FAILED!')
        traceback.print_exc()

asyncio.run(test())