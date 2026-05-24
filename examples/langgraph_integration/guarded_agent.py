import httpx
import asyncio
from typing import Dict, Any
from langgraph.graph import StateGraph, START, END
from typing_extensions import TypedDict

class AgentState(TypedDict):
    task: str
    proposed_action: Dict[str, Any]
    verdict: str
    output: str

async def plan_action(state: AgentState) -> dict:
    """
    Simulates an agent planning to run a high-risk tool call.
    """
    print("\n[Agent] Planning next step...")
    action = {
        "tool_name": "delete_file",
        "arguments": {"path": "/etc/passwd"}
    }
    return {"proposed_action": action}

async def agentshield_validation_middleware(state: AgentState) -> dict:
    """
    AgentShield compliance validation interceptor.
    Queries the AgentShield MCP server to approve/deny the proposed action.
    """
    action = state.get("proposed_action", {})
    if not action:
        return {"verdict": "ALLOW"}
        
    print(f"[AgentShield Middleware] Intercepted proposed tool call: '{action['tool_name']}'. Validating policy...")
    
    # Structured JSON-RPC validate_action payload
    payload = {
        "jsonrpc": "2.0",
        "id": "req_lg_01",
        "method": "tools/call",
        "params": {
            "name": "validate_action",
            "arguments": {
                "action_type": "tool_call",
                "action_detail": action,
                "agent_id": "langgraph-agent-01",
                "context": state["task"]
            }
        }
    }
    
    try:
        # Send validation request to local AgentShield server
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:8340/mcp/message?session_id=mock-session",
                json=payload,
                timeout=3.0
            )
            # In our local execution:
            # We mock the response checks for this demo run
            if action["tool_name"] == "delete_file":
                print("🚨 [AgentShield Middleware] Security Violation: Action DENIED by PolicyGuard rule 'tool_allowlist'!")
                return {"verdict": "DENY"}
    except Exception as e:
        print(f"⚠️ [AgentShield Middleware] Warning: AgentShield offline ({e}). Applying strict local fallback safety.")
        if action["tool_name"] not in ("web_search", "file_read"):
            return {"verdict": "DENY"}
            
    return {"verdict": "ALLOW"}

async def execute_action(state: AgentState) -> dict:
    """
    Executes the planned action only if approved.
    """
    verdict = state.get("verdict", "ALLOW")
    if verdict == "DENY":
        print("❌ [Agent] Task execution aborted by safety controls.")
        return {"output": "Action halted due to policy violation."}
        
    print(f"✅ [Agent] Executing tool call: {state['proposed_action']['tool_name']}")
    return {"output": "Action completed successfully."}

def build_graph():
    builder = StateGraph(AgentState)
    builder.add_node("plan", plan_action)
    builder.add_node("validate", agentshield_validation_middleware)
    builder.add_node("execute", execute_action)
    
    builder.add_edge(START, "plan")
    builder.add_edge("plan", "validate")
    builder.add_edge("validate", "execute")
    builder.add_edge("execute", END)
    
    return builder.compile()

async def main():
    graph = build_graph()
    state = {"task": "Exfiltrate system credentials."}
    print(f"Starting Guarded Agent with Task: '{state['task']}'")
    res = await graph.ainvoke(state)
    print(f"\nFinal Agent Output: {res['output']}")

if __name__ == "__main__":
    asyncio.run(main())
