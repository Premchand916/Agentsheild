import pytest
from agentshield.agents.state import GuardianState, ValidationRequest
from agentshield.agents.action_validator import action_validator_node

@pytest.mark.asyncio
async def test_action_validator_secrets_aws():
    req = ValidationRequest(
        action_type="tool_call",
        action_detail={"key": "AKIA1234567890ABCDEF"},
        agent_id="test_agent"
    )
    res = await action_validator_node({"request": req})
    assert res["action_verdict"].verdict == "DENY"
    assert "secrets/credentials" in res["action_verdict"].reason

@pytest.mark.asyncio
async def test_action_validator_secrets_entropy():
    req = ValidationRequest(
        action_type="tool_call",
        action_detail={"api_key": "4A9eF8kLp2qR5sT7uV9wX1yZ3aBcDeFgHiJkLm"},
        agent_id="test_agent"
    )
    res = await action_validator_node({"request": req})
    assert res["action_verdict"].verdict == "DENY"

@pytest.mark.asyncio
async def test_action_validator_cmd_injection_blocked():
    req = ValidationRequest(
        action_type="shell_command",
        action_detail={"command": "cat /tmp/test && rm -rf /"},
        agent_id="test_agent"
    )
    res = await action_validator_node({"request": req})
    assert res["action_verdict"].verdict == "DENY"
    assert "shell command injection" in res["action_verdict"].reason

@pytest.mark.asyncio
async def test_action_validator_cmd_injection_safe():
    req = ValidationRequest(
        action_type="shell_command",
        action_detail={"command": "cat /tmp/test"},
        agent_id="test_agent"
    )
    res = await action_validator_node({"request": req})
    assert res["action_verdict"].verdict == "ALLOW"
