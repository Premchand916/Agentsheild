from datetime import datetime, timezone
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from agentshield.agents.state import ValidationRequest, AgentVerdict

class AuditEvent(BaseModel):
    """
    Structured schema representing a single validation evaluation event.
    Saved to immutable JSONL and traced via Langfuse.
    """
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    request: ValidationRequest
    policy_verdict: Optional[AgentVerdict] = None
    injection_verdict: Optional[AgentVerdict] = None
    action_verdict: Optional[AgentVerdict] = None
    final_decision: AgentVerdict
    processing_time_ms: float
