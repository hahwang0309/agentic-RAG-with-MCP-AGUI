# Agentic RAG with MCP

> **A production-ready Multi-Agentic RAG system integrating 11 core AI Agent concepts, built with Microservices Architecture and Model Context Protocol (MCP).**

## 🚀 Overview
This system is a complete implementation of an educational series on AI Agents, designed to demonstrate how to build a scalable, intelligent, and context-aware RAG system. It moves beyond traditional RAG by incorporating autonomous agents, long-term memory, and standardized tool interfaces.

### Core Concepts
- **Microservices Architecture**: Independent services for scalability (Gateway, Orchestration, Memory, RAG, MCP, Vector Store).
- **Multi-Agent Coordination**: Supervisor pattern for orchestrating specialized agents.
- **Agentic Memory**: 4-tier memory system (Short-term, Episodic, Semantic, Procedural).
- **Adaptive RAG**: Dynamic retrieval strategies (Single-hop, Multi-hop) based on query complexity.
- **Model Context Protocol (MCP)**: Standardized interface for connecting AI models to data and tools.
- **Generative UI (AG-UI)**: Interactive frontend powered by CopilotKit, enabling human-in-the-loop workflows.

## 🛠️ Tech Stack

### Backend
- **Language**: Python 3.11+
- **Frameworks**: FastAPI, LangChain, LangGraph
- **Databases**:
    - **PostgreSQL**: Long-term memory (Episodic, Semantic).
    - **Redis**: Short-term memory, Caching, Rate Limiting.
    - **ChromaDB**: Vector Store for Semantic Search.
- **Infrastructure**: Docker, Docker Compose

### Frontend (AG-UI)
- **Framework**: Next.js 14+ (React)
- **SDK**: CopilotKit (Native AG-UI Protocol)
- **Styling**: TailwindCSS

---

## 📂 Project Structure

```
agentic-rag-mcp-system/
├── README.md                          # Project Documentation
├── Agentic-RAG-with-MCP.md            # Conceptual Guide
├── docker-compose.yml                 # Docker Orchestration Config
├── run_system.sh                      # Convenience Start Script
├── .env                               # Environment Variables
│
├── services/                          # 🧠 Microservices Backend
│   ├── gateway/                       # [Port 8000] API Gateway
│   │   ├── main.py                    # Entry Point
│   │   ├── middleware/                # Auth & Rate Limiting
│   │   ├── requirements.txt           # Python Dependencies
│   │   └── Dockerfile                 # Container Config
│   │
│   ├── orchestration/                 # [Port 8001] Supervisor Agent
│   │   ├── main.py                    # Agent Logic & Streaming
│   │   ├── agents/                    # Sub-Agents
│   │   │   ├── supervisor.py          # Decision Engine
│   │   │   ├── rag_agent.py           # RAG Worker
│   │   │   ├── memory_agent.py        # Memory Worker
│   │   │   └── tool_agent.py          # Tool Worker
│   │   ├── graph/                     # LangGraph Workflow
│   │   ├── tools/                     # Tool Wrappers
│   │   └── requirements.txt           # Dependencies
│   │
│   ├── memory/                        # [Port 8002] Memory System
│   │   ├── main.py                    # API Endpoints
│   │   ├── models/                    # DB Models
│   │   ├── repositories/              # Data Access
│   │   │   ├── episodic_repo.py       # Postgres Repo
│   │   │   ├── semantic_repo.py       # Vector Repo
│   │   │   ├── short_term_repo.py     # Redis Repo
│   │   │   └── procedural_repo.py     # Rule Repo
│   │   └── requirements.txt           # Dependencies
│   │
│   ├── rag/                           # [Port 8003] RAG Pipeline
│   │   ├── main.py                    # API Endpoints
│   │   ├── pipelines/                 # Core Logic
│   │   │   ├── query_analyzer.py      # Decomposition
│   │   │   ├── retriever.py           # Search
│   │   │   ├── reranker.py            # Re-ranking
│   │   │   └── generator.py           # Generation
│   │   ├── strategies/                # Retrieval Strategies
│   │   │   ├── single_hop.py          # Direct Search
│   │   │   └── multi_hop.py           # Iterative Search
│   │   ├── evaluators/                # Quality Checks
│   │   │   └── relevance_evaluator.py # Relevance Scorer
│   │   └── requirements.txt           # Dependencies
│   │
│   ├── mcp-server/                    # [Port 8004] MCP Server
│   │   ├── main.py                    # Server Impl
│   │   ├── tools/                     # MCP Tools
│   │   │   ├── search_tool.py         # Search
│   │   │   └── analyze_tool.py        # Analysis
│   │   └── requirements.txt           # Dependencies
│   │
│   └── vector-store/                  # [Port 8005] Embeddings
│       ├── main.py                    # ChromaDB API
│       └── requirements.txt           # Dependencies
│
├── frontend/                          # 💻 Next.js Frontend [Port 3000]
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx               # Main Chat UI
│   │   │   ├── layout.tsx             # App Layout
│   │   │   ├── globals.css            # Global Styles
│   │   │   ├── favicon.ico            # Site Icon
│   │   │   └── api/copilotkit/        # Native Protocol Route
│   │   │       └── route.ts           # EmptyAdapter
│   │   ├── components/                # UI Components
│   │   └── lib/                       # Utilities
│   ├── public/                        # Static Assets
│   ├── Dockerfile                     # Container Config
│   ├── package.json                   # Node Dependencies
│   ├── next.config.ts                 # Next.js Config
│   ├── tsconfig.json                  # TypeScript Config
│   ├── eslint.config.mjs              # Linter Config
│   └── postcss.config.mjs             # CSS Config
│
├── shared/                            # 🔗 Shared Modules
│   ├── models/                        # Pydantic Schemas
│   ├── config/                        # Settings
│   └── utils/                         # Helpers
│
├── tests/                             # 🧪 Automated Tests
│   ├── conftest.py                    # Pytest Fixtures
│   └── unit/                          # Unit Test Files
│
├── deployment/                        # ☁️ Deployment
│   ├── kubernetes/                    # K8s Manifests
│   ├── docker/                        # Docker Extras
│   └── scripts/                       # CI Helpers
│
└── scripts/                           # 🛠️ Utility Scripts
    ├── setup.sh                       # Env Setup
    ├── health_check.sh                # Status Check
    └── seed_data.py                   # Data Seeding
```

