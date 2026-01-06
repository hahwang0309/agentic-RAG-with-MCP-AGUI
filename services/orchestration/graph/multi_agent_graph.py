"""
Multi-Agent Graph Definition
Using LangGraph to coordinate agents (Supervisor Pattern)
Adapted for CopilotKit Integration
"""
from langgraph.graph import StateGraph, END
from typing import Annotated, List, Dict, Any, Union
import operator
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from copilotkit import CopilotKitState
from shared.models.base import ProcessRequest


from services.orchestration.agents.supervisor import MultiAgentOrchestrator
from langchain_core.runnables import RunnableConfig
import logging

logger = logging.getLogger(__name__)

class AgentState(CopilotKitState):
    proverbs: List[str]

async def orchestrator_node(state: AgentState, config: RunnableConfig):
    """
    Node that calls the MultiAgentOrchestrator
    """
    # Extract query
    logger.info(f"🔄 orchestrator_node called with state keys: {list(state.keys())}")
    
    messages = state.get("messages", [])
    if not messages:
        logger.info("⚠️ No messages found in state")
        return {"messages": []}
    
    logger.info(f"📩 Last message: {messages[-1]}")
        
    last_message = messages[-1]
    if not isinstance(last_message, (HumanMessage, BaseMessage)):
        # If it's not a user message, we might stop or ignore
        pass
        
    query = last_message.content
    
    # Initialize Orchestrator
    # In a real app, we might want dependency injection or a singleton
    orchestrator = MultiAgentOrchestrator()
    
    # Prepare request
    # Use thread_id from config as conversation_id
    thread_id = config.get("configurable", {}).get("thread_id", None)
    
    request = ProcessRequest(
        query=query,
        user_id="user", # Default user
        conversation_id=thread_id
    )
    
    try:
        response = await orchestrator.process_query(request)
        return {
            "messages": [AIMessage(content=response.answer)],
            "proverbs": state.get("proverbs", [])
        }
    except Exception as e:
        return {
            "messages": [AIMessage(content=f"Error processing request: {str(e)}")]
        }

from langgraph.checkpoint.memory import MemorySaver

def create_graph():
    """
    Create the Multi-Agent Workflow Graph compatible with CopilotKit
    """
    workflow = StateGraph(AgentState)
    
    workflow.add_node("orchestrator", orchestrator_node)
    workflow.set_entry_point("orchestrator")
    workflow.add_edge("orchestrator", END)
    
    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)

graph = create_graph()

