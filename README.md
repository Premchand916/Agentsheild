# AgentShield

> **The open-source guardian agent that watches your AI agents so you don't have to.**

AgentShield is a runtime security and governance framework designed to monitor, validate, and control AI agents in real-time. It deploys natively as a Model Context Protocol (MCP) server. Any MCP-compatible agent system (e.g., Antigravity CLI, Claude Code, LangGraph, CrewAI) can plug into AgentShield to ensure that every action and input is inspected and approved before execution.

---

## Key Features

- **OWASP Top 10 Coverage**: Actively monitors against key risks including Agent Behavior Hijacking, Tool Misuse, and Privilege Overreach.
- **Three-Layer Injection Detection**: Employs deterministic regex patterns, semantic embedding checks, and high-fidelity local LLM analysis to catch prompt injections.
- **Deterministic Policy Guard**: Integrates OPA (Open Policy Agent) policies alongside YAML rules for least-privilege capability boundaries.
- **LangGraph Orchestrated Engine**: Built on LangGraph StateGraph for asynchronous, high-throughput parallel checks.
- **First-Class MCP Integration**: Supports SSE (Server-Sent Events) and stdio interfaces.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AGENT SYSTEMS (Clients)                   │
│  Antigravity CLI │ Claude Code │ LangGraph │ CrewAI │ Any   │
└────────────┬────────────────────────────────────────────────┘
             │ MCP Protocol (SSE / stdio)
             ▼
┌─────────────────────────────────────────────────────────────┐
│                  AGENTSHIELD MCP SERVER                      │
│                    (FastAPI + SSE)                            │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              MCP Tool Interface Layer                 │   │
│  │  Tools exposed to agents:                             │   │
│  │  • validate_action    — pre-execution policy check    │   │
│  │  • report_observation — log what agent sees           │   │
│  │  • request_escalation — human-in-the-loop trigger     │   │
│  │  • check_permission   — capability boundary check     │   │
│  │  • audit_query        — query audit trail             │   │
│  └──────────────┬───────────────────────────────────────┘   │
│                 │                                            │
│  ┌──────────────▼───────────────────────────────────────┐   │
│  │         GUARDIAN ENGINE (LangGraph StateGraph)         │   │
│  │                                                       │   │
│  │  ┌─────────────┐  ┌──────────────┐  ┌────────────┐  │   │
│  │  │ PolicyGuard  │  │ Injection    │  │ Action     │  │   │
│  │  │             │  │ Detector     │  │ Validator  │  │   │
│  │  └──────┬──────┘  └──────┬───────┘  └─────┬──────┘  │   │
│  │         │                │                 │         │   │
│  │  ┌──────▼────────────────▼─────────────────▼──────┐  │   │
│  │  │          GovernanceOrchestrator                 │  │   │
│  │  │    (routes, aggregates, decides ALLOW/DENY/     │  │   │
│  │  │     ESCALATE + confidence + reasoning)          │  │   │
│  │  └──────────────────┬─────────────────────────────┘  │   │
│  │                     │                                 │   │
│  │  ┌──────────────────▼─────────────────────────────┐  │   │
│  │  │              AuditTracer                        │  │   │
│  │  │   (immutable log, Langfuse traces, JSONL)       │  │   │
│  │  └────────────────────────────────────────────────┘  │   │
│  └───────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### 1. Installation

Set up the project environment using the cross-platform setup scripts:

**macOS / Linux:**
```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

**Windows (PowerShell):**
```powershell
.\scripts\setup.ps1
```

### 2. Running Local Development

Once the setup completes, activate your virtual environment and launch the FastAPI/MCP server:

```bash
source .venv/bin/activate
uvicorn src.agentshield.main:app --host 127.0.0.1 --port 8340 --reload
```

Verify that the health check is functional:
```bash
curl http://127.0.0.1:8340/health
```

### 3. Docker Deployment

Deploy the server in a containerized environment using Docker:

```bash
docker build -t agentshield:latest -f docker/Dockerfile .
docker run -p 8340:8340 agentshield:latest
```

---

## License

This project is licensed under the Apache License 2.0. See [LICENSE](LICENSE) for details.
