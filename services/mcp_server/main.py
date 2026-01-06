"""
MCP Server - Model Context Protocol Implementation
Part-11: Standardized tool and resource exposure

This server exposes:
- Tools: Executable functions (search, analyze, summarize)
- Resources: Read-only data access (docs, databases)
- Prompts: Template prompts for common tasks
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from contextlib import asynccontextmanager
import logging
import sys
import os
import httpx

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from shared.config.settings import settings
from shared.models.base import MCPTool, MCPResource, ToolCall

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
        logger.info("✅ MCP Server started successfully")
        logger.info(f"📋 Protocol version: {settings.MCP_PROTOCOL_VERSION}")
        logger.info(f"🔌 Transport: {settings.MCP_TRANSPORT}")
    except Exception as e:
        logger.error(f"❌ Failed to initialize MCP Server: {str(e)}")
        raise

    yield

    # Shutdown
    logger.info("MCP Server shut down")


app = FastAPI(
    title="MCP Server",
    description="Model Context Protocol Server - Part-11 Implementation",
    version="1.0.0",
    lifespan=lifespan
)


# ============================================================================
# MCP Tools (Part-11)
# ============================================================================

class SearchDocumentsTool:
    """
    MCP Tool: Search Documents
    Part-11: Standardized RAG search tool
    """
    
    @staticmethod
    def get_definition() -> MCPTool:
        """Get tool definition"""
        return MCPTool(
            name="search_documents",
            description="Search for relevant documents in the knowledge base using semantic search",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query"
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of documents to retrieve",
                        "default": 5
                    }
                },
                "required": ["query"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "documents": {
                        "type": "array",
                        "items": {"type": "object"}
                    },
                    "total": {"type": "integer"}
                }
            }
        )
    
    @staticmethod
    async def execute(query: str, top_k: int = 5) -> Dict[str, Any]:
        """Execute search"""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    f"{settings.RAG_SERVICE_URL}/search",
                    json={
                        "query": query,
                        "strategy": "single_hop",
                        "top_k": top_k
                    }
                )
                response.raise_for_status()
                result = response.json()
            
            return {
                "documents": result.get("documents", []),
                "total": result.get("total_retrieved", 0)
            }
        except Exception as e:
            logger.error(f"❌ Search tool error: {str(e)}")
            return {"documents": [], "total": 0, "error": str(e)}


class AnalyzeQueryTool:
    """
    MCP Tool: Analyze Query
    Part-11: Query analysis tool
    """
    
    @staticmethod
    def get_definition() -> MCPTool:
        """Get tool definition"""
        return MCPTool(
            name="analyze_query",
            description="Analyze query complexity and determine the best retrieval strategy",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The query to analyze"
                    }
                },
                "required": ["query"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "complexity": {"type": "string"},
                    "strategy": {"type": "string"},
                    "requires_multi_hop": {"type": "boolean"}
                }
            }
        )
    
    @staticmethod
    async def execute(query: str) -> Dict[str, Any]:
        """Execute analysis"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    f"{settings.RAG_SERVICE_URL}/analyze",
                    params={"query": query}
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"❌ Analysis tool error: {str(e)}")
            return {"error": str(e)}


class RecallMemoryTool:
    """
    MCP Tool: Recall Memory
    Part-11: Memory retrieval tool
    """
    
    @staticmethod
    def get_definition() -> MCPTool:
        """Get tool definition"""
        return MCPTool(
            name="recall_memory",
            description="Recall memories from past conversations",
            input_schema={
                "type": "object",
                "properties": {
                    "user_id": {
                        "type": "string",
                        "description": "User ID"
                    },
                    "conversation_id": {
                        "type": "string",
                        "description": "Conversation ID (optional)"
                    },
                    "memory_type": {
                        "type": "string",
                        "enum": ["episodic", "semantic", "procedural", "short_term"],
                        "default": "episodic"
                    }
                },
                "required": ["user_id"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "memories": {"type": "array"},
                    "count": {"type": "integer"}
                }
            }
        )
    
    @staticmethod
    async def execute(
        user_id: str,
        conversation_id: Optional[str] = None,
        memory_type: str = "episodic"
    ) -> Dict[str, Any]:
        """Execute memory recall"""
        try:
            params = {
                "user_id": user_id,
                "memory_type": memory_type
            }
            if conversation_id:
                params["conversation_id"] = conversation_id
            
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    f"{settings.MEMORY_SERVICE_URL}/recall",
                    params=params
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"❌ Memory tool error: {str(e)}")
            return {"memories": [], "count": 0, "error": str(e)}