---

## ⚡ Quick Start Guide

### Prerequisites
- Docker and Docker Compose installed
- **Docker Desktop must be running**
- OpenAI API Key

### Step 1: Clone and Configure
```bash
git clone <repository-url>
cd Agentic-RAG-with-MCP

# Configure Environment Variables
cp .env.example .env

# Edit .env with your API Key
# OPENAI_API_KEY=sk-...
```

### Step 2: Run the System
**Option A: Convenience Script (Recommended)**
```bash
./run_system.sh
```

**Option B: Docker Compose**
```bash
docker compose up -d --build
```

### Step 3: Access the Application
- **Frontend UI**: [http://localhost:3000](http://localhost:3000)
- **Gateway API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check**: `curl http://localhost:8000/health`

---

## 💻 Frontend Development

The frontend is a **Next.js** application integrated with **CopilotKit** (`@copilotkit/react-core`, `@copilotkit/runtime`).

### Key Features
- **Native AG-UI Protocol**: Communicates directly with the backend Orchestration service via NDJSON streams.
- **Generative UI**: Supports dynamic component rendering based on agent state.

### Running Frontend Locally (Without Docker)
If you want to develop the frontend while keeping the backend services in Docker:

1.  **Install Dependencies**:
    ```bash
    cd frontend
    npm install
    ```

2.  **Configure Environment**:
    Create `frontend/.env.local`:
    ```env
    # Points to the local Gateway or Orchestration service
    NEXT_PUBLIC_REMOTE_ACTION_URL=http://localhost:8001/copilotkit
    ```

3.  **Run Development Server**:
    ```bash
    npm run dev
    # UI available at http://localhost:3000
    ```

---

## 🔌 API Reference (Gateway)

The system exposes a unified REST API via the **Gateway Service** (`localhost:8000`).

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/login` | POST | Obtain JWT Access Token |
| `/api/v1/query` | POST | Submit natural language query to agents |
| `/health` | GET | Check system health status |

> **Full API Documentation**: Visit [http://localhost:8000/docs](http://localhost:8000/docs) for the Swagger UI.

---

---

## 🏗️ System Architecture (Technical Deep Dive)

This section provides a technical specification of the implementation, focusing on the internal mechanics of the Orchestration Service, Frontend integration, and the low-level communication protocol.

### 1. Backend Architecture (`services/orchestration`)

The core of the system is the **Orchestration Service**, built with **FastAPI** and **LangGraph**. It acts as the central brain, managing agent state and coordinating specialized workers.

#### 1.1 `AgenticRAGAgent` Class
The primary agent implementation is defined in `main.py`. It extends `LangGraphAgent` (from the shared library) to leverage the LangGraph framework while adhering to the AG-UI protocol.

**Key Design Patterns:**
*   **State Management**:
    *   **Robust Parsing**: In `prepare_stream`, the agent inspects the input `state`. If received as a JSON string (common from some frontend runtimes), it automatically parses it into a Dict.
    *   **Schema**: Explicitly sets `schema_keys` to a Dictionary format to prevent internal library type errors.

#### 1.2 Execution Pipeline (`execute`)
The `execute` method is the heart of the streaming logic. It bypasses default behaviors to ensure strict protocol compliance:
1.  **Input Construction**: Wraps request parameters into a `RunAgentInput` object.
2.  **Delegation**: Calls `_handle_stream_events` (internal method) to generate LangChain/LangGraph events.
3.  **Serialization**: **Critical Step**. The generator loop yields events serialized as **NDJSON** (Newline Delimited JSON) strings using `.model_dump_json()`.
    *   Format: `{"event": "...", "data": {...}}\n`
    *   This prevents "Pydantic object not serializable" errors in the HTTP transport layer.

#### 1.3 Middleware (`force_sse_headers`)
To enable real-time streaming to the CopilotKit frontend, the server employs custom middleware:
*   **Target**: Intercepts requests to `/copilotkit/agents/execute`.
*   **Action**: Overrides response headers to enforce **Server-Sent Events (SSE)**.
    *   `Content-Type: text/event-stream`
    *   `Cache-Control: no-cache`
    *   `X-Accel-Buffering: no`
*   **Purpose**: Prevents the Node.js `CopilotRuntime` (and intermediate proxies) from buffering the response as a single JSON blob, ensuring events are emitted immediately.

### 2. Frontend Architecture (`frontend`)

The frontend is a **Next.js** application integrated with the **CopilotKit** SDK.

#### 2.1 API Route (`route.ts`)
The API route acts as a bridge between the client-side Chat UI and the Backend Service.
*   **Path**: `/api/copilotkit`
*   **Adapter**: Uses `EmptyAdapter` explicitly.
    *   *Why?* The `EmptyAdapter` acts as a pure pass-through. It does not attempt to transform or mock the protocol. This enables the backend to speak the **Native AG-UI Protocol** directly to the client.

#### 2.2 Chat UI
*   **Component**: `CopilotKit` provider wraps the application.
*   **Layout**: Full-screen or Split-screen chat interface.
*   **State**: Manages conversation history and optimistic UI updates based on the streaming events received from the backend.

### 3. Communication Protocol (Native AG-UI)

The system uses a specific dialect of **Server-Sent Events (SSE)** carrying **NDJSON** payloads.

#### 3.1 Request (Frontend -> Backend)
**POST** `/copilotkit/agents/execute`
```json
{
  "threadId": "uuid-v4",
  "name": "agentic_rag",
  "messages": [
    { "role": "user", "content": "Hello", "id": "uuid" }
  ],
  "state": { ... } // OR stringified "{ ... }"
}
```

#### 3.2 Response (Backend -> Frontend)
**Headers**: `Content-Type: text/event-stream`
**Body**: A stream of newline-separated JSON objects (NDJSON).

**Event Types:**
1.  **`on_chat_model_stream`**: Represents a token chunk from the LLM.
2.  **`on_chain_start` / `on_chain_end`**: Marks the lifecycle of LangGraph nodes.
3.  **`on_tool_start` / `on_tool_end`**: Signals tool execution.

---

## 4. Microservices Reference

| Service | Port | Description |
|---------|------|-------------|
| **Gateway** | `8000` | Traffic Ingress, Auth, Rate Limiting |
| **Orchestration** | `8001` | **(Focus)** Multi-Agent Supervisor logic |
| **Memory** | `8002` | Redis (Hot) + Postgres (Cold) Storage |
| **RAG** | `8003` | Vector Search & Generation Pipeline |
| **MCP Server** | `8004` | Standardized Tool Interface |
| **Vector Store** | `8005` | ChromaDB Embedding Engine |

^ (See **Quick Start** for deployment instructions)


---

## 🧪 Testing

### End-to-End Query (Curl)
```bash
# 1. Login
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "test_user", "password": "password"}' | jq -r .access_token)

# 2. Query
curl -X POST http://localhost:8000/api/v1/query \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is Agentic RAG?",
    "user_id": "test_user"
  }'
```
