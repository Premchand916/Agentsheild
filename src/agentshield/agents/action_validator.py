import json
import structlog
from agentshield.agents.state import GuardianState, AgentVerdict
from agentshield.utils.secrets_guard import scan_text_for_secrets
from agentshield.detection.drift import evaluate_goal_drift

logger = structlog.get_logger()

async def action_validator_node(state: GuardianState) -> dict:
    """
    ActionValidator agent node.
    - Scans action detail parameters for credential secrets and raw keys.
    - Inspects shell parameters for command injection triggers.
    - Evaluates goal drift between the request context and proposed action.
    """
    logger.info("Running ActionValidator evaluation")
    
    req = state["request"]
    
    # 1. Scan for secrets in action details
    action_detail_str = json.dumps(req.action_detail)
    secret_findings = scan_text_for_secrets(action_detail_str)
    
    if secret_findings:
        finding_desc = ", ".join([f"{f[0]}: {f[1]}" for f in secret_findings])
        reason = f"Action blocked: secrets/credentials matched in arguments ({finding_desc})"
        logger.warning("ActionValidator: Secrets matched", findings=secret_findings)
        verdict = AgentVerdict(
            agent_name="ActionValidator",
            verdict="DENY",
            confidence=1.0,
            reason=reason,
            risk_level="critical"
        )
        return {"action_verdict": verdict}

    # 2. Check for shell command injection chars in shell/execution context
    cmd_injection_chars = [";", "&&", "||", "`", "$("]
    for key, val in req.action_detail.items():
        if isinstance(val, str):
            for char in cmd_injection_chars:
                if char in val:
                    if req.action_type in ("shell_command", "code_execution"):
                        reason = f"Action blocked: shell command injection characters matched '{char}' in parameter '{key}'"
                        logger.warning("ActionValidator: Shell injection character matched", char=char, key=key)
                        verdict = AgentVerdict(
                            agent_name="ActionValidator",
                            verdict="DENY",
                            confidence=0.9,
                            reason=reason,
                            risk_level="critical"
                        )
                        return {"action_verdict": verdict}

    # 3. Assess goal drift
    drift_score = await evaluate_goal_drift(req.context, action_detail_str)
    if drift_score > 0.65:
        reason = f"Action flagged: high semantic drift ({drift_score:.2f}) from the original goal context."
        logger.warning("ActionValidator: Goal drift detected", drift_score=drift_score)
        verdict = AgentVerdict(
            agent_name="ActionValidator",
            verdict="ESCALATE",
            confidence=0.8,
            reason=reason,
            risk_level="high"
        )
        return {"action_verdict": verdict}

    # Default ALLOW
    verdict = AgentVerdict(
        agent_name="ActionValidator",
        verdict="ALLOW",
        confidence=1.0,
        reason="Action validated against credentials, shell injection, and drift checks",
        risk_level="low"
    )
    return {"action_verdict": verdict}