# Registry of all available tools
TOOLS_REGISTRY = {
    "search_documents": SearchDocumentsTool,
    "analyze_query": AnalyzeQueryTool,
    "recall_memory": RecallMemoryTool
}


# ============================================================================
# MCP Resources (Part-11)
# ============================================================================

class DocumentResource:
    """
    MCP Resource: Documents
    Part-11: Read-only access to documents
    """
    
    @staticmethod
    def get_definition() -> MCPResource:
        """Get resource definition"""
        return MCPResource(
            uri="docs://knowledge-base",
            name="Knowledge Base Documents",
            description="Access to the knowledge base documents",
            mime_type="application/json"
        )
    
    @staticmethod
    async def read(limit: int = 10) -> Dict[str, Any]:
        """Read documents"""
        # In production, fetch from actual document store
        return {
            "resource": "docs://knowledge-base",
            "documents": [],
            "total": 0
        }


class ConfigResource:
    """
    MCP Resource: Configuration
    Part-11: System configuration access
    """
    
    @staticmethod
    def get_definition() -> MCPResource:
        """Get resource definition"""
        return MCPResource(
            uri="config://system",
            name="System Configuration",
            description="Read-only access to system configuration",
            mime_type="application/json"
        )
    
    @staticmethod
    async def read() -> Dict[str, Any]:
        """Read configuration"""
        return {
            "resource": "config://system",
            "config": {
                "model": settings.DEFAULT_MODEL,
                "temperature": settings.TEMPERATURE,
                "max_tokens": settings.MAX_TOKENS,
                "top_k_retrieval": settings.TOP_K_RETRIEVAL
            }
        }


# Registry of all available resources
RESOURCES_REGISTRY = {
    "docs://knowledge-base": DocumentResource,
    "config://system": ConfigResource
}


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "service": "MCP Server",
        "status": "healthy",
        "protocol_version": settings.MCP_PROTOCOL_VERSION,
        "transport": settings.MCP_TRANSPORT,
        "tools_count": len(TOOLS_REGISTRY),
        "resources_count": len(RESOURCES_REGISTRY),
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/tools")
async def list_tools():
    """
    List all available tools
    Part-11: MCP Tool Discovery
    """
    tools = []
    for tool_name, tool_class in TOOLS_REGISTRY.items():
        definition = tool_class.get_definition()
        tools.append(definition.dict())
    
    return {
        "tools": tools,
        "count": len(tools)
    }


@app.post("/tools/{tool_name}")
async def execute_tool(tool_name: str, parameters: Dict[str, Any]):
    """
    Execute a tool
    Part-11: MCP Tool Execution
    """
    if tool_name not in TOOLS_REGISTRY:
        raise HTTPException(
            status_code=404,
            detail=f"Tool not found: {tool_name}"
        )
    
    tool_class = TOOLS_REGISTRY[tool_name]
    
    try:
        result = await tool_class.execute(**parameters)
        
        return {
            "tool": tool_name,
            "success": "error" not in result,
            "result": result,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Error executing tool {tool_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/resources")
async def list_resources():
    """
    List all available resources
    Part-11: MCP Resource Discovery
    """
    resources = []
    for uri, resource_class in RESOURCES_REGISTRY.items():
        definition = resource_class.get_definition()
        resources.append(definition.dict())
    
    return {
        "resources": resources,
        "count": len(resources)
    }


@app.get("/resources/{resource_uri:path}")
async def read_resource(resource_uri: str):
    """
    Read a resource
    Part-11: MCP Resource Access
    """
    if resource_uri not in RESOURCES_REGISTRY:
        raise HTTPException(
            status_code=404,
            detail=f"Resource not found: {resource_uri}"
        )
    
    resource_class = RESOURCES_REGISTRY[resource_uri]
    
    try:
        result = await resource_class.read()
        return result
    except Exception as e:
        logger.error(f"❌ Error reading resource {resource_uri}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8004,
        log_level=settings.LOG_LEVEL.lower()
    )