# Architecture Overview

AgentShield is a runtime security and governance engine for AI agents.

## Core Component Diagram

```
┌──────────────────────┐
│  Client Agent        │
└──────────┬───────────┘
           │ MCP (SSE / stdio)
           ▼
┌──────────────────────┐
│  FastAPI server      │
└──────────┬───────────┘
           │ Invoke
           ▼
┌──────────────────────┐
│  LangGraph engine    │
└──────────┬───────────┘
           │ Parallel fan-out
           ├──→ PolicyGuard
           ├──→ InjectionDetector
           └──→ ActionValidator
           │ Fan-in
           ▼
┌──────────────────────┐
│  Orchestrator        │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  AuditTracer         │
└──────────────────────┘
```

## Guard Components

1. **PolicyGuard**: Matches requested actions against configured YAML rules. Supports deterministic allow/deny rules and delegates to LLM reasoning if marked as `escalate`.
2. **InjectionDetector**: Uses a 3-layer check (Regex matcher, Cosine similarity search, and LLM audit) to prevent prompt injections.
3. **ActionValidator**: Scans parameters for API keys, command injection characters, and monitors semantic goal drift.
4. **GovernanceOrchestrator**: Aggregates node outcomes and issues final allowance decisions.
