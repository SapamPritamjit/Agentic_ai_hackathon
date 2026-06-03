from datetime import datetime, timedelta

class CalendarTool:
    """
    Google Calendar integration.
    Set MOCK=True for hackathon if OAuth isn't configured.
    """
    
    MOCK = True  # Set to False when Google Calendar API is configured
    
    def __init__(self):
        self.events_created = []  # Track all events for demo display
    
    async def create_event(
        self,
        summary: str,
        start_time: str,
        end_time: str = None,
        description: str = "",
        reminders: list = None
    ) -> dict:
        """Create a calendar event. Accepts ISO format datetimes."""
        if end_time is None or end_time == start_time:
            start_dt = datetime.fromisoformat(start_time)
            end_dt = start_dt + timedelta(hours=1)
            end_time = end_dt.isoformat()
        
        event = {
            "summary": summary,
            "start": start_time,
            "end": end_time,
            "description": description,
            "reminders": reminders or [{"method": "popup", "minutes": 30}],
            "created_at": datetime.now().isoformat()
        }
        
        self.events_created.append(event)
        
        if self.MOCK:
            print(f"  [MOCK CALENDAR] Created: {summary}")
            return {"status": "created (mock)", "event": event}
        
        # Real Google Calendar API implementation would go here
        return {"status": "created", "event": event}
    
    async def create_study_sessions(
        self,
        topic: str,
        sessions: int,
        start_date: str,
        duration_minutes: int = 90
    ) -> list:
        """Create multiple study sessions for a topic."""
        created = []
        current = datetime.fromisoformat(start_date)
        
        for i in range(sessions):
            start = current.isoformat()
            end = (current + timedelta(minutes=duration_minutes)).isoformat()
            
            event = await self.create_event(
                summary=f"📚 Study: {topic} (Session {i+1}/{sessions})",
                start_time=start,
                end_time=end,
                description=f"Study session for {topic}"
            )
            created.append(event)
            current += timedelta(days=1)
        
        return created
    
    def get_all_events(self) -> list:
        """Return all events created this session."""
        return self.events_created
    
    def summary(self) -> str:
        """Text summary of all events created."""
        if not self.events_created:
            return "No events created."
        lines = [f"📅 {len(self.events_created)} events created:"]
        for e in self.events_created:
            lines.append(f"  - {e['summary']} | {e['start'][:16]}")
        return "\n".join(lines)

# Singleton
calendar_tool = CalendarTool()