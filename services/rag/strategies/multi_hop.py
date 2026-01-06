
"""
Multi-Hop RAG Strategy
Part-10: Iterative retrieval with reasoning
"""
from typing import List, Dict, Any
import logging
from shared.config.settings import settings
from services.rag.pipelines.retriever import VectorRetriever
from services.rag.pipelines.reranker import DocumentReranker
from services.rag.evaluators.relevance_evaluator import RelevanceEvaluator

logger = logging.getLogger(__name__)

class MultiHopRAG:
    """
    Multi-Hop RAG Strategy
    Part-10: Iterative retrieval with reasoning
    """

    @staticmethod
    async def execute(
        query: str,
        max_hops: int = None,
        top_k_per_hop: int = 3
    ) -> List[Dict[str, Any]]:
        """Execute multi-hop retrieval"""
        max_hops = max_hops or settings.MAX_HOPS
        logger.info(f"🔄 Executing Multi-Hop RAG (max {max_hops} hops)")

        all_documents = []
        current_query = query

        for hop in range(max_hops):
            logger.info(f"📍 Hop {hop + 1}/{max_hops}: {current_query[:100]}")

            # Retrieve for current hop
            documents = await VectorRetriever.retrieve(
                current_query,
                top_k=top_k_per_hop
            )

            if not documents:
                logger.info(f"⛔ No more documents at hop {hop + 1}")
                break

            # Add hop information
            for doc in documents:
                doc["hop"] = hop + 1
                doc["hop_query"] = current_query

            all_documents.extend(documents)

            # Check if we have enough relevant documents
            evaluation = RelevanceEvaluator.evaluate(current_query, documents)
            if evaluation["is_relevant"]:
                logger.info(f"✅ Found relevant documents at hop {hop + 1}")
                break

            # Generate follow-up query (simplified)
            # In production, use LLM to generate better follow-up questions
            if hop < max_hops - 1:
                current_query = f"Related to {query}: additional information"

        # Remove duplicates and rerank all documents
        unique_docs = {doc["id"]: doc for doc in all_documents if "id" in doc}
        final_documents = list(unique_docs.values())

        # Rerank all collected documents
        final_documents = DocumentReranker.rerank(query, final_documents, top_k=5)

        logger.info(f"🎯 Multi-hop complete: {len(final_documents)} final documents")
        return final_documents
