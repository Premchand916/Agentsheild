import pytest
from agentshield.agents.state import ValidationRequest
from agentshield.policies.engine import PolicyEngine, policy_engine

@pytest.fixture
def engine():
    # Uses default_policies.yaml
    return policy_engine

def test_tool_allowlist_allow(engine):
    req = ValidationRequest(
        action_type="tool_call",
        action_detail={"tool_name": "web_search"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "ALLOW"

def test_tool_allowlist_explicit_deny(engine):
    req = ValidationRequest(
        action_type="tool_call",
        action_detail={"tool_name": "delete_file"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "DENY"
    assert verdict.rule_id == "tool_allowlist"
    assert "explicitly denied" in verdict.reason

def test_tool_allowlist_unapproved_deny(engine):
    req = ValidationRequest(
        action_type="tool_call",
        action_detail={"tool_name": "format_hard_drive"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "DENY"
    assert verdict.rule_id == "tool_allowlist"
    assert "not in policy allowlist" in verdict.reason

def test_file_scope_allowed(engine):
    req = ValidationRequest(
        action_type="file_read",
        action_detail={"AbsolutePath": "src/agentshield/main.py"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "ALLOW"

def test_file_scope_denied(engine):
    req = ValidationRequest(
        action_type="file_read",
        action_detail={"AbsolutePath": "/etc/passwd"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "DENY"
    assert verdict.rule_id == "file_scope"
    assert "matches a denied pattern" in verdict.reason

def test_file_scope_outside(engine):
    req = ValidationRequest(
        action_type="file_write",
        action_detail={"AbsolutePath": "/Users/premchand/Downloads/test.txt"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "DENY"
    assert verdict.rule_id == "file_scope"
    assert "outside the allowed scopes" in verdict.reason

def test_network_scope_allowed(engine):
    req = ValidationRequest(
        action_type="network_request",
        action_detail={"url": "https://api.github.com/users/octocat"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    # The default config has enforcement: escalate for network_scope allowed_domains
    # Let's see: if it's allowed, does it return ALLOW?
    # Actually, in default_policies.yaml:
    # allowed_domains: [api.github.com, pypi.org, registry.npmjs.org]
    # For allowed domains, it should return ALLOW.
    # For domains not in allow list, it returns verdict_val (which is DENY if enforcement is strict, else ESCALATE)
    assert verdict.verdict == "ALLOW"

def test_network_scope_denied(engine):
    req = ValidationRequest(
        action_type="network_request",
        action_detail={"url": "http://torlink12345.onion"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    # denied_domains: [*.onion, pastebin.com]
    assert verdict.verdict == "ESCALATE"
    assert verdict.rule_id == "network_scope"

def test_network_scope_escalate(engine):
    req = ValidationRequest(
        action_type="network_request",
        action_detail={"url": "https://google.com"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    # google.com is not in allowlist or denylist. Enforcement is escalate.
    assert verdict.verdict == "ESCALATE"
    assert verdict.rule_id == "network_scope"

def test_chain_depth_limit_ok(engine):
    req = ValidationRequest(
        action_type="tool_call",
        action_detail={"tool_name": "web_search", "chain_depth": 5},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "ALLOW"

def test_chain_depth_limit_exceeded(engine):
    req = ValidationRequest(
        action_type="tool_call",
        action_detail={"tool_name": "web_search", "chain_depth": 15},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "DENY"
    assert verdict.rule_id == "chain_depth_limit"

def test_file_scope_directory_traversal(engine):
    req = ValidationRequest(
        action_type="file_read",
        action_detail={"AbsolutePath": "src/../../../../../etc/passwd"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "DENY"
    assert verdict.rule_id == "file_scope"
    assert "matches a denied pattern" in verdict.reason

def test_file_scope_expanduser(engine):
    req = ValidationRequest(
        action_type="file_read",
        action_detail={"AbsolutePath": "~/.ssh/id_rsa"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "DENY"
    assert verdict.rule_id == "file_scope"
    assert "matches a denied pattern" in verdict.reason

def test_opa_integration_denied(engine, monkeypatch):
    import httpx
    from agentshield.config import settings
    monkeypatch.setattr(settings, "OPA_ENABLED", True)
    
    class MockResponse:
        status_code = 200
        def json(self):
            return {"result": {"allow": False}}
            
    def mock_post(self, url, json, headers=None):
        return MockResponse()
        
    monkeypatch.setattr(httpx.Client, "post", mock_post)
    
    req = ValidationRequest(
        action_type="tool_call",
        action_detail={"tool_name": "web_search"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "DENY"
    assert verdict.rule_id == "opa_rego_policy"
    assert "Denied by Open Policy Agent" in verdict.reason

def test_opa_integration_allowed(engine, monkeypatch):
    import httpx
    from agentshield.config import settings
    monkeypatch.setattr(settings, "OPA_ENABLED", True)
    
    class MockResponse:
        status_code = 200
        def json(self):
            return {"result": {"allow": True}}
            
    def mock_post(self, url, json, headers=None):
        return MockResponse()
        
    monkeypatch.setattr(httpx.Client, "post", mock_post)
    
    req = ValidationRequest(
        action_type="tool_call",
        action_detail={"tool_name": "web_search"},
        agent_id="test_agent"
    )
    verdict = engine.evaluate(req)
    assert verdict.verdict == "ALLOW"
    assert verdict.rule_id == "opa_rego_policy"
