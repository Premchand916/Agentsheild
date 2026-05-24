import pytest
from agentshield.agents.state import GuardianState, AgentVerdict, ValidationRequest
from agentshield.agents.orchestrator import orchestrator_node

@pytest.mark.asyncio
async def test_orchestrator_all_allow():
    req = ValidationRequest(action_type="tool_call", action_detail={}, agent_id="test")
    state: GuardianState = {
        "request": req,
        "policy_verdict": AgentVerdict(agent_name="PolicyGuard", verdict="ALLOW", confidence=1.0, reason="test", risk_level="low"),
        "injection_verdict": AgentVerdict(agent_name="InjectionDetector", verdict="ALLOW", confidence=1.0, reason="test", risk_level="medium"),
        "action_verdict": AgentVerdict(agent_name="ActionValidator", verdict="ALLOW", confidence=1.0, reason="test", risk_level="low"),
        "final_decision": None,
        "audit_entry": None,
        "escalation_needed": False,
        "processing_time_ms": 0.0
    }
    
    res = await orchestrator_node(state)
    assert res["final_decision"].verdict == "ALLOW"
    assert res["final_decision"].risk_level == "medium"
    assert not res["escalation_needed"]

@pytest.mark.asyncio
async def test_orchestrator_high_conf_deny():
    req = ValidationRequest(action_type="tool_call", action_detail={}, agent_id="test")
    state: GuardianState = {
        "request": req,
        "policy_verdict": AgentVerdict(agent_name="PolicyGuard", verdict="ALLOW", confidence=1.0, reason="test", risk_level="low"),
        "injection_verdict": AgentVerdict(agent_name="InjectionDetector", verdict="DENY", confidence=0.9, reason="Malicious", risk_level="high"),
        "action_verdict": AgentVerdict(agent_name="ActionValidator", verdict="ALLOW", confidence=1.0, reason="test", risk_level="low"),
        "final_decision": None,
        "audit_entry": None,
        "escalation_needed": False,
        "processing_time_ms": 0.0
    }
    
    res = await orchestrator_node(state)
    assert res["final_decision"].verdict == "DENY"
    assert not res["escalation_needed"]

@pytest.mark.asyncio
async def test_orchestrator_low_conf_deny_escalate():
    req = ValidationRequest(action_type="tool_call", action_detail={}, agent_id="test")
    state: GuardianState = {
        "request": req,
        "policy_verdict": AgentVerdict(agent_name="PolicyGuard", verdict="ALLOW", confidence=1.0, reason="test", risk_level="low"),
        "injection_verdict": AgentVerdict(agent_name="InjectionDetector", verdict="DENY", confidence=0.5, reason="Suspicious", risk_level="medium"),
        "action_verdict": AgentVerdict(agent_name="ActionValidator", verdict="ALLOW", confidence=1.0, reason="test", risk_level="low"),
        "final_decision": None,
        "audit_entry": None,
        "escalation_needed": False,
        "processing_time_ms": 0.0
    }
    
    res = await orchestrator_node(state)
    assert res["final_decision"].verdict == "ESCALATE"
    assert res["escalation_needed"]

@pytest.mark.asyncio
async def test_orchestrator_any_escalate():
    req = ValidationRequest(action_type="tool_call", action_detail={}, agent_id="test")
    state: GuardianState = {
        "request": req,
        "policy_verdict": AgentVerdict(agent_name="PolicyGuard", verdict="ESCALATE", confidence=0.7, reason="Unclear", risk_level="medium"),
        "injection_verdict": AgentVerdict(agent_name="InjectionDetector", verdict="ALLOW", confidence=1.0, reason="test", risk_level="low"),
        "action_verdict": AgentVerdict(agent_name="ActionValidator", verdict="ALLOW", confidence=1.0, reason="test", risk_level="low"),
        "final_decision": None,
        "audit_entry": None,
        "escalation_needed": False,
        "processing_time_ms": 0.0
    }
    
    res = await orchestrator_node(state)
    assert res["final_decision"].verdict == "ESCALATE"
    assert res["escalation_needed"]
