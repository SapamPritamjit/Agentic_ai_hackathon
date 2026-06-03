import os
import httpx
from dotenv import load_dotenv

load_dotenv()

class SearchTool:
    """Tavily search via REST API."""
    
    TAVILY_URL = "https://api.tavily.com/search"
    
    def __init__(self):
        self.api_key = os.getenv("TAVILY_API_KEY")
    
    async def search(self, query: str, max_results: int = 5) -> list[dict]:
        """Search the web. Returns list of {title, url, content}."""
        if not self.api_key:
            print("[SearchTool] No Tavily key - returning mock results")
            return self._mock_search(query)
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                response = await client.post(
                    self.TAVILY_URL,
                    json={
                        "api_key": self.api_key,
                        "query": query,
                        "max_results": max_results,
                        "search_depth": "basic"
                    }
                )
                data = response.json()
                return [
                    {
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "content": r.get("content", "")[:300]
                    }
                    for r in data.get("results", [])
                ]
            except Exception as e:
                print(f"Search error: {e}")
                return self._mock_search(query)
    
    def _mock_search(self, query: str) -> list[dict]:
        """Fallback mock results for testing without Tavily."""
        return [
            {
                "title": f"Mock result for: {query[:50]}",
                "url": "https://example.com/mock",
                "content": f"This is mock search data for '{query[:100]}'. In production, this would be real search results from Tavily."
            }
        ]

# Singleton
search_tool = SearchTool()