"""
CampusOS Demo v2.0 — Task-Based Agentic AI
Usage: python demo.py
"""

import asyncio
import json
import time

class Colors:
    BLUE = "\033[94m"; GREEN = "\033[92m"; YELLOW = "\033[93m"
    RED = "\033[91m"; CYAN = "\033[96m"; MAGENTA = "\033[95m"
    BOLD = "\033[1m"; RESET = "\033[0m"; DIM = "\033[2m"

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}  {text}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.RESET}\n")

def print_agent_progress(agent, status, actions):
    icon = "✅" if status == "complete" else "⏳"
    print(f"  {icon} {Colors.CYAN}{agent}{Colors.RESET}: {status}")
    for a in actions:
        print(f"      {Colors.DIM}↳ {a.replace('_', ' ').title()}{Colors.RESET}")

def print_stat(label, value):
    print(f"  {Colors.YELLOW}{label}:{Colors.RESET} {Colors.BOLD}{value}{Colors.RESET}")

async def call_endpoint(url, data=None):
    import httpx
    async with httpx.AsyncClient(timeout=120.0) as client:
        if data:
            resp = await client.post(url, json=data)
        else:
            resp = await client.get(url)
        return resp.json()

async def run_demo():
    BASE = "http://localhost:8000"
    
    # ============================================================
    # INTRO
    # ============================================================
    print_header("🎓 CAMPUSOS AGENTIC AI v2.0")
    print(f"  {Colors.DIM}Task-Based Autonomous Execution Engine{Colors.RESET}")
    print(f"  {Colors.DIM}7 Agents | Tavily Search | OpenStreetMap | Google Maps Routes{Colors.RESET}")
    
    # ============================================================
    # HEALTH CHECK
    # ============================================================
    health = await call_endpoint(f"{BASE}/health")
    print_stat("System Status", health["status"])
    print_stat("Agents Ready", ", ".join(health["agents"]))
    
    # ============================================================
    # SETUP PROFILE
    # ============================================================
    print_header("👤 STUDENT: AYESHA")
    profile = {
        "user_id": "ayesha",
        "name": "Ayesha",
        "university": "Christ University Bangalore",
        "city": "Bangalore",
        "monthly_budget": 15000,
        "course": "B.Tech Computer Science",
        "career_goal": "AI Engineer"
    }
    await call_endpoint(f"{BASE}/profile", profile)
    for k, v in profile.items():
        if k != "user_id":
            print_stat(k.replace("_", " ").title(), v)
    
    # ============================================================
    # TASK 1: FIND HOUSING WITH ROUTES
    # ============================================================
    print_header("📋 TASK 1: FIND HOSTEL + ROUTES TO CAMPUS")
    
    task1 = {
        "user_id": "ayesha",
        "task": "I got selected at Christ University Bangalore. I need a hostel near campus.",
        "auto_execute": True
    }
    
    print(f"  {Colors.YELLOW}⏳ AI agents working autonomously...{Colors.RESET}\n")
    start = time.time()
    
    result = await call_endpoint(f"{BASE}/task", task1)
    elapsed = time.time() - start
    
    # Progress
    for p in result.get("progress", []):
        print_agent_progress(p["agent"], p["status"], p["actions"])
    
    # Routes
    housing = result.get("results", {}).get("housing", {})
    # Replace this entire block:
    routes = housing.get("data", {}).get("routes", [])
    maps_data = housing.get("data", {}).get("maps", {})

    if routes:
        print(f"\n  {Colors.BOLD}🗺️ HOSTELS + WALKING ROUTES TO CAMPUS:{Colors.RESET}")
        for i, r in enumerate(routes[:5], 1):
            print(f"  {i}. {Colors.CYAN}{r['hostel'][:50]}{Colors.RESET}")
            print(f"     📍 {r['distance_km']}km from campus")
            print(f"     🚶 {Colors.DIM}Walk: {r['walking_route'][:70]}...{Colors.RESET}")

    if maps_data and isinstance(maps_data, dict) and maps_data.get("overview"):
        print(f"\n  {Colors.BOLD}📍 Map Overview:{Colors.RESET}")
        print(f"  {Colors.DIM}{maps_data['overview']}{Colors.RESET}")
    
    print(f"\n  {Colors.GREEN}✅ Done: {elapsed:.1f}s | {result['total_actions']} actions | {len(routes)} routes{Colors.RESET}")
    
    # Suggested next actions
    if result.get("suggested_next_actions"):
        print(f"\n  {Colors.BOLD}📌 What's Next:{Colors.RESET}")
        for s in result["suggested_next_actions"][:3]:
            print(f"  {s}")
    
    # ============================================================
    # TASK 2: PLAN GOA TRIP WITH MAPS
    # ============================================================
    print_header("📋 TASK 2: PLAN GOA TRIP + HOTEL ROUTES")
    
    task2 = {
        "user_id": "ayesha",
        "task": "Plan a 5-day trip to Goa. Budget ₹50,000. Beachside hotels, nightlife, local food.",
        "auto_execute": True
    }
    
    print(f"  {Colors.YELLOW}⏳ AI agents working autonomously...{Colors.RESET}\n")
    start = time.time()
    
    result = await call_endpoint(f"{BASE}/task", task2)
    elapsed = time.time() - start
    
    for p in result.get("progress", []):
        print_agent_progress(p["agent"], p["status"], p["actions"])
    
    # Travel results
    travel = result.get("results", {}).get("travel", {})
    travel_maps = travel.get("data", {}).get("maps", {})
    travel_routes = travel.get("data", {}).get("trip_routes", {})
    
    if travel_maps.get("overview"):
        print(f"\n  {Colors.BOLD}🗺️ GOA MAPS:{Colors.RESET}")
        print(f"  • Overview: {Colors.DIM}{travel_maps['overview']}{Colors.RESET}")
        if travel_maps.get("places"):
            for p in travel_maps["places"][:3]:
                print(f"  • {p['name']}: {Colors.DIM}{p['google_maps'][:60]}...{Colors.RESET}")
    
    # Trip plan excerpt
    plan = travel.get("data", {}).get("recommendations", "")
    if plan:
        print(f"\n  {Colors.BOLD}📝 TRIP PLAN:{Colors.RESET}")
        for line in plan.split("\n")[:8]:
            line = line.strip()
            if line and len(line) > 10:
                print(f"  {Colors.DIM}{line[:120]}{Colors.RESET}")
    
    print(f"\n  {Colors.GREEN}✅ Done: {elapsed:.1f}s | {result['total_actions']} actions{Colors.RESET}")
    
    # ============================================================
    # MEMORY
    # ============================================================
    print_header("🧠 DUAL MEMORY SYSTEM")
    
    working = await call_endpoint(f"{BASE}/memory/working/ayesha")
    interactions = await call_endpoint(f"{BASE}/memory/interactions/ayesha")
    
    print_stat("Working Memory Items", len(working.get("working_memory", {})))
    print_stat("Agent Interactions", len(interactions.get("interactions", [])))
    
    # ============================================================
    # FINAL SCORECARD
    # ============================================================
    print_header("🏆 AGENTIC AI SCORECARD")
    
    calendar = await call_endpoint(f"{BASE}/calendar")
    
    print(f"  {Colors.BOLD}Architecture:{Colors.RESET} Task-Based Agentic AI (not chatbot)")
    print(f"  {Colors.BOLD}Agents:{Colors.RESET} 7 — Finance, Academic, Career, Housing, Government, Travel, Reflection")
    print(f"  {Colors.BOLD}Capabilities:{Colors.RESET}")
    print(f"     • Autonomous multi-agent orchestration")
    print(f"     • Real-time Tavily web search")
    print(f"     • OpenStreetMap geocoding + Google Maps routes")
    print(f"     • Dual-layer ChromaDB memory")
    print(f"     • Calendar automation")
    print(f"     • Route generation with turn-by-turn directions")
    print(f"  {Colors.BOLD}Calendar Events:{Colors.RESET} {calendar.get('total_events', 0)}")
    
    print(f"\n  {Colors.BOLD}{Colors.GREEN}✨ CampusOS: Tasks, not chats. Actions, not answers.{Colors.RESET}")
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}  DEMO COMPLETE ✅{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.RESET}\n")

if __name__ == "__main__":
    import httpx
    try:
        httpx.get("http://localhost:8000/health", timeout=5)
    except:
        print(f"\n{Colors.RED}❌ Server not running!{Colors.RESET}")
        print(f"   Start: {Colors.BOLD}uvicorn app.main:app --host 0.0.0.0 --port 8000{Colors.RESET}\n")
        exit(1)
    
    asyncio.run(run_demo())