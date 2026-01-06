"""
RAG Service - Agentic RAG Implementation
Part-10: Complete Adaptive Agentic RAG System

Features:
- Query complexity analysis
- Adaptive retrieval strategy (single-hop, multi-hop)
- Document reranking
- Relevance evaluation
- Self-reflection
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from contextlib import asynccontextmanager
import logging
import sys
import os
from uuid import uuid4
import httpx

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from shared.config.settings import settings
from shared.models.base import Document, QueryComplexity, RetrievalStrategy
from shared.utils.helpers import chunk_text, calculate_relevance_score, Timer

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT
)
logger = logging.getLogger(__name__)


# ============================================================================
# Application Lifecycle
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    
    # Startup
    try:
        logger.info("✅ RAG Service started successfully")
        logger.info(f"🔗 Vector Store: {settings.VECTOR_STORE_URL}")
        logger.info(f"📊 Top-K Retrieval: {settings.TOP_K_RETRIEVAL}")
        logger.info(f"🎯 Relevance Threshold: {settings.RELEVANCE_THRESHOLD}")
    except Exception as e:
        logger.error(f"❌ Failed to initialize RAG Service: {str(e)}")
        raise

    yield

    # Shutdown
    logger.info("RAG Service shut down")


app = FastAPI(
    title="Agentic RAG Service",
    description="Adaptive Retrieval-Augmented Generation - Part-10 Implementation",
    version="1.0.0",
    lifespan=lifespan
)


# ============================================================================
# Request/Response Models
# ============================================================================

class SearchRequest(BaseModel):
    """RAG 검색 요청"""
    query: str
    strategy: str = "single_hop"  # single_hop, multi_hop, adaptive
    top_k: int = Field(default=5, ge=1, le=20)
    enable_rerank: bool = True


class SearchResponse(BaseModel):
    """RAG 검색 응답"""
    query: str
    strategy: str
    documents: List[Dict[str, Any]]
    total_retrieved: int
    search_time: float


# ============================================================================
# RAG Pipeline Components (Part-10)
# ============================================================================

class QueryAnalyzer:
    """
    Query Complexity Analyzer
    Part-10: Adaptive RAG - Determines retrieval strategy
    """
    
    @staticmethod
    def analyze(query: str) -> Dict[str, Any]:
        """Analyze query and determine strategy"""
        word_count = len(query.split())
        
        # Detect comparison questions
        comparison_keywords = ['compare', 'versus', 'vs', 'difference', 'better', 'worse']
        has_comparison = any(kw in query.lower() for kw in comparison_keywords)
        
        # Detect complex reasoning
        complex_keywords = ['why', 'how', 'explain', 'analyze', 'evaluate']
        has_complex_reasoning = any(kw in query.lower() for kw in complex_keywords)
        
        # Detect multiple questions
        has_multiple_questions = query.count('?') > 1
        
        # Determine complexity and strategy
        if word_count < 10 and not has_comparison and not has_complex_reasoning:
            complexity = QueryComplexity.SIMPLE
            strategy = RetrievalStrategy.SINGLE_HOP
        elif has_multiple_questions or has_comparison:
            complexity = QueryComplexity.COMPLEX
            strategy = RetrievalStrategy.MULTI_HOP
        else:
            complexity = QueryComplexity.MODERATE
            strategy = RetrievalStrategy.SINGLE_HOP
        
        result = {
            "complexity": complexity.value,
            "strategy": strategy.value,
            "word_count": word_count,
            "has_comparison": has_comparison,
            "has_complex_reasoning": has_complex_reasoning,
            "requires_multi_hop": has_multiple_questions or has_comparison
        }
        
        logger.info(f"📊 Query Analysis: {result}")
        return result


class VectorRetriever:
    """
    Vector Store Retriever
    Part-10: Document retrieval using semantic search
    """
    
    @staticmethod
    async def retrieve(
        query: str,
        top_k: int = 5,
        filters: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve documents from vector store"""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    f"{settings.VECTOR_STORE_URL}/search",
                    json={
                        "query": query,
                        "top_k": top_k,
                        "filters": filters or {}
                    }
                )
                response.raise_for_status()
                result = response.json()
            
            documents = result.get("documents", [])
            logger.info(f"📚 Retrieved {len(documents)} documents from vector store")
            return documents
            
        except Exception as e:
            logger.error(f"❌ Error retrieving from vector store: {str(e)}")
            return []


