"""
Orchestration Service - Multi-Agent Coordination
Part-7: Multi-Agent Architectures
Part-8: Supervisor Pattern Implementation

이 서비스는 여러 전문 에이전트들을 조정하는 Supervisor Agent를 구현합니다.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime
from uuid import UUID, uuid4
import httpx
import logging
import sys
import os
import json
from contextlib import asynccontextmanager

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

# ... standard imports ...

# Middleware to force SSE headers for CopilotKit agent execution
# This fixes the "Fetch Call Failed" error by preventing browser buffering of "application/json" streams.
async def force_sse_headers(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.endswith("/copilotkit/agents/execute"):
        response.headers["Content-Type"] = "text/event-stream"
        response.headers["Cache-Control"] = "no-cache"
        response.headers["Connection"] = "keep-alive"
        response.headers["X-Accel-Buffering"] = "no" # For Nginx proxies if any
    return response

# ... context manager ...
# OpenAI & LangChain imports
from langchain_openai import ChatOpenAI
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
from langchain_core.runnables import RunnableConfig, ensure_config
from langchain_core.load import dumps as langchain_dumps

import uuid
from typing import TypedDict, Literal, Callable, Union, cast
from langgraph.types import Command
from partialjson.json_parser import JSONParser
from copilotkit.types import Message, MetaEvent
import json
from copilotkit.action import ActionDict
from copilotkit.langgraph import copilotkit_messages_to_langchain
from ag_ui.core.types import RunAgentInput
from ag_ui_langgraph import LangGraphAgent, LangGraphEventTypes
from ag_ui_langgraph.utils import agui_messages_to_langchain, get_stream_payload_input, json_safe_stringify
from ag_ui.core import (
    EventType, RunStartedEvent, CustomEvent, RunFinishedEvent
)


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from shared.config.settings import settings
from shared.models.base import (
    Message, AgentState, Query, ProcessRequest, ProcessResponse,
    QueryComplexity, RetrievalStrategy
)
from shared.utils.helpers import retry_on_failure, format_elapsed_time, Timer

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT
)
logger = logging.getLogger(__name__)

# Initialize LLM
llm: Optional[ChatOpenAI] = None


# ============================================================================
# Application Lifecycle
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    global llm, orchestrator

    # Startup
    try:
        llm = ChatOpenAI(
            model=settings.DEFAULT_MODEL,
            temperature=settings.TEMPERATURE,
            max_tokens=settings.MAX_TOKENS,
            api_key=settings.OPENAI_API_KEY
        )
        orchestrator = MultiAgentOrchestrator()

        logger.info("✅ Orchestration Service started successfully")
        logger.info(f"🤖 Using model: {settings.DEFAULT_MODEL}")
        
        logger.info("============== COPILOTKIT DEBUG INFO ==============")
        logger.info(f"SDK Agents Count: {len(sdk.agents)}")
        for i, agent in enumerate(sdk.agents):
            logger.info(f"Agent {i}: {agent.name}")
        logger.info("==================================================")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize LLM: {str(e)}")
        raise

    yield

    # Shutdown
    logger.info("Orchestration Service shut down")


app = FastAPI(title="Orchestration Service", version="1.0.0", lifespan=lifespan)

# Add Middleware to force SSE headers
app.middleware("http")(force_sse_headers)

# ============================================================================
# Agent Tools (Part-8: Tools for Specialized Agents)
# ============================================================================

class AnalysisTool:
    """
    Query Analysis Tool
    Part-10: Adaptive RAG - Query Complexity Analysis
    """
    def __init__(self):
        self.name = "analyze_query"
        self.description = (
            "Analyze query complexity and determine the best retrieval strategy. "
            "Returns complexity level (simple/moderate/complex) and recommended strategy."
        )

    async def __call__(self, query: str) -> Dict[str, Any]:
        """Analyze query complexity"""
        try:
            word_count = len(query.split())
            has_comparison = any(
                word in query.lower()
                for word in ['compare', 'versus', 'vs', 'difference', 'better']
            )
            has_multiple_questions = query.count('?') > 1
            has_complex_terms = any(
                word in query.lower()
                for word in ['explain', 'analyze', 'evaluate', 'why', 'how']
            )

            # Determine complexity
            if word_count < 10 and not has_comparison and not has_complex_terms:
                complexity = QueryComplexity.SIMPLE
                strategy = RetrievalStrategy.SINGLE_HOP
                requires_retrieval = word_count > 3
            elif has_multiple_questions or has_comparison:
                complexity = QueryComplexity.COMPLEX
                strategy = RetrievalStrategy.MULTI_HOP
                requires_retrieval = True
            else:
                complexity = QueryComplexity.MODERATE
                strategy = RetrievalStrategy.SINGLE_HOP
                requires_retrieval = True

            result = {
                "complexity": complexity.value,
                "strategy": strategy.value,
                "requires_retrieval": requires_retrieval,
                "word_count": word_count,
                "has_comparison": has_comparison,
                "has_multiple_questions": has_multiple_questions
            }

            logger.info(f"📊 Query analysis: {result}")
            return result

        except Exception as e:
            logger.error(f"❌ Analysis tool error: {str(e)}")
            return {
                "complexity": "moderate",
                "strategy": "single_hop",
                "requires_retrieval": True,
                "error": str(e)
            }


class RAGTool:
    """
    RAG Tool for document retrieval
    Part-10: Agentic RAG Implementation
    """
    def __init__(self):
        self.name = "rag_search"
        self.description = (
            "Search and retrieve relevant documents from the knowledge base. "
            "Use this when you need information from documents."
        )

    @retry_on_failure(max_retries=3, delay=1.0)
    async def __call__(
        self,
        query: str,
        strategy: str = "single_hop",
        top_k: int = None
    ) -> Dict[str, Any]:
        """Execute RAG search"""
        try:
            top_k = top_k or settings.TOP_K_RETRIEVAL

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{settings.RAG_SERVICE_URL}/search",
                    json={
                        "query": query,
                        "strategy": strategy,
                        "top_k": top_k
                    }
                )
                response.raise_for_status()
                result = response.json()

            logger.info(
                f"📚 RAG search returned {len(result.get('documents', []))} documents"
            )
            return result

        except httpx.HTTPError as e:
            logger.error(f"❌ RAG tool HTTP error: {str(e)}")
            return {"error": str(e), "documents": []}
        except Exception as e:
            logger.error(f"❌ RAG tool error: {str(e)}")
            return {"error": str(e), "documents": []}


class MemoryTool:
    """
    Memory Tool for recalling past interactions
    Part-9: Agentic Memory Implementation
    """
    def __init__(self):
        self.name = "memory_recall"
        self.description = (
            "Recall past conversations and user preferences from memory. "
            "Use this to personalize responses based on history."
        )

    @retry_on_failure(max_retries=2, delay=0.5)
    async def __call__(
        self,
        user_id: str,
        conversation_id: Optional[str] = None,
        memory_type: str = "episodic"
    ) -> Dict[str, Any]:
        """Recall memories"""
        try:
            params = {
                "user_id": user_id,
                "memory_type": memory_type
            }
            if conversation_id:
                params["conversation_id"] = conversation_id

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{settings.MEMORY_SERVICE_URL}/recall",
                    params=params
                )
                response.raise_for_status()
                result = response.json()

            logger.info(
                f"🧠 Memory recall returned {len(result.get('memories', []))} memories"
            )
            return result

        except httpx.HTTPError as e:
            logger.error(f"❌ Memory tool HTTP error: {str(e)}")
            return {"error": str(e), "memories": []}
        except Exception as e:
            logger.error(f"❌ Memory tool error: {str(e)}")
            return {"error": str(e), "memories": []}


# ============================================================================
# Multi-Agent Orchestrator (Part-8: Supervisor Pattern)
# ============================================================================


from services.orchestration.agents.supervisor import MultiAgentOrchestrator
from services.orchestration.graph.multi_agent_graph import graph

from copilotkit.integrations.fastapi import add_fastapi_endpoint
from copilotkit import CopilotKitSDK
from copilotkit.langgraph import langchain_messages_to_copilotkit

# ...

# Helper function
def filter_by_schema_keys(obj, schema):
    try:
        return {
            k: v for k, v in obj.items()
            if k in schema or k == "messages"
        }
    except Exception:
        return obj

def langgraph_default_merge_state( # pylint: disable=unused-argument
        *,
        state: dict,
        messages: List[BaseMessage],
        actions: List[Any],
        agent_name: str
    ):
    """Default merge state for LangGraph"""
    if len(messages) > 0 and isinstance(messages[0], SystemMessage):
        # remove system message
        messages = messages[1:]

    existing_messages = state.get("messages", [])
    existing_message_ids = {message.id for message in existing_messages}

    new_messages = [message for message in messages if message.id not in existing_message_ids]

    return {
        **state,
        "messages": new_messages,
        "copilotkit": {
            "actions": actions
        }
    }

class _StreamingStateExtractor:
    def __init__(self, emit_intermediate_state: List[dict]):
        self.emit_intermediate_state = emit_intermediate_state
        self.tool_call_buffer = {}
        self.current_tool_call = None
        self.previously_parsable_state = {}

    def buffer_tool_calls(self, event: Any):
        if len(event["data"]["chunk"].tool_call_chunks) > 0:
            chunk = event["data"]["chunk"].tool_call_chunks[0]
            if chunk["name"] is not None:
                self.current_tool_call = chunk["name"]
                self.tool_call_buffer[self.current_tool_call] = chunk["args"]
            elif self.current_tool_call is not None:
                self.tool_call_buffer[self.current_tool_call] = (
                    self.tool_call_buffer[self.current_tool_call] + chunk["args"]
                )

    def get_emit_state_config(self, current_tool_name):
        for config in self.emit_intermediate_state:
            state_key = config.get("state_key")
            tool = config.get("tool")
            tool_argument = config.get("tool_argument")
            if current_tool_name == tool:
                return (tool_argument, state_key)
        return (None, None)

    def extract_state(self):
        parser = JSONParser()
        state = {}
        for key, value in self.tool_call_buffer.items():
            argument_name, state_key = self.get_emit_state_config(key)
            if state_key is None:
                continue
            try:
                parsed_value = parser.parse(value)
            except Exception:
                if key in self.previously_parsable_state:
                    parsed_value = self.previously_parsable_state[key]
                else:
                    continue
            self.previously_parsable_state[key] = parsed_value
            if argument_name is None:
                state[state_key] = parsed_value
            else:
                state[state_key] = parsed_value.get(argument_name)
        return state

def dump_json_safe(value):
    return json.dumps(value, default=json_safe_stringify) if not isinstance(value, str) else value

class AgenticRAGAgent(LangGraphAgent):
    """
    상태 동기화(Shared State)를 위해 proverbs 필드를 명시하는 에이전트
    """
    
    def convert_messages_robust(self, messages: List[Message]):
        """
        Robustly convert CopilotKit messages to LangChain messages,
        ensuring all messages have an ID to prevent SDK crashes.
        """
        import uuid
        from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, FunctionMessage, ToolMessage
        
        result = []
        for message in messages:
            # Polyfill missing ID
            if "id" not in message or not message["id"]:
                message["id"] = str(uuid.uuid4())
                
            # Manual conversion to avoid SDK strictness if needed, 
            # or just sanitize and pass to SDK logic if possible.
            # Here we implement a safe direct conversion:
            role = message.get("role")
            content = message.get("content", "")
            msg_id = message.get("id")
            
            if role == "user":
                result.append(HumanMessage(content=content, id=msg_id))
            elif role == "system":
                result.append(SystemMessage(content=content, id=msg_id))
            elif role == "assistant":
                # Handle tool calls if present (simplified)
                result.append(AIMessage(content=content, id=msg_id))
            elif role == "function":
                result.append(FunctionMessage(content=content, name=message.get("name", "function"), id=msg_id))
            elif role == "tool":
                result.append(ToolMessage(content=content, tool_call_id=message.get("tool_call_id", "unknown"), id=msg_id))
                
        return result

    def __init__(self, name: str, graph, description: str):
        super().__init__(name=name, graph=graph, description=description)
        if "proverbs" not in self.constant_schema_keys:
            self.constant_schema_keys.append("proverbs")
        
        self.merge_state = langgraph_default_merge_state
        self.thread_state = {}
        # Use our robust converter instead of the SDK's strict one
        self.convert_messages = self.convert_messages_robust
        # self.langgraph_config = None # Assuming inherited or handled

    def dict_repr(self):
        try:
            return super().dict_repr()
        except AttributeError:
            return {
                "name": self.name,
                "description": self.description,
                "agent_type": "langgraph",
            }
            
    async def get_state(self, thread_id: str):
        """Get the current state of the agent"""
        config = {"configurable": {"thread_id": thread_id}}
        state_snapshot = await self.graph.aget_state(config)
        messages = langchain_messages_to_copilotkit(state_snapshot.values.get("messages", []))
        return {
            "threadId": thread_id,
            "threadExists": True,
            "state": json.dumps(state_snapshot.values, default=str),
            "runId": thread_id,
            "messages": messages
        }
        
    async def update_state(self, config: dict, values: dict, as_node: str = None):
        return await self.graph.update_state(config, values, as_node=as_node)


    async def execute(self, *, state: dict, config: Optional[dict] = None, messages: List[Message], thread_id: str, actions: Optional[List[ActionDict]] = None, meta_events: Optional[List[MetaEvent]] = None, node_name: Optional[str] = None, **kwargs):
        """
        Execute the agent using the CopilotKit AG-UI protocol.
        Delegates to _handle_stream_events and serializes the output for the Runtime.
        """
        # Polyfill IDs for messages to prevent Pydantic validation error
        # The RunAgentInput model is strict about IDs, but Frontend/SDK might not send them.
        import uuid
        validated_messages = []
        for msg in messages:
            if isinstance(msg, dict):
                if "id" not in msg or not msg["id"]:
                    msg["id"] = str(uuid.uuid4())
                validated_messages.append(msg)
            elif hasattr(msg, "id"):
                 if not msg.id:
                     msg.id = str(uuid.uuid4())
                 validated_messages.append(msg)
            else:
                 validated_messages.append(msg)

        input = RunAgentInput(
            thread_id=thread_id,
            run_id=str(uuid.uuid4()),
            state=state,
            messages=validated_messages,
            tools=actions or [],
            context=[],
            forwarded_props={
                "node_name": node_name,
                "meta_events": meta_events,
                **kwargs
            }
        )
        
        async for event in self._handle_stream_events(input):
            yield event.model_dump_json() + "\n"

    async def prepare_stream(self, input: RunAgentInput, agent_state: Any, config: RunnableConfig):
        """
        Prepare the stream for execution.
        Includes robust handling for state input and explicitly defines schema keys.
        """
        # Handle state input (Robust parsing for stringified state)
        state_input = input.state or {}
        if isinstance(state_input, str):
            try:
                state_input = json.loads(state_input)
            except json.JSONDecodeError:
                state_input = {}
        messages = input.messages or []
        forwarded_props = input.forwarded_props or {}
        thread_id = input.thread_id

        # Merge state logic
        state_input["messages"] = agent_state.values.get("messages", [])
        self.active_run["current_graph_state"] = agent_state.values.copy()
        langchain_messages = agui_messages_to_langchain(messages)
        state = self.langgraph_default_merge_state(state=state_input, messages=langchain_messages, input=input)
        self.active_run["current_graph_state"].update(state)
        config["configurable"]["thread_id"] = thread_id
        
        interrupts = agent_state.tasks[0].interrupts if agent_state.tasks and len(agent_state.tasks) > 0 else []
        has_active_interrupts = len(interrupts) > 0
        resume_input = forwarded_props.get('command', {}).get('resume', None)

        # Define schema keys
        self.active_run["schema_keys"] = {
            "input": self.constant_schema_keys,
            "output": self.constant_schema_keys
        }

        non_system_messages = [msg for msg in langchain_messages if not isinstance(msg, SystemMessage)]
        if len(agent_state.values.get("messages", [])) > len(non_system_messages):
            last_user_message = None
            for i in range(len(langchain_messages) - 1, -1, -1):
                if isinstance(langchain_messages[i], HumanMessage):
                    last_user_message = langchain_messages[i]
                    break

            if last_user_message:
                return await self.prepare_regenerate_stream(
                    input=input,
                    message_checkpoint=last_user_message,
                    config=config
                )

        events_to_dispatch = []
        if has_active_interrupts and not resume_input:
            events_to_dispatch.append(
                RunStartedEvent(type=EventType.RUN_STARTED, thread_id=thread_id, run_id=self.active_run["id"])
            )
            for interrupt in interrupts:
                events_to_dispatch.append(
                    CustomEvent(
                        type=EventType.CUSTOM,
                        name=LangGraphEventTypes.OnInterrupt.value,
                        value=dump_json_safe(interrupt.value),
                        raw_event=interrupt,
                    )
                )
            events_to_dispatch.append(
                RunFinishedEvent(type=EventType.RUN_FINISHED, thread_id=thread_id, run_id=self.active_run["id"])
            )
            return {
                "stream": None,
                "state": None,
                "config": None,
                "events_to_dispatch": events_to_dispatch,
            }

        if self.active_run["mode"] == "continue":
            await self.graph.aupdate_state(config, state, as_node=self.active_run.get("node_name"))

        if resume_input:
            stream_input = Command(resume=resume_input)
        else:
            payload_input = get_stream_payload_input(
                mode=self.active_run["mode"],
                state=state,
                schema_keys=self.active_run["schema_keys"],
            )
            stream_input = {**forwarded_props, **payload_input} if payload_input else None

        subgraphs_stream_enabled = input.forwarded_props.get('stream_subgraphs') if input.forwarded_props else False

        kwargs = self.get_stream_kwargs(
            input=stream_input,
            config=config,
            subgraphs=bool(subgraphs_stream_enabled),
            version="v2",
        )
        stream = self.graph.astream_events(**kwargs)

        return {
            "stream": stream,
            "state": state,
            "config": config
        }

 

    # We DO NOT restore _stream_events as it was part of the crashy logic and we use simplified execute.


    def _emit_state_sync_event(self, *, thread_id: str, run_id: str, node_name: str, state: dict, running: bool, active: bool, include_messages: bool = False):
        if not include_messages:
            state = {k: v for k, v in state.items() if k != "messages"}
        else:
            state = {**state, "messages": langchain_messages_to_copilotkit(state.get("messages", []))}
        state = self.filter_state_on_schema_keys(state, 'output')
        return langchain_dumps({
            "event": "on_copilotkit_state_sync",
            "thread_id": thread_id,
            "run_id": run_id,
            "agent_name": self.name,
            "node_name": node_name,
            "active": active,
            "state": state,
            "running": running,
            "role": "assistant"
        })

    def get_schema_keys(self, config):
        CONSTANT_KEYS = ['copilotkit', 'messages']
        CONSTANT_CONFIG_KEYS = ['checkpoint_id', 'checkpoint_ns', 'thread_id']
        try:
            input_schema = self.graph.get_input_jsonschema(config)
            output_schema = self.graph.get_output_jsonschema(config)
            input_schema_keys = list(input_schema["properties"].keys())
            output_schema_keys = list(output_schema["properties"].keys())
            try:
                schema_dict = self.graph.config_schema().schema()
                configurable_schema = schema_dict["$defs"]["Configurable"]
                config_schema_keys = list(configurable_schema["properties"].keys())
                if set(config_schema_keys) == set(CONSTANT_CONFIG_KEYS):
                    config_schema_keys = None
            except:
                config_schema_keys = None
            for key in CONSTANT_KEYS:
                if key not in input_schema_keys:
                    input_schema_keys.append(key)
                if key not in output_schema_keys:
                    output_schema_keys.append(key)
            return input_schema_keys, output_schema_keys, config_schema_keys
        except Exception:
            return None, None, None

    def filter_state_on_schema_keys(self, state, schema_type: Literal["input", "output"]):
        try:
             schema_keys_name = f"{schema_type}_schema_keys"
             if hasattr(self, schema_keys_name) and getattr(self, schema_keys_name):
                 return filter_by_schema_keys(state, getattr(self, schema_keys_name))
        except Exception:
             return state

    def get_interrupt_event(self, value):
        if not isinstance(value, str) and "__copilotkit_interrupt_value__" in value:
            ev_value = value["__copilotkit_interrupt_value__"]
            return langchain_dumps({
                "event": "on_copilotkit_interrupt",
                "data": { "value": ev_value if isinstance(ev_value, str) else json.dumps(ev_value), "messages": langchain_messages_to_copilotkit(value["__copilotkit_messages__"]) }
            }) + "\n"
        else:
            return langchain_dumps({
                "event": "on_interrupt",
                "value": value if isinstance(value, str) else json.dumps(value)
            }) + "\n"

    async def get_checkpoint_before_message(self, message_id: str, thread_id: str):
         # Skipping implementation for now if not used in prepare_stream standard flow
         return None 


sdk = CopilotKitSDK(
    agents=[
        AgenticRAGAgent(
            name="agentic_rag",
            description="Agentic RAG Assistant with Memory and Source Retrieval",
            graph=graph
        )
    ],
)

@app.get("/copilotkit/debug")
async def debug_agents():
    """Debug endpoint to check registered agents"""
    return {
        "registered_agents": [agent.name for agent in sdk.agents],
        "sdk_agents_count": len(sdk.agents)
    }

add_fastapi_endpoint(app, sdk, "/copilotkit")


if __name__ == "__main__":

    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level=settings.LOG_LEVEL.lower()
    )