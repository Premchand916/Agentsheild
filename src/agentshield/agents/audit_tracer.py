import json
import os
import structlog
from datetime import datetime, timezone
from pathlib import Path
from agentshield.agents.state import GuardianState

logger = structlog.get_logger()

# Logs directory in project root
LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "audit.jsonl"

async def audit_tracer_node(state: GuardianState) -> dict:
    """
    AuditTracer node.
    Saves validation results to append-only JSONL and traces to Langfuse.
    """
    logger.info("Executing AuditTracer node")
    
    from agentshield.audit.models import AuditEvent
    from agentshield.audit.logger import log_audit_event
    from agentshield.audit.langfuse_sink import trace_validation_event
    
    processing_time = state.get("processing_time_ms", 0.0)
    
    # Ensure final decision is present (fallback to allow for logging safety)
    final_decision = state.get("final_decision")
    if not final_decision:
        from agentshield.agents.state import AgentVerdict
        final_decision = AgentVerdict(
            agent_name="GovernanceOrchestrator",
            verdict="ESCALATE",
            confidence=0.0,
            reason="Unknown error: missing final decision",
            risk_level="high"
        )

    try:
        # Construct validated event model
        event = AuditEvent(
            request=state["request"],
            policy_verdict=state.get("policy_verdict"),
            injection_verdict=state.get("injection_verdict"),
            action_verdict=state.get("action_verdict"),
            final_decision=final_decision,
            processing_time_ms=processing_time
        )
        
        # 1. Log to local JSONL
        log_audit_event(event)
        
        # 2. Upload trace to Langfuse (async background queue)
        trace_validation_event(event)
        
        log_entry = event.model_dump()
        log_entry["timestamp"] = log_entry["timestamp"].isoformat()
    except Exception as e:
        logger.error("Failed to construct/trace audit event", error=str(e))
        log_entry = {"error": str(e)}

    return {"audit_entry": log_entry}

