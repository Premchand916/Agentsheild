import json
import logging
from logging.handlers import RotatingFileHandler
import structlog
from pathlib import Path
from agentshield.audit.models import AuditEvent

logger = structlog.get_logger()

LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "audit.jsonl"

audit_logger = logging.getLogger("agentshield.audit")
audit_logger.setLevel(logging.INFO)
audit_logger.propagate = False

def setup_audit_logger():
    if not audit_logger.handlers:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        # Max file size 5MB, keeping 5 backup logs
        handler = RotatingFileHandler(
            LOG_FILE,
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        audit_logger.addHandler(handler)

def log_audit_event(event: AuditEvent):
    """
    Validates and writes an AuditEvent to the rotating JSONL log.
    """
    try:
        setup_audit_logger()
        
        # Dump model, converting datetime objects to ISO strings
        data = event.model_dump()
        data["timestamp"] = data["timestamp"].isoformat()
        
        # Write using the rotating handler
        audit_logger.info(json.dumps(data))
        
        logger.info("Structured audit event logged successfully", session_id=event.request.session_id)
    except Exception as e:
        logger.error("Failed to append to audit log file", error=str(e))
