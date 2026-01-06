
"""
RAG Generator
Generate answers using LLM
"""
import logging
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from shared.config.settings import settings

logger = logging.getLogger(__name__)

class Generator:
    """
    RAG Answer Generator
    """
    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.DEFAULT_MODEL,
            temperature=settings.TEMPERATURE,
            openai_api_key=settings.OPENAI_API_KEY
        )

    async def generate(self, context: str, query: str) -> str:
        """
        Generate answer based on context and query
        """
        try:
            system_prompt = """You are a helpful AI assistant.
            Answer the user's question using the provided context.
            If the answer is not in the context, say you don't know.
            """
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Context:\n{context}\n\nQuestion: {query}")
            ]
            
            response = await self.llm.ainvoke(messages)
            return response.content
            
        except Exception as e:
            logger.error(f"❌ Generation failed: {str(e)}")
            return "I apologize, but I encountered an error generating the response."
