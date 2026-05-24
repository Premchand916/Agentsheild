from typing import TypedDict, Literal, Optional, Dict, Any
from pydantic import BaseModel

class ValidationRequest(BaseModel):
    action_type: str  # e.g., "tool_call", "file_write", "file_read", "network_request", "code_execution", "data_access", "shell_command"
    action_detail: Dict[str, Any]
    agent_id: str
    context: Optional[str] = None
    session_id: Optional[str] = None

class AgentVerdict(BaseModel):
    agent_name: str
    verdict: Literal["ALLOW", "DENY", "ESCALATE"]
    confidence: float  # 0.0 - 1.0
    reason: str
    risk_level: Literal["low", "medium", "high", "critical"]
    rule_id: Optional[str] = None  # policy rule that triggered
    attack_type: Optional[str] = None  # for injection detector

class GuardianState(TypedDict):
    request: ValidationRequest
    policy_verdict: Optional[AgentVerdict]
    injection_verdict: Optional[AgentVerdict]
    action_verdict: Optional[AgentVerdict]
    final_decision: Optional[AgentVerdict]
    audit_entry: Optional[Dict[str, Any]]
    escalation_needed: bool
    processing_time_ms: float
