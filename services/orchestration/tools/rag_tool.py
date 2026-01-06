
"""
RAG Tool
Wrapper for Document Search (RAG Service)
"""
from typing import Dict, Any
import httpx
from shared.config.settings import settings

class RAGTool:
    """Wrapper for Document Search (RAG Service)"""
    
    @staticmethod
    async def search(query: str, strategy: str = "adaptive") -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.RAG_SERVICE_URL}/search",
                json={
                    "query": query,
                    "strategy": strategy,
                    "top_k": 5
                }
            )
            response.raise_for_status()
            return response.json()
