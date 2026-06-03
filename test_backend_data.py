# test_backend_data.py
import requests
import json
import time

print("="*60)
print("🧪 Testing CampusOS Backend Data Flow")
print("="*60)

# 1. Health check
print("\n1️⃣ Health Check:")
try:
    resp = requests.get("http://localhost:8000/health", timeout=5)
    print(f"   ✅ Backend running: {resp.json()}")
except Exception as e:
    print(f"   ❌ Backend not running: {e}")
    exit(1)

# 2. Execute a task
print("\n2️⃣ Executing Task:")
task = {
    "user_id": "rahul",
    "task": "I got admission at Christ University Bangalore. My monthly budget is ₹15,000. I need a safe hostel near campus.",
    "auto_execute": True
}

start = time.time()
resp = requests.post("http://localhost:8000/task", json=task, timeout=120)
elapsed = time.time() - start

if resp.status_code == 200:
    result = resp.json()
    print(f"   ✅ Task completed in {elapsed:.1f}s")
    print(f"   📊 Agents: {result.get('agents_activated', [])}")
    print(f"   ⚡ Actions: {result.get('total_actions', 0)}")
    print(f"   📝 Summary: {result.get('summary', '')[:150]}")
else:
    print(f"   ❌ Task failed: {resp.status_code}")
    print(f"   {resp.text}")

# 3. Get formatted results
print("\n3️⃣ Fetching Formatted Results:")
resp = requests.get("http://localhost:8000/task/rahul/formatted", timeout=30)

if resp.status_code == 200:
    data = resp.json()
    print(f"   ✅ Formatted data received")
    
    # Housing
    housing = data.get('housing', [])
    print(f"\n   🏠 Housing Options ({len(housing)} found):")
    for h in housing[:3]:
        print(f"      - {h.get('name', 'Unknown')}: ₹{h.get('price', '?')}/month, {h.get('distance', '?')}km away")
    
    # Internships
    internships = data.get('internships', [])
    print(f"\n   💼 Internships ({len(internships)} found):")
    for i in internships[:3]:
        print(f"      - {i.get('title', 'Position')} at {i.get('company', 'Company')}")
    
    # Budget
    budget = data.get('budget', {})
    print(f"\n   💰 Budget Breakdown:")
    for key, value in budget.items():
        if isinstance(value, (int, float)):
            print(f"      - {key}: ₹{value}")
    
    # Study Plan
    study_plan = data.get('study_plan', '')
    if study_plan:
        print(f"\n   📚 Study Plan: {study_plan[:100]}...")
else:
    print(f"   ❌ Failed: {resp.status_code}")
    print(f"   {resp.text}")

print("\n" + "="*60)
print("✅ Test Complete!")
print("="*60)