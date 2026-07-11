# 🎓 CampusOS — Autonomous Agentic AI for Student Life

> **One prompt. Six specialized AI agents. Zero student effort.**

CampusOS is an **Agentic AI operating system** that autonomously manages the entire student lifecycle through collaborating AI agents. Built for Hackathon 2026.

---

## 🤖 What Makes It "Agentic AI"?

Traditional chatbots **wait for prompts**. CampusOS agents **take initiative**:

| Traditional AI | CampusOS (Agentic AI) |
|---------------|----------------------|
| "Your exam is on Friday" | Creates calendar events, sets reminders, schedules study blocks |
| "Here are some hotels" | Finds hotels on maps, checks prices, builds day-by-day itinerary |
| "You should budget" | Analyzes expenses, allocates ₹ to categories, warns if overspending |
| One model, one response | **6 specialized agents** collaborate autonomously |

**Agents don't just answer — they act.**

---

## 🧠 The Agent Ecosystem

### 🎯 Orchestrator (The Brain)
- Classifies user intent using LLM
- Decides which agents to activate
- Resolves conflicts between agents
- Manages dependencies (Housing needs Finance first)
- Enforces hard rules (₹ always triggers Finance)

### 🏦 Finance Agent
- **Action:** Breaks down budgets into rent, food, transport, study, emergency, leisure
- **Autonomy:** Detects tight budgets, suggests savings, flags risks
- **Output:** Structured JSON budget + savings analysis

### 📚 Academic Agent
- **Action:** Creates study plans, tracks deadlines, schedules calendar events
- **Autonomy:** Generates weekly schedules, ranks tasks by priority, builds buffer time
- **Output:** Full study plan + 3-5 Google Calendar events (auto-created)

### 💼 Career Agent
- **Action:** Searches real internships (Tavily), builds skill roadmaps, preps interviews
- **Autonomy:** Finds matching jobs, identifies skill gaps, suggests portfolio projects
- **Output:** 12-month career roadmap + live job listings (Tesla, Google, Microsoft)

### 🏠 Housing Agent
- **Action:** Finds hostels/PGs near campus using OpenStreetMap + web search
- **Autonomy:** Geocodes college location, searches nearby amenities, estimates commute
- **Output:** Top 3 areas with real PG names, rent ranges, and safety tips

### 🏛️ Government Agent
- **Action:** Searches scholarships, checks eligibility, lists required documents
- **Autonomy:** Matches schemes to student profile, provides application steps
- **Output:** Scholarship list with deadlines, documents needed, and tips

### ✈️ Travel Agent (NEW)
- **Action:** Builds complete multi-day trip plans with hotels, attractions, food
- **Autonomy:** Extracts destination/budget/interests, researches across 6 sources simultaneously
- **Output:** Day-by-day itinerary + hotel options + budget allocation + food guide

### 🧠 Reflection Agent
- **Action:** Generates daily evening reflection from working memory
- **Autonomy:** Reviews all agent interactions, suggests next-day focus
- **Output:** Personalized encouragement + productivity tip

---

## 🔧 Technical Architecture
