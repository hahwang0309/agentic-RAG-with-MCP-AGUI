
"""
Adaptive RAG Strategy
Part-10: Dynamically choose strategy based on query
"""
from typing import List, Dict, Any
import logging
from services.rag.pipelines.query_analyzer import QueryAnalyzer
from services.rag.strategies.single_hop import SingleHopRAG
from services.rag.strategies.multi_hop import MultiHopRAG

logger = logging.getLogger(__name__)

class AdaptiveRAG:
    """
    Adaptive RAG Strategy
    Part-10: Dynamically choose strategy based on query
    """

    @staticmethod
    async def execute(
        query: str,
        top_k: int = 5,
        enable_rerank: bool = True
    ) -> List[Dict[str, Any]]:
        """Execute adaptive RAG"""
        logger.info("🤖 Executing Adaptive RAG")

        # Analyze query
        analysis = QueryAnalyzer.analyze(query)

        # Choose strategy based on analysis
        if analysis["requires_multi_hop"]:
            logger.info("➡️ Using Multi-Hop strategy")
            documents = await MultiHopRAG.execute(query, top_k_per_hop=3)
        else:
            logger.info("➡️ Using Single-Hop strategy")
            documents = await SingleHopRAG.execute(
                query,
                top_k=top_k,
                enable_rerank=enable_rerank
            )

        return documents
