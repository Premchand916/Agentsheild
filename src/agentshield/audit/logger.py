import json
import structlog
from pathlib import Path
from agentshield.audit.models import AuditEvent

logger = structlog.get_logger()

LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "audit.jsonl"

def log_audit_event(event: AuditEvent):
    """
    Validates and writes an AuditEvent to the append-only JSONL log.
    """
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        
        # Dump model, converting datetime objects to ISO strings
        data = event.model_dump()
        data["timestamp"] = data["timestamp"].isoformat()
        
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(data) + "\n")
            
        logger.info("Structured audit event logged successfully", session_id=event.request.session_id)
    except Exception as e:
        logger.error("Failed to append to audit log file", error=str(e))
