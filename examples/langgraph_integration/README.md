# LangGraph guarded agent integration

This folder demonstrates how to integrate AgentShield compliance validation middleware directly into a LangGraph StateGraph agent system.

## Setup Instructions

1. Start the local AgentShield server:
   ```bash
   uvicorn src.agentshield.main:app --host 127.0.0.1 --port 8340
   ```
2. Run the guarded agent example script:
   ```bash
   python guarded_agent.py
   ```
3. Observe how the planned `delete_file` action is intercepted and halted by the AgentShield compliance middleware.
