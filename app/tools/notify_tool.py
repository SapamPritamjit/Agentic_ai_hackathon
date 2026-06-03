class NotificationTool:
    """Stub for WhatsApp/Email notifications. Replace with real API."""
    
    def __init__(self):
        self.sent = []
    
    async def send(self, user_id: str, message: str, channel: str = "whatsapp") -> dict:
        """Send a notification to the student."""
        notification = {
            "user_id": user_id,
            "channel": channel,
            "message": message,
            "status": "sent (mock)"
        }
        self.sent.append(notification)
        print(f"  [MOCK NOTIFY] {channel}: {message[:80]}")
        return notification
    
    def get_all(self) -> list:
        return self.sent

notify_tool = NotificationTool()