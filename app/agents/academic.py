from datetime import datetime, timedelta

from app.agents.base import BaseAgent
from app.core.schemas import ACADEMIC_JSON_SCHEMA, JSON_RULES
from app.memory.memory import memory
from app.tools.calendar_tool import calendar_tool

ACADEMIC_SYSTEM = f"""You are CampusOS Academic Agent. {JSON_RULES}
Schema: {ACADEMIC_JSON_SCHEMA}
Study plan must match student's course and university from USER CONTEXT."""


class AcademicAgent(BaseAgent):
    def __init__(self):
        self.name = "AcademicAgent"
        self.agent_key = "academic"

    async def _act_with_model(self, user_id: str, user_input: str, model_config) -> dict:
        """Act method with model config for runtime routing."""
        ctx = self.get_ctx(user_id)

        context = memory.get_context_for_agent(user_id)
        today = datetime.now().strftime("%Y-%m-%d")
        default = self.contextual_default(user_id)

        prompt = (
            f"{context}\nCAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\n"
            f"Request: {user_input[:1200]}\nToday: {today}. Create study plan for {ctx.course} at {ctx.university}."
        )

        data = await self.think_json(prompt, ACADEMIC_SYSTEM, default, max_tokens=700, model_id=model_config.model_id)

        calendar_events = []
        try:
            today_dt = datetime.now()
            for i, label in enumerate(["Study block", "Weekly review"]):
                start = (today_dt + timedelta(days=i * 7)).replace(hour=9, minute=0)
                end = start + timedelta(hours=2)
                calendar_events.append(
                    await calendar_tool.create_event(
                        summary=label,
                        start_time=start.isoformat(),
                        end_time=end.isoformat(),
                        description=data.get("title", "CampusOS plan"),
                    )
                )
        except Exception:
            pass

        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])
        result = self.ok(data, ["study_plan_created", f"{len(calendar_events)}_calendar_events"])
        result["study_plan"] = data
        return result

    async def _act_default(self, user_id: str, user_input: str) -> dict:
        """Default act method for backward compatibility."""
        ctx = self.get_ctx(user_id)
        if self._is_demo():
            data = self.contextual_default(user_id)
            return self.ok(data, ["contextual_study_plan"])

        context = memory.get_context_for_agent(user_id)
        today = datetime.now().strftime("%Y-%m-%d")
        default = self.contextual_default(user_id)

        prompt = (
            f"{context}\nCAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\n"
            f"Request: {user_input[:1200]}\nToday: {today}. Create study plan for {ctx.course} at {ctx.university}."
        )

        data = await self.think_json(prompt, ACADEMIC_SYSTEM, default, max_tokens=700)

        calendar_events = []
        try:
            today_dt = datetime.now()
            for i, label in enumerate(["Study block", "Weekly review"]):
                start = (today_dt + timedelta(days=i * 7)).replace(hour=9, minute=0)
                end = start + timedelta(hours=2)
                calendar_events.append(
                    await calendar_tool.create_event(
                        summary=label,
                        start_time=start.isoformat(),
                        end_time=end.isoformat(),
                        description=data.get("title", "CampusOS plan"),
                    )
                )
        except Exception:
            pass

        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])
        result = self.ok(data, ["study_plan_created", f"{len(calendar_events)}_calendar_events"])
        result["study_plan"] = data
        return result
