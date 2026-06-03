# show_results.py - Run this to see actual data
import asyncio
import httpx
import json

async def show_results():
    async with httpx.AsyncClient(timeout=120) as client:
        # Get the latest task result
        task = {
            "user_id": "ayesha",
            "task": "I am a 6th semester CSE student planning to go to Bangalore for an AI/ML internship. My monthly budget is ₹15,000. I need a place to stay and internship opportunities.",
            "auto_execute": True
        }
        
        resp = await client.post("http://localhost:8000/task", json=task)
        result = resp.json()
        
        print("\n" + "="*80)
        print("  📊 CAMPUSOS - COMPLETE RESPONSE DATA")
        print("="*80 + "\n")
        
        # FINANCE RESULTS
        finance = result.get("results", {}).get("finance", {})
        if finance:
            print("💰 FINANCE AGENT RESULTS:")
            print("-" * 40)
            finance_data = finance.get("data", {})
            if finance_data:
                for key, value in finance_data.items():
                    if isinstance(value, (int, float)):
                        print(f"   • {key.replace('_', ' ').title()}: ₹{value}")
                    else:
                        print(f"   • {key}: {str(value)[:100]}")
            print()
        
        # HOUSING RESULTS
        housing = result.get("results", {}).get("housing", {})
        if housing:
            print("🏠 HOUSING AGENT RESULTS:")
            print("-" * 40)
            housing_data = housing.get("data", {})
            
            # Routes/options
            routes = housing_data.get("routes", [])
            if routes:
                print(f"   Found {len(routes)} accommodation options:")
                for i, route in enumerate(routes[:5], 1):
                    hostel = route.get('hostel', 'Unknown')[:60]
                    distance = route.get('distance_km', '?')
                    price = route.get('price', 'N/A')
                    print(f"   {i}. {hostel}")
                    print(f"      📍 {distance}km away | ₹{price}/month")
            
            # Recommendations
            recommendations = housing_data.get("recommendations", "")
            if recommendations:
                print(f"\n   💡 {recommendations[:200]}")
            print()
        
        # CAREER RESULTS
        career = result.get("results", {}).get("career", {})
        if career:
            print("💼 CAREER AGENT RESULTS:")
            print("-" * 40)
            career_data = career.get("data", {})
            
            # Internships
            internships = career_data.get("internships", [])
            if internships:
                print(f"   Found {len(internships)} internship opportunities:")
                for i, intern in enumerate(internships[:5], 1):
                    title = intern.get('title', 'Position')
                    company = intern.get('company', 'Company')
                    stipend = intern.get('stipend', 'Not specified')
                    location = intern.get('location', 'Bangalore')
                    print(f"   {i}. {title} at {company}")
                    print(f"      💰 Stipend: {stipend} | 📍 {location}")
            else:
                # Check for roadmap
                roadmap = career_data.get("roadmap", "")
                if roadmap:
                    print(f"   📚 Career Roadmap found:")
                    for line in roadmap.split('\n')[:4]:
                        if line.strip():
                            print(f"      • {line[:100]}")
            
            # Required skills
            skills = career_data.get("required_skills", [])
            if skills:
                print(f"\n   🛠️ Required Skills: {', '.join(skills[:5])}")
            print()
        
        # ACADEMIC RESULTS
        academic = result.get("results", {}).get("academic", {})
        if academic:
            print("📚 ACADEMIC AGENT RESULTS:")
            print("-" * 40)
            academic_data = academic.get("data", {})
            
            study_plan = academic_data.get("study_plan", "")
            if study_plan:
                print(f"   Study Plan created")
            
            calendar_events = academic.get("calendar_events", [])
            if calendar_events:
                print(f"   📅 {len(calendar_events)} calendar events created")
                for event in calendar_events[:3]:
                    print(f"      • {event.get('summary', 'Event')[:50]}")
            print()
        
        # SUMMARY
        print("="*80)
        print("📋 SUMMARY:")
        print(result.get("summary", "No summary available")[:300])
        print("\n" + "="*80)
        
        # WHAT'S NEXT
        suggestions = result.get("suggested_next_actions", [])
        if suggestions:
            print("\n📌 WHAT'S NEXT:")
            for s in suggestions[:5]:
                print(f"   • {s}")
        
        print(f"\n✅ Total: {result.get('total_actions', 0)} actions | {len(result.get('agents_activated', []))} agents")

asyncio.run(show_results())