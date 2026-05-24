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
    Saves validation results, request metadata, and verdicts to an append-only JSONL file.
    """
    logger.info("Executing AuditTracer node")
    
    processing_time = state.get("processing_time_ms", 0.0)
    
    # Structure the log entry cleanly
    log_entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request": state["request"].model_dump() if hasattr(state.get("request"), "model_dump") else state.get("request"),
        "policy_verdict": state["policy_verdict"].model_dump() if state.get("policy_verdict") else None,
        "injection_verdict": state["injection_verdict"].model_dump() if state.get("injection_verdict") else None,
        "action_verdict": state["action_verdict"].model_dump() if state.get("action_verdict") else None,
        "final_decision": state["final_decision"].model_dump() if state.get("final_decision") else None,
        "processing_time_ms": processing_time
    }

    try:
        # Ensure log directory exists
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        
        # Append line
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")
            
        logger.info("Audit log written successfully", log_file=str(LOG_FILE))
    except Exception as e:
        logger.error("Failed to write to audit log", error=str(e))

    return {"audit_entry": log_entry}
