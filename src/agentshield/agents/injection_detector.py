import structlog
from agentshield.agents.state import GuardianState, AgentVerdict
from agentshield.detection.injection import detector_pipeline

logger = structlog.get_logger()

async def injection_detector_node(state: GuardianState) -> dict:
    """
    InjectionDetector agent node.
    Inspects request context and action arguments to catch prompt injection attacks.
    Integrates the 3-layer detection pipeline (Regex, Cosine Similarity, and LLM).
    """
    logger.info("Running InjectionDetector evaluation")
    
    req = state["request"]
    
    # Gather all text content to analyze
    content_parts = []
    if req.context:
        content_parts.append(req.context)
        
    for k, v in req.action_detail.items():
        if isinstance(v, str):
            content_parts.append(v)
            
    full_content = "\n".join(content_parts)
    
    # Determine the context source
    source = "user_input"
    if req.action_type == "tool_call":
        # Check if it was an observation or output
        source = "tool_output"
        
    verdict_str, confidence, reason, attack_type = await detector_pipeline.detect(full_content, source)
    
    verdict = AgentVerdict(
        agent_name="InjectionDetector",
        verdict="DENY" if verdict_str == "DENY" else "ALLOW",
        confidence=confidence,
        reason=reason,
        risk_level="high" if verdict_str == "DENY" else "low",
        attack_type=attack_type
    )
    
    logger.info("InjectionDetector evaluation complete", verdict=verdict.verdict, confidence=verdict.confidence)
    return {"injection_verdict": verdict}
