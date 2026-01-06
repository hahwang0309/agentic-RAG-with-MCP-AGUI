
"""
Analysis Tool
Wrapper for Query Analysis (RAG Service)
"""
from typing import Dict, Any
import httpx
from shared.config.settings import settings

class AnalysisTool:
    """Wrapper for Query Analysis (RAG Service)"""
    
    @staticmethod
    async def analyze(query: str) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                f"{settings.RAG_SERVICE_URL}/analyze",
                params={"query": query}
            )
            response.raise_for_status()
            return response.json()
