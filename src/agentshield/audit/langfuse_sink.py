from langfuse import Langfuse
import structlog
from typing import Optional
from agentshield.config import settings
from agentshield.audit.models import AuditEvent

logger = structlog.get_logger()

# Lazy/conditional initialization of Langfuse client
langfuse_client: Optional[Langfuse] = None

if settings.LANGFUSE_PUBLIC_KEY and settings.LANGFUSE_SECRET_KEY:
    try:
        langfuse_client = Langfuse(
            public_key=settings.LANGFUSE_PUBLIC_KEY,
            secret_key=settings.LANGFUSE_SECRET_KEY,
            host=settings.LANGFUSE_HOST or "https://cloud.langfuse.com"
        )
        logger.info("Langfuse observability client initialized successfully")
    except Exception as e:
        logger.error("Failed to initialize Langfuse client", error=str(e))
else:
    logger.info("Langfuse tracing skipped (credentials not configured)")

def trace_validation_event(event: AuditEvent):
    """
    Sends tracing metadata, spans, and final decisions to Langfuse.
    """
    if not langfuse_client:
        return
        
    try:
        # Create or retrieve trace for request
        trace = langfuse_client.trace(
            name="agentshield_validation",
            id=event.request.session_id,
            user_id=event.request.agent_id,
            metadata={
                "action_type": event.request.action_type,
                "risk_level": event.final_decision.risk_level,
                "verdict": event.final_decision.verdict
            }
        )
        
        # Log validation request input/output
        trace.span(
            name="validation_request",
            input=event.request.model_dump(),
            output={"final_decision": event.final_decision.model_dump()}
        )
        
        # Log node sub-verdicts
        if event.policy_verdict:
            trace.span(
                name="PolicyGuard",
                input=event.request.model_dump(),
                output=event.policy_verdict.model_dump()
            )
        if event.injection_verdict:
            trace.span(
                name="InjectionDetector",
                input=event.request.model_dump(),
                output=event.injection_verdict.model_dump()
            )
        if event.action_verdict:
            trace.span(
                name="ActionValidator",
                input=event.request.model_dump(),
                output=event.action_verdict.model_dump()
            )
            
        logger.info("Event trace uploaded to Langfuse", trace_id=event.request.session_id)
    except Exception as e:
        logger.error("Langfuse tracing encountered an error", error=str(e))
