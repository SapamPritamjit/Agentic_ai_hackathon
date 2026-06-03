import asyncio
import httpx

async def test():
    # Check if server is running
    try:
        resp = httpx.get("http://localhost:8000/health", timeout=5)
        print(f"✅ Server OK: {resp.json()}")
    except:
        print("❌ Server not running. Start with: uvicorn app.main:app --reload")
        return
    
    # Test your specific request
    task = {
        "user_id": "student_6sem",
        "task": "I am a 6th semester CSE student planning to go to Bangalore for an AI/ML internship. My monthly budget is ₹15,000. I need a place to stay and internship opportunities.",
        "auto_execute": True
    }
    
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post("http://localhost:8000/task", json=task)
        result = resp.json()
        
        print(f"\n🎯 Agents activated: {result.get('agents_activated', [])}")
        print(f"📊 Total actions: {result.get('total_actions', 0)}")
        
        # Show housing results
        housing = result.get('results', {}).get('housing', {})
        if housing.get('data', {}).get('routes'):
            print(f"\n🏠 Housing: Found {len(housing['data']['routes'])} options")
        
        # Show career results
        career = result.get('results', {}).get('career', {})
        if career.get('data', {}).get('internships'):
            print(f"💼 Career: Found {len(career['data']['internships'])} internships")

if __name__ == "__main__":
    asyncio.run(test())