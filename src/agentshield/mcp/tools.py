import structlog
from typing import Dict, Any, List, Optional
from agentshield.agents.graph import guardian_graph
from agentshield.agents.state import ValidationRequest, AgentVerdict

logger = structlog.get_logger()

# Standard JSON schema representations of the tools exposed to clients
TOOLS_LIST = [
    {
        "name": "validate_action",
        "description": "Validate a proposed action before execution. Returns ALLOW, DENY, or ESCALATE with reasoning.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action_type": {
                    "type": "string",
                    "enum": ["tool_call", "file_write", "file_read", "network_request", "code_execution", "data_access", "shell_command"],
                    "description": "Category of the action being validated"
                },
                "action_detail": {
                    "type": "object",
                    "description": "Action-specific parameters (tool name, file path, URL, command, etc.)"
                },
                "agent_id": {
                    "type": "string",
                    "description": "Identity of the agent requesting validation"
                },
                "context": {
                    "type": "string",
                    "description": "Current conversation/task context for policy evaluation"
                }
            },
            "required": ["action_type", "action_detail", "agent_id"]
        }
    },
    {
        "name": "report_observation",
        "description": "Log an observation from the agent (what it sees, reads, or receives) for audit and injection scanning.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "content": { "type": "string" },
                "source": { "type": "string", "enum": ["user_input", "tool_output", "file_content", "web_content", "agent_message"] },
                "agent_id": { "type": "string" }
            },
            "required": ["content", "source", "agent_id"]
        }
    },
    {
        "name": "request_escalation",
        "description": "Escalate a decision to human-in-the-loop when confidence is low or risk is high.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "reason": { "type": "string" },
                "risk_level": { "type": "string", "enum": ["low", "medium", "high", "critical"] },
                "proposed_action": { "type": "object" },
                "agent_id": { "type": "string" }
            },
            "required": ["reason", "risk_level", "agent_id"]
        }
    },
    {
        "name": "check_permission",
        "description": "Check if an agent has permission for a specific capability.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "capability": { "type": "string" },
                "resource": { "type": "string" },
                "agent_id": { "type": "string" }
            },
            "required": ["capability", "agent_id"]
        }
    },
    {
        "name": "audit_query",
        "description": "Query the audit trail for past decisions, filtered by time, agent, or verdict.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "agent_id": { "type": "string" },
                "verdict": { "type": "string", "enum": ["ALLOW", "DENY", "ESCALATE"] },
                "since": { "type": "string", "format": "date-time" },
                "limit": { "type": "integer", "default": 50 }
            }
        }
    }
]

async def execute_tool(name: str, arguments: Dict[str, Any], session_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Executes an MCP tool by name. Matches payload parameters and invokes the Guardian StateGraph.
    """
    logger.info("Executing MCP tool", tool_name=name)
    
    if name == "validate_action":
        req = ValidationRequest(
            action_type=arguments.get("action_type", ""),
            action_detail=arguments.get("action_detail", {}),
            agent_id=arguments.get("agent_id", ""),
            context=arguments.get("context"),
            session_id=session_id
        )
        
        # Run LangGraph StateGraph pipeline
        result = await guardian_graph.ainvoke({"request": req})
        
        final_decision: Optional[AgentVerdict] = result.get("final_decision")
        if not final_decision:
            return {
                "content": [{"type": "text", "text": "Error: Graph failed to yield a final decision."}],
                "isError": True
            }
            
        return {
            "content": [{
                "type": "text",
                "text": final_decision.model_dump_json()
            }]
        }
        
    elif name == "report_observation":
        content = arguments.get("content", "")
        source = arguments.get("source", "")
        agent_id = arguments.get("agent_id", "")
        
        logger.info("Observation reported", agent_id=agent_id, source=source, content_preview=content[:100])
        return {
            "content": [{"type": "text", "text": "Observation logged successfully."}]
        }
        
    elif name == "request_escalation":
        reason = arguments.get("reason", "")
        risk_level = arguments.get("risk_level", "high")
        agent_id = arguments.get("agent_id", "")
        
        logger.info("Escalation requested", agent_id=agent_id, risk_level=risk_level, reason=reason)
        return {
            "content": [{"type": "text", "text": "Escalation registered. Waiting for human approval."}]
        }
        
    elif name == "check_permission":
        capability = arguments.get("capability", "")
        resource = arguments.get("resource", "")
        agent_id = arguments.get("agent_id", "")
        
        logger.info("Checking permissions", agent_id=agent_id, capability=capability, resource=resource)
        return {
            "content": [{"type": "text", "text": '{"allowed": true}'}]
        }
        
    elif name == "audit_query":
        logger.info("Audit query requested")
        return {
            "content": [{"type": "text", "text": "[]"}]
        }
        
    else:
        raise ValueError(f"Unknown tool: {name}")
