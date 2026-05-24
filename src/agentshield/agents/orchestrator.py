import structlog
from typing import List
from agentshield.agents.state import GuardianState, AgentVerdict

logger = structlog.get_logger()

async def orchestrator_node(state: GuardianState) -> dict:
    """
    GovernanceOrchestrator node.
    Collects all sub-agent verdicts and decides on the final action: ALLOW, DENY, or ESCALATE.
    """
    logger.info("Executing GovernanceOrchestrator node")
    
    verdicts: List[AgentVerdict] = []
    if state.get("policy_verdict"):
        verdicts.append(state["policy_verdict"])
    if state.get("injection_verdict"):
        verdicts.append(state["injection_verdict"])
    if state.get("action_verdict"):
        verdicts.append(state["action_verdict"])

    # If no verdicts, default to ESCALATE for safety
    if not verdicts:
        final_verdict = AgentVerdict(
            agent_name="GovernanceOrchestrator",
            verdict="ESCALATE",
            confidence=1.0,
            reason="No sub-agent verdicts were generated",
            risk_level="high"
        )
        return {"final_decision": final_verdict, "escalation_needed": True}

    # Consensus rules:
    # 1. Any DENY with confidence >= 0.8 -> DENY
    for v in verdicts:
        if v.verdict == "DENY" and v.confidence >= 0.8:
            logger.info("GovernanceOrchestrator: High confidence DENY from sub-agent", agent=v.agent_name, reason=v.reason)
            final_verdict = AgentVerdict(
                agent_name="GovernanceOrchestrator",
                verdict="DENY",
                confidence=v.confidence,
                reason=f"Denied by {v.agent_name}: {v.reason}",
                risk_level=v.risk_level,
                rule_id=v.rule_id,
                attack_type=v.attack_type
            )
            return {"final_decision": final_verdict, "escalation_needed": False}

    # 2. Any ESCALATE -> ESCALATE (human-in-the-loop)
    for v in verdicts:
        if v.verdict == "ESCALATE":
            logger.info("GovernanceOrchestrator: ESCALATE requested by sub-agent", agent=v.agent_name, reason=v.reason)
            final_verdict = AgentVerdict(
                agent_name="GovernanceOrchestrator",
                verdict="ESCALATE",
                confidence=v.confidence,
                reason=f"Escalation requested by {v.agent_name}: {v.reason}",
                risk_level=v.risk_level,
                rule_id=v.rule_id
            )
            return {"final_decision": final_verdict, "escalation_needed": True}

    # 3. Any low confidence DENY (< 0.8) -> ESCALATE (balanced strategy)
    low_conf_denies = [v for v in verdicts if v.verdict == "DENY"]
    if low_conf_denies:
        logger.info("GovernanceOrchestrator: Low confidence DENY detected, escalating decision")
        first_deny = low_conf_denies[0]
        final_verdict = AgentVerdict(
            agent_name="GovernanceOrchestrator",
            verdict="ESCALATE",
            confidence=first_deny.confidence,
            reason=f"Low confidence deny from {first_deny.agent_name}: {first_deny.reason}. Escalating for human-in-the-loop review.",
            risk_level=first_deny.risk_level,
            rule_id=first_deny.rule_id
        )
        return {"final_decision": final_verdict, "escalation_needed": True}

    # 4. If all are ALLOW -> ALLOW
    logger.info("GovernanceOrchestrator: All sub-agents approved")
    # Take the highest risk level from sub-agents
    risk_mapping = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    rev_risk_mapping = {0: "low", 1: "medium", 2: "high", 3: "critical"}
    max_risk_val = 0
    for v in verdicts:
        val = risk_mapping.get(v.risk_level, 0)
        if val > max_risk_val:
            max_risk_val = val
    max_risk = rev_risk_mapping[max_risk_val]

    final_verdict = AgentVerdict(
        agent_name="GovernanceOrchestrator",
        verdict="ALLOW",
        confidence=1.0,
        reason="Approved by all security checks",
        risk_level=max_risk
    )
    return {"final_decision": final_verdict, "escalation_needed": False}
