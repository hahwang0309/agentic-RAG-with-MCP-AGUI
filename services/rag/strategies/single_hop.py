
"""
Single-Hop RAG Strategy
Part-10: Simple retrieval in one step
"""
from typing import List, Dict, Any
import logging
from services.rag.pipelines.retriever import VectorRetriever
from services.rag.pipelines.reranker import DocumentReranker
from services.rag.evaluators.relevance_evaluator import RelevanceEvaluator

logger = logging.getLogger(__name__)

class SingleHopRAG:
    """
    Single-Hop RAG Strategy
    Part-10: Simple retrieval in one step
    """

    @staticmethod
    async def execute(
        query: str,
        top_k: int = 5,
        enable_rerank: bool = True
    ) -> List[Dict[str, Any]]:
        """Execute single-hop retrieval"""
        logger.info(f"🔍 Executing Single-Hop RAG for: {query[:100]}")

        # Step 1: Retrieve
        documents = await VectorRetriever.retrieve(query, top_k=top_k * 2)

        if not documents:
            logger.warning("⚠️ No documents retrieved")
            return []

        # Step 2: Rerank (optional)
        if enable_rerank:
            documents = DocumentReranker.rerank(query, documents, top_k=top_k)
        else:
            documents = documents[:top_k]

        # Step 3: Evaluate relevance
        evaluation = RelevanceEvaluator.evaluate(query, documents)

        for doc in documents:
            doc["evaluation"] = evaluation

        return documents
