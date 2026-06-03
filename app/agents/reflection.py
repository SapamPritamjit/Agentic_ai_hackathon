from app.models.llm import LLMFactory
from app.memory.memory import memory

class ReflectionAgent:
    def __init__(self):
        self.name = "ReflectionAgent"
    
    async def reflect(self, user_id: str) -> dict:
        """Generate a daily reflection from working memory."""
        profile = memory.get_user_profile(user_id)
        interactions = memory.get_recent_interactions(user_id, limit=10)
        
        prompt = f"""Student profile: {profile}
Today's activity: {interactions[:3] if interactions else 'No activity yet'}

Write a short evening reflection (2-3 sentences) for this student.
Acknowledge what they accomplished and suggest one focus area for tomorrow.
Be encouraging, specific, and warm."""
        
        reflection = await LLMFactory.think_fast(prompt)
        
        memory.log_interaction(user_id, self.name, "daily_reflection", reflection)
        
        return {
            "agent": self.name,
            "reflection": reflection,
            "actions_taken": ["daily_reflection_generated"]
        }

reflection_agent = ReflectionAgent()