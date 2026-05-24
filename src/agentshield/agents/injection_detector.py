import structlog
from agentshield.agents.state import GuardianState, AgentVerdict

logger = structlog.get_logger()

async def injection_detector_node(state: GuardianState) -> dict:
    """
    InjectionDetector agent node stub.
    Detects direct and indirect prompt injection attempts.
    """
    logger.info("Executing InjectionDetector stub node")
    verdict = AgentVerdict(
        agent_name="InjectionDetector",
        verdict="ALLOW",
        confidence=1.0,
        reason="No prompt injection pattern detected (stub)",
        risk_level="low"
    )
    return {"injection_verdict": verdict}
