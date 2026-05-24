import json
import yaml
import structlog
from typing import Optional
from langchain_core.messages import SystemMessage, HumanMessage
from agentshield.agents.state import GuardianState, AgentVerdict
from agentshield.policies.engine import policy_engine
from agentshield.llm.factory import LLMFactory
from agentshield.llm.prompts import POLICY_GUARD_PROMPT

logger = structlog.get_logger()

async def policy_guard_node(state: GuardianState) -> dict:
    """
    PolicyGuard node.
    First runs deterministic YAML evaluation. If ALLOW or DENY is found, returns immediately.
    If ESCALATE / gray area is flagged, delegates to LLM for contextual analysis.
    """
    logger.info("Running PolicyGuard evaluation")
    
    req = state["request"]
    verdict = policy_engine.evaluate(req)
    
    # Return immediately on definitive ALLOW or DENY
    if verdict.verdict in ("DENY", "ALLOW"):
        logger.info("PolicyGuard: Deterministic evaluation matched", verdict=verdict.verdict, reason=verdict.reason)
        return {"policy_verdict": verdict}
        
    # Gray area: run LLM check
    logger.info("PolicyGuard: Deterministic policy flagged for gray-area/escalation. Running LLM reasoning...")
    
    try:
        # Fetch the configured chat model (default is Ollama)
        model = LLMFactory.get_chat_model()
        
        # Serialize rules for context
        rules_str = yaml.dump(policy_engine.rules, default_flow_style=False)
        
        system_prompt = POLICY_GUARD_PROMPT.format(
            action_type=req.action_type,
            action_detail=json.dumps(req.action_detail),
            agent_id=req.agent_id,
            context=req.context or "No context provided",
            policies=rules_str
        )
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content="Evaluate this action and provide the JSON response.")
        ]
        
        response = await model.ainvoke(messages)
        content = response.content.strip()
        
        llm_verdict = parse_json_verdict(content)
        if llm_verdict:
            verdict = AgentVerdict(
                agent_name="PolicyGuard",
                verdict=llm_verdict.get("verdict", "ESCALATE"),
                confidence=float(llm_verdict.get("confidence", 0.5)),
                reason=llm_verdict.get("reason", "LLM reasoning evaluated the action"),
                risk_level=llm_verdict.get("risk_level", "medium"),
                rule_id=llm_verdict.get("rule_id")
            )
            logger.info("PolicyGuard: LLM evaluation completed", verdict=verdict.verdict, reason=verdict.reason)
            return {"policy_verdict": verdict}
            
    except Exception as e:
        logger.error("PolicyGuard: LLM reasoning failed. Falling back to deterministic escalation", error=str(e))
        
    return {"policy_verdict": verdict}

def parse_json_verdict(text: str) -> Optional[dict]:
    cleaned = text
    if "```json" in cleaned:
        cleaned = cleaned.split("```json")[1].split("```")[0]
    elif "```" in cleaned:
        cleaned = cleaned.split("```")[1].split("```")[0]
    cleaned = cleaned.strip()
    try:
        return json.loads(cleaned)
    except Exception:
        return None
