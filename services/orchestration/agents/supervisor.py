
"""
Supervisor Agent
Part-8: Central coordinator using ReAct-like planning
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
import httpx
from fastapi import HTTPException

# LangChain imports
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from shared.config.settings import settings
from shared.models.base import ProcessRequest, ProcessResponse
from shared.utils.helpers import Timer

from services.orchestration.tools.analysis_tool import AnalysisTool
from services.orchestration.tools.rag_tool import RAGTool
from services.orchestration.tools.memory_tool import MemoryTool

logger = logging.getLogger(__name__)

class MultiAgentOrchestrator:
    """
    Supervisor Agent
    Part-8: Central coordinator using ReAct-like planning
    """
    
    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.DEFAULT_MODEL,
            temperature=settings.TEMPERATURE,
            openai_api_key=settings.OPENAI_API_KEY
        )
        self.analysis_tool = AnalysisTool()
        self.rag_tool = RAGTool()
        self.memory_tool = MemoryTool()

    async def process_query(self, request: ProcessRequest) -> ProcessResponse:
        """
        Main orchestration logic
        Part-7: Multi-agent workflow execution
        """
        query_id = f"query_{datetime.utcnow().timestamp()}"
        reasoning_steps = []
        
        with Timer() as timer:
            try:
                # Step 1: Analyze Query (Part-10)
                reasoning_steps.append(f"🔍 Supervisor → Analyzer Agent: Analyze query")
                analysis = await self.analysis_tool.analyze(request.query)
                strategy = analysis.get("strategy", "single_hop")
                complexity = analysis.get("complexity", "moderate")
                
                reasoning_steps.append(
                    f"📊 Analyzer Agent → Supervisor: Complexity={complexity}, Strategy={strategy}"
                )
                
                # Step 2: Memory Recall (Part-9)
                reasoning_steps.append(f"🧠 Supervisor → Memory Agent: Recall history")
                memories = []
                if request.conversation_id:
                    memories = await self.memory_tool.recall(
                        request.user_id, 
                        request.conversation_id
                    )
                
                # Step 3: Document Retrieval (Part-10)
                reasoning_steps.append(
                    f"📚 Supervisor → RAG Agent: Execute {strategy} retrieval"
                )
                search_result = await self.rag_tool.search(
                    request.query, 
                    strategy=strategy
                )
                documents = search_result.get("documents", [])
                
                reasoning_steps.append(
                    f"📖 RAG Agent → Supervisor: Retrieved {len(documents)} documents"
                )
                
                # Step 4: Answer Generation (Part-6)
                reasoning_steps.append(f"💡 Supervisor: Generating answer")
                answer = await self._generate_answer(
                    query=request.query,
                    documents=documents,
                    memories=memories,
                    analysis=analysis
                )
                
                # Step 5: Confidence Calculation
                confidence = self._calculate_confidence(
                    documents, 
                    analysis, 
                    bool(memories)
                )
                reasoning_steps.append(
                    f"✅ Supervisor: Answer complete (confidence: {confidence:.2f})"
                )

                # Step 6: Store Interaction (Part-9)
                if request.conversation_id:
                    await self._store_memory(
                        request.user_id,
                        request.conversation_id,
                        request.query,
                        answer
                    )

                return ProcessResponse(
                    query_id=query_id,
                    answer=answer,
                    conversation_id=request.conversation_id or "new",
                    retrieved_documents=documents,
                    reasoning_steps=reasoning_steps,
                    confidence_score=confidence,
                    processing_time=timer.elapsed
                )

            except Exception as e:
                logger.error(f"❌ Orchestration failed: {str(e)}")
                raise HTTPException(status_code=500, detail=str(e))

    async def _generate_answer(
        self,
        query: str,
        documents: List[Dict],
        memories: List[Dict],
        analysis: Dict
    ) -> str:
        """Generate final answer using context"""
        
        # Prepare context strings
        docs_context = "\n\n".join([
            f"Document {i+1}:\n{doc.get('content', '')}" 
            for i, doc in enumerate(documents)
        ])
        
        mem_context = "\n".join([
            f"History: {m.get('role', 'unknown')}: {m.get('content', '')}" 
            for m in memories
        ])
        
        # System prompt Construction (Part-2)
        system_prompt = f"""You are an advanced AI assistant powered by Agentic RAG.
        
        Context Information:
        -------------------
        {docs_context}
        -------------------
        
        Conversation History:
        -------------------
        {mem_context}
        -------------------
        
        Query Analysis:
        - Complexity: {analysis.get('complexity')}
        - Strategy Used: {analysis.get('strategy')}
        
        Instructions:
        1. Answer the user's question based strictly on the provided context.
        2. If the context doesn't contain the answer, say so.
        3. Cite the document numbers if possible.
        4. Be concise and professional.
        """
        
        user_prompt = f"Question: {query}"
        
        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            return response.content
            
        except Exception as e:
            logger.error(f"❌ Error generating answer: {str(e)}")
            return (
                f"I apologize, but I encountered an error while generating a response: {str(e)}. "
                "Please try again."
            )

    def _calculate_confidence(
        self,
        documents: List[Dict],
        analysis: Dict[str, Any],
        has_memories: bool
    ) -> float:
        """
        Calculate confidence score for the answer
        Based on:
        - Document relevance scores (Part-10)
        - Query complexity (Part-10)
        - Memory availability (Part-9)
        """
        base_confidence = 0.5
        
        # Factor 1: Document quality
        if documents:
            relevance_scores = [
                doc.get('relevance_score', 0.0) 
                for doc in documents
            ]
            avg_relevance = sum(relevance_scores) / len(relevance_scores)
            base_confidence += avg_relevance * 0.3
            
        # Factor 2: Query complexity (inverse)
        complexity = analysis.get('complexity', 'moderate')
        if complexity == 'simple':
            base_confidence += 0.15
        elif complexity == 'complex':
            base_confidence -= 0.1
            
        # Factor 3: Memory availability
        if has_memories:
            base_confidence += 0.05
            
        return min(max(base_confidence, 0.0), 1.0)

    async def _store_memory(
        self,
        user_id: str,
        conversation_id: str,
        query: str,
        answer: str
    ):
        """
        Store interaction in memory service
        Part-9: Episodic Memory - Store conversation
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(
                    f"{settings.MEMORY_SERVICE_URL}/store",
                    json={
                        "user_id": user_id,
                        "conversation_id": conversation_id,
                        "messages": [
                            {"role": "user", "content": query},
                            {"role": "assistant", "content": answer}
                        ]
                    }
                )
        except Exception as e:
            logger.error(f"⚠️ Failed to store memory: {str(e)}")
            # Non-critical error, don't fail the request
