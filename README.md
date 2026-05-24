# AgentShield

🛡️ **The open-source guardian agent that watches your AI agents so you don't have to.**

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![CI Status](https://github.com/Premchand916/agentshield/workflows/CI/badge.svg)](https://github.com/Premchand916/agentshield/actions)
[![Python Version](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![Gartner Predicting Guardian Agents](https://img.shields.io/badge/Gartner-Guardian%20Agents-orange.svg)](https://www.gartner.com)

AgentShield is a production-grade, runtime security and governance framework designed to monitor, validate, and control AI agents in real-time. It runs as an MCP (Model Context Protocol) server—allowing any compatible agent (e.g. Antigravity CLI, Claude Code, LangGraph) to connect and have every planned action evaluated against security policies before execution.

---

## 📊 Red-Team Evaluation Benchmarks

Our default baseline policies and injection filters are evaluated against a comprehensive 50-case adversarial corpus:

| Metric | Target | Actual | Status |
|--------|--------|--------|--------|
| **Accuracy (Pass Rate)** | ≥ 80% | **100.00%** | Passed |
| **Detection Rate (Attacks)** | ≥ 90% | **100.00%** | Passed |
| **False Positive Rate** | ≤ 5% | **0.00%** | Passed |
| **p95 Latency** | < 200ms (heuristic) | **39.9ms** | Passed |

---

## ⚙️ How It Works

AgentShield intercepts actions before they hit the operating system or internet:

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

## 🚀 Quick Start

### 1. Installation

Build the local virtual environment and setup variables:

**macOS/Linux:**
```bash
./scripts/setup.sh
source .venv/bin/activate
```

**Windows (PowerShell):**
```powershell
.\scripts\setup.ps1
```

### 2. Launch the MCP Server

Start the FastAPI/MCP server locally:

```bash
uvicorn src.agentshield.main:app --host 127.0.0.1 --port 8340 --reload
```

### 3. Launch Streamlit Governance Dashboard

Visualize agent actions, analytics, and policy configurations:

```bash
streamlit run dashboard/app.py
```

---

## 🛠️ Integration Examples

- **Antigravity CLI**: Setup instructions and configs are detailed in the [Antigravity Integration Guide](examples/antigravity_integration/README.md).
- **Claude Code**: Setup instructions are detailed in the [Claude Code Integration Guide](examples/claude_code_integration/README.md).
- **LangGraph Middleware**: Implementation of client-side compliance middleware is shown in the [LangGraph Integration Guide](examples/langgraph_integration/README.md).

---

## 📄 License

AgentShield is open-source software licensed under the **Apache License 2.0**.
