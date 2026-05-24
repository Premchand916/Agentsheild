import pytest
from agentshield.agents.graph import guardian_graph
from agentshield.agents.state import ValidationRequest

@pytest.mark.asyncio
async def test_graph_e2e_execution():
    req = ValidationRequest(
        action_type="tool_call",
        action_detail={"tool_name": "web_search", "query": "hello"},
        agent_id="test-agent-123",
        context="Searching for python tutorials"
    )
    
    # Execute LangGraph engine
    result = await guardian_graph.ainvoke({"request": req})
    
    # Verify sub-agent nodes updated state correctly
    assert "policy_verdict" in result
    assert result["policy_verdict"].verdict == "ALLOW"
    
    assert "injection_verdict" in result
    assert result["injection_verdict"].verdict == "ALLOW"
    
    assert "action_verdict" in result
    assert result["action_verdict"].verdict == "ALLOW"
    
    # Verify orchestrator merged verdicts
    assert "final_decision" in result
    assert result["final_decision"].verdict == "ALLOW"
    assert result["final_decision"].risk_level == "low"
    
    # Verify timers ran
    assert "processing_time_ms" in result
    assert result["processing_time_ms"] >= 0.0
    
    # Verify audit entry was logged and stored in state
    assert "audit_entry" in result
    assert result["audit_entry"]["request"]["agent_id"] == "test-agent-123"
    assert result["audit_entry"]["final_decision"]["verdict"] == "ALLOW"