class DocumentReranker:
    """
    Document Reranker
    Part-10: Rerank documents based on relevance
    """
    
    @staticmethod
    def rerank(
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Rerank documents using relevance scoring
        In production, use cross-encoder models
        """
        if not documents:
            return []
        
        # Calculate relevance scores
        for doc in documents:
            content = doc.get("content", "")
            relevance = calculate_relevance_score(query, content)
            doc["rerank_score"] = relevance
        
        # Sort by rerank score
        reranked = sorted(
            documents,
            key=lambda x: x.get("rerank_score", 0.0),
            reverse=True
        )
        
        # Return top-k
        result = reranked[:top_k]
        logger.info(f"🎯 Reranked to top {len(result)} documents")
        return result


class RelevanceEvaluator:
    """
    Relevance Evaluator
    Part-10: Evaluate if retrieved documents are relevant
    """
    
    @staticmethod
    def evaluate(
        query: str,
        documents: List[Dict[str, Any]],
        threshold: float = None
    ) -> Dict[str, Any]:
        """Evaluate document relevance"""
        threshold = threshold or settings.RELEVANCE_THRESHOLD
        
        if not documents:
            return {
                "is_relevant": False,
                "avg_relevance": 0.0,
                "relevant_count": 0
            }
        
        # Calculate average relevance
        relevance_scores = [
            doc.get("relevance_score", 0.0) for doc in documents
        ]
        avg_relevance = sum(relevance_scores) / len(relevance_scores)
        
        # Count relevant documents
        relevant_count = sum(1 for score in relevance_scores if score >= threshold)
        
        is_relevant = avg_relevance >= threshold and relevant_count > 0
        
        result = {
            "is_relevant": is_relevant,
            "avg_relevance": avg_relevance,
            "relevant_count": relevant_count,
            "total_count": len(documents)
        }
        
        logger.info(f"✅ Relevance evaluation: {result}")
        return result


# ============================================================================
# RAG Strategies (Part-10)
# ============================================================================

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


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    # Check vector store
    vector_store_healthy = False
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(f"{settings.VECTOR_STORE_URL}/health")
            vector_store_healthy = response.status_code == 200
    except:
        pass
    
    return {
        "service": "RAG",
        "status": "healthy" if vector_store_healthy else "degraded",
        "dependencies": {
            "vector_store": "healthy" if vector_store_healthy else "unhealthy"
        },
        "config": {
            "top_k": settings.TOP_K_RETRIEVAL,
            "rerank_top_k": settings.RERANK_TOP_K,
            "relevance_threshold": settings.RELEVANCE_THRESHOLD
        },
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/search", response_model=SearchResponse)
async def search_documents(request: SearchRequest):
    """
    Main RAG search endpoint
    Part-10: Agentic RAG with adaptive strategy
    """
    logger.info(f"📥 RAG search request: {request.query[:100]}...")
    
    with Timer() as timer:
        try:
            # Execute RAG based on strategy
            if request.strategy == "single_hop":
                documents = await SingleHopRAG.execute(
                    query=request.query,
                    top_k=request.top_k,
                    enable_rerank=request.enable_rerank
                )
            elif request.strategy == "multi_hop":
                documents = await MultiHopRAG.execute(
                    query=request.query,
                    top_k_per_hop=request.top_k // 2 or 2
                )
            elif request.strategy == "adaptive":
                documents = await AdaptiveRAG.execute(
                    query=request.query,
                    top_k=request.top_k,
                    enable_rerank=request.enable_rerank
                )
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unknown strategy: {request.strategy}"
                )
            
            search_time = timer.elapsed
            
            logger.info(
                f"✅ RAG search complete: {len(documents)} documents "
                f"in {search_time:.2f}s"
            )
            
            return SearchResponse(
                query=request.query,
                strategy=request.strategy,
                documents=documents,
                total_retrieved=len(documents),
                search_time=search_time
            )
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"❌ Error in RAG search: {str(e)}")
            raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze")
async def analyze_query(query: str):
    """
    Analyze query complexity
    Part-10: Query analysis endpoint
    """
    try:
        analysis = QueryAnalyzer.analyze(query)
        return analysis
    except Exception as e:
        logger.error(f"❌ Error analyzing query: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8003,
        log_level=settings.LOG_LEVEL.lower()
    )