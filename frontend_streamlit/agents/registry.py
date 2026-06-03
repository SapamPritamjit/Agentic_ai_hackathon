"""Agent registry metadata for UI pipeline (backend agents live in app/agents/)."""

from models.schemas import AgentMeta

AGENTS: list[AgentMeta] = [
    AgentMeta(
        key="finance",
        name="Finance",
        icon="💰",
        color="#10b981",
        description="Budget planning, savings, and spend health",
    ),
    AgentMeta(
        key="housing",
        name="Housing",
        icon="🏠",
        color="#3b82f6",
        description="PG/hostel discovery with commute routes",
    ),
    AgentMeta(
        key="career",
        name="Career",
        icon="💼",
        color="#a855f7",
        description="Internships, roadmaps, and applications",
    ),
    AgentMeta(
        key="academic",
        name="Academic",
        icon="📚",
        color="#f59e0b",
        description="Study plans, exams, and productivity",
    ),
    AgentMeta(
        key="government",
        name="Government",
        icon="🏛",
        color="#ec4899",
        description="Scholarships and scheme eligibility",
    ),
    AgentMeta(
        key="travel",
        name="Travel",
        icon="✈️",
        color="#06b6d4",
        description="Trips, routes, and budget travel",
    ),
]

AGENT_MAP = {a.key: a for a in AGENTS}
