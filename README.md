# Nexus

> An open-source AI Agent Framework for building autonomous, tool-using, memory-enabled AI systems.

Nexus is a modular framework for developing AI agents that can reason, plan, use tools, retrieve knowledge, collaborate with other agents, and interact through a modern web interface.

It combines a Python backend with a Next.js frontend while keeping providers, tools, memory, and orchestration completely modular.

---

## Features

### Multi-Agent System

- Planner Agent
- Research Agent
- Coding Agent
- General Purpose Agent
- ReAct Agent
- Agent Orchestrator
- Task Graph Execution

### LLM Provider Routing

Supports multiple providers with automatic routing and failover.

- Ollama
- OpenAI
- Anthropic

### Memory

- Long-term vector memory
- Semantic retrieval
- Conversation history
- Memory management APIs

### Document Intelligence

- PDF ingestion
- DOCX ingestion
- Markdown ingestion
- HTML ingestion
- Plain text ingestion
- Automatic document cleaning
- Chunking pipeline
- Metadata extraction

### Tool Framework

- Calculator
- Filesystem
- Clock
- UUID Generator
- JSON Formatter
- MCP Tools
- Custom Tool API

### MCP Support

- MCP Client
- MCP Tool Registry
- Tool Adapters
- Session Management
- Multiple Transport Layers

### Job System

- Background workers
- Job scheduler
- Job queue
- Worker pool

### Modern Frontend

- Chat interface
- Agent dashboard
- Memory explorer
- Document manager
- MCP dashboard
- Provider management
- Settings
- Job monitoring

### API

REST APIs for

- Chat
- Agents
- Documents
- Memory
- Jobs
- Providers
- MCP
- Conversations

---

# Architecture

```
                +---------------------+
                |   Next.js Frontend  |
                +----------+----------+
                           |
                     REST API
                           |
               +-----------v-----------+
               |      FastAPI          |
               +-----------+-----------+
                           |
      +--------------------+--------------------+
      |                    |                    |
  Agent System         Memory             Tool System
      |                    |                    |
 Planner            Vector Store         Local Tools
 Research           Embeddings           MCP Tools
 Coding             Retrieval            Custom Tools
 General                                  Function Tools
      |
  LangGraph
      |
 Provider Router
      |
+-----+------------+-------------+
|                  |             |
Ollama          OpenAI      Anthropic
```

---

# Project Structure

```
frontend/                  Next.js application

src/nexus/
    agents/                Multi-agent system
    application/           Business logic
    core/                  Domain models
    infrastructure/        Providers & persistence
    interfaces/            REST APIs
    config/                Dependency injection

tests/
    unit/
    integration/
    e2e/
```

---

# Tech Stack

### Backend

- Python
- FastAPI
- LangGraph
- SQLAlchemy
- Alembic
- Pydantic

### AI

- Ollama
- OpenAI
- Anthropic
- MCP

### Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS
- shadcn/ui

---

# Getting Started

## Clone

```bash
git clone https://github.com/bhumisachdev12/nexus.git
cd nexus
```

## Backend

```bash
python -m venv .venv

source .venv/bin/activate

pip install -e .

uvicorn src.nexus.main:app --reload
```

## Frontend

```bash
cd frontend

npm install

npm run dev
```

---

# Running Tests

```bash
pytest
```

or

```bash
pytest tests/unit
pytest tests/integration
pytest tests/e2e
```

---

# Roadmap

- [x] Multi-agent framework
- [x] Tool execution
- [x] Memory system
- [x] Provider routing
- [x] MCP support
- [x] Document ingestion
- [x] Background jobs
- [x] Next.js dashboard

### Planned

- [ ] Voice agents
- [ ] Browser automation
- [ ] Multi-modal support
- [ ] Knowledge graph memory
- [ ] Distributed agents
- [ ] Kubernetes deployment
- [ ] Authentication
- [ ] Marketplace for tools

---

# Why Nexus?

Most AI applications tightly couple models, tools, memory, and orchestration.

Nexus separates each concern into independent modules so developers can swap providers, extend capabilities, and build production-ready AI systems without rewriting core infrastructure.

---

# Contributing

Contributions, issues, and feature requests are welcome.

---

# License

MIT License
