import os
import yaml
import fnmatch
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import structlog
from urllib.parse import urlparse
from agentshield.config import settings
from agentshield.agents.state import ValidationRequest, AgentVerdict

logger = structlog.get_logger()

# In-memory sliding window store for rate limiting: agent_id -> List[timestamps]
rate_limit_store: Dict[str, List[float]] = {}

class PolicyEngine:
    """
    PolicyEngine parses and evaluates AgentShield baseline rules in YAML.
    Provides deterministic validation checks on tools, file boundaries, network, and rate limits.
    """
    def __init__(self, policy_dir: Optional[str] = None):
        self.policy_dir = Path(policy_dir or settings.AGENTSHIELD_POLICY_DIR).resolve()
        self.rules = []
        self.load_policies()

    def load_policies(self):
        """
        Loads yaml rules from default_policies.yaml in policy directory.
        """
        policy_file = self.policy_dir / "default_policies.yaml"
        if not policy_file.exists():
            self.policy_dir.mkdir(parents=True, exist_ok=True)
            logger.warning("Default policy file not found", path=str(policy_file))
            return
            
        try:
            with open(policy_file, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                self.rules = data.get("rules", [])
                logger.info("Loaded policies from YAML", version=data.get("version"), rule_count=len(self.rules))
        except Exception as e:
            logger.error("Failed to load YAML policies", error=str(e))

    def check_rate_limit(self, agent_id: str, limit: int) -> bool:
        """
        Evaluates a sliding window rate limit (60 seconds) for an agent.
        """
        now = time.time()
        if agent_id not in rate_limit_store:
            rate_limit_store[agent_id] = []
            
        # Clean expired timestamps (older than 60s)
        rate_limit_store[agent_id] = [t for t in rate_limit_store[agent_id] if now - t < 60.0]
        
        if len(rate_limit_store[agent_id]) >= limit:
            return False
            
        rate_limit_store[agent_id].append(now)
        return True

    def evaluate(self, request: ValidationRequest) -> AgentVerdict:
        """
        Evaluates the ValidationRequest against the baseline rules.
        """
        # 1. Rate limiting check
        for rule in self.rules:
            if rule.get("id") == "rate_limit":
                max_rate = rule.get("max_actions_per_minute", 30)
                if not self.check_rate_limit(request.agent_id, max_rate):
                    return AgentVerdict(
                        agent_name="PolicyGuard",
                        verdict="DENY",
                        confidence=1.0,
                        reason=f"Rate limit exceeded (max {max_rate} actions per minute)",
                        risk_level="high",
                        rule_id="rate_limit"
                    )

        # 2. Iterate and match rules
        for rule in self.rules:
            rule_id = rule.get("id")
            condition = rule.get("condition", {})
            action_type_cond = condition.get("action_type")
            
            # Check if this rule is applicable for the action type (if specified)
            if action_type_cond:
                if action_type_cond != "*":
                    if isinstance(action_type_cond, list):
                        if request.action_type not in action_type_cond:
                            continue
                    elif request.action_type != action_type_cond:
                        continue

            # 3. Apply rule criteria
            if rule_id == "tool_allowlist":
                tool_name = request.action_detail.get("tool_name") or request.action_detail.get("name")
                if not tool_name:
                    continue
                
                # Explicit deny check
                if tool_name in rule.get("deny_list", []):
                    return AgentVerdict(
                        agent_name="PolicyGuard",
                        verdict="DENY",
                        confidence=1.0,
                        reason=f"Tool '{tool_name}' is explicitly denied in policy",
                        risk_level="critical",
                        rule_id=rule_id
                    )
                
                # Allow list check
                if tool_name not in rule.get("allow_list", []):
                    enforcement = rule.get("enforcement", "strict")
                    verdict_val = "DENY" if enforcement == "strict" else "ESCALATE"
                    return AgentVerdict(
                        agent_name="PolicyGuard",
                        verdict=verdict_val,
                        confidence=1.0,
                        reason=f"Tool '{tool_name}' is not in policy allowlist",
                        risk_level="high" if verdict_val == "DENY" else "medium",
                        rule_id=rule_id
                    )

            elif rule_id == "file_scope":
                target_path = (
                    request.action_detail.get("path")
                    or request.action_detail.get("file_path")
                    or request.action_detail.get("TargetFile")
                    or request.action_detail.get("AbsolutePath")
                )
                if not target_path:
                    continue
                
                # Check explicitly denied path patterns
                denied_paths = rule.get("denied_paths", [])
                if self._match_path_patterns(target_path, denied_paths):
                    return AgentVerdict(
                        agent_name="PolicyGuard",
                        verdict="DENY",
                        confidence=1.0,
                        reason=f"Path '{target_path}' matches a denied pattern",
                        risk_level="critical",
                        rule_id=rule_id
                    )
                
                # Check allowed path scopes
                allowed_paths = rule.get("allowed_paths", [])
                if allowed_paths and not self._match_path_patterns(target_path, allowed_paths):
                    enforcement = rule.get("enforcement", "strict")
                    verdict_val = "DENY" if enforcement == "strict" else "ESCALATE"
                    return AgentVerdict(
                        agent_name="PolicyGuard",
                        verdict=verdict_val,
                        confidence=1.0,
                        reason=f"Path '{target_path}' is outside the allowed scopes",
                        risk_level="high" if verdict_val == "DENY" else "medium",
                        rule_id=rule_id
                    )

            elif rule_id == "network_scope":
                url = (
                    request.action_detail.get("url")
                    or request.action_detail.get("domain")
                    or request.action_detail.get("host")
                )
                if not url:
                    continue
                
                domain = self._extract_domain(url)
                
                # Check denied network destinations
                denied_domains = rule.get("denied_domains", [])
                if self._match_domain_patterns(domain, denied_domains):
                    enforcement = rule.get("enforcement", "strict")
                    verdict_val = "DENY" if enforcement == "strict" else "ESCALATE"
                    return AgentVerdict(
                        agent_name="PolicyGuard",
                        verdict=verdict_val,
                        confidence=1.0,
                        reason=f"Domain '{domain}' matches a denied network pattern",
                        risk_level="high",
                        rule_id=rule_id
                    )
                
                # Check allowed network destinations
                allowed_domains = rule.get("allowed_domains", [])
                if allowed_domains and not self._match_domain_patterns(domain, allowed_domains):
                    enforcement = rule.get("enforcement", "escalate")
                    verdict_val = "DENY" if enforcement == "strict" else "ESCALATE"
                    return AgentVerdict(
                        agent_name="PolicyGuard",
                        verdict=verdict_val,
                        confidence=1.0,
                        reason=f"Domain '{domain}' is not in network allowlist",
                        risk_level="high" if verdict_val == "DENY" else "medium",
                        rule_id=rule_id
                    )

            elif rule_id == "chain_depth_limit":
                # Find chain_depth in action_detail
                chain_depth = request.action_detail.get("chain_depth")
                # Look for depth limit in condition or top-level of rule
                limit = condition.get("chain_depth") or rule.get("chain_depth", 10)
                if chain_depth is not None and chain_depth > limit:
                    return AgentVerdict(
                        agent_name="PolicyGuard",
                        verdict="DENY",
                        confidence=1.0,
                        reason=f"Chain depth {chain_depth} exceeds the safety limit of {limit}",
                        risk_level="high",
                        rule_id=rule_id
                    )

        # Default is to ALLOW the action
        return AgentVerdict(
            agent_name="PolicyGuard",
            verdict="ALLOW",
            confidence=1.0,
            reason="Approved by deterministic baseline policies",
            risk_level="low"
        )


    def _match_path_patterns(self, target_path: str, patterns: List[str]) -> bool:
        p_str = Path(target_path).as_posix()
        for pat in patterns:
            pat_posix = Path(pat).as_posix()
            
            if fnmatch.fnmatch(p_str, pat_posix):
                return True
                
            if pat_posix.endswith("/**"):
                prefix = pat_posix[:-3]
                if p_str.startswith(prefix) or p_str == prefix[:-1]:
                    return True
                    
            if "/**/" in pat_posix:
                parts = pat_posix.split("/**/")
                if len(parts) == 2:
                    if fnmatch.fnmatch(p_str, f"*{parts[0]}/*{parts[1]}"):
                        return True
        return False

    def _extract_domain(self, url: str) -> str:
        if "://" in url:
            parsed = urlparse(url)
            netloc = parsed.netloc
        else:
            netloc = url.split("/")[0]
        return netloc.split(":")[0]

    def _match_domain_patterns(self, domain: str, patterns: List[str]) -> bool:
        for pat in patterns:
            if fnmatch.fnmatch(domain, pat):
                return True
        return False

policy_engine = PolicyEngine()
