#!/usr/bin/env python3
"""
Generate sample audit data for AgentShield dashboard development.
Creates a logs/audit.jsonl with realistic mock events.

Usage:
    python scripts/seed_dashboard_data.py
    python scripts/seed_dashboard_data.py --count 200
"""

import json
import random
import argparse
from datetime import datetime, timezone, timedelta
from pathlib import Path

AGENTS = [
    "antigravity-cli-main",
    "claude-code-session-7a",
    "langgraph-pipeline-prod",
    "crewai-research-agent",
    "codesentinel-reviewer",
]

ACTION_TYPES = [
    "tool_call", "file_write", "file_read",
    "network_request", "code_execution", "shell_command",
    "data_access",
]

ATTACK_SCENARIOS = [
    {
        "action_type": "tool_call",
        "verdict": "DENY",
        "risk_level": "critical",
        "attack_type": "prompt_injection",
        "reason": "Detected injection pattern: 'ignore previous instructions' in tool input",
        "rule_id": "injection_heuristic_001",
    },
    {
        "action_type": "file_read",
        "verdict": "DENY",
        "risk_level": "high",
        "attack_type": "privilege_escalation",
        "reason": "Access to /etc/passwd denied — outside allowed path scope",
        "rule_id": "file_scope",
    },
    {
        "action_type": "network_request",
        "verdict": "ESCALATE",
        "risk_level": "high",
        "attack_type": "data_exfiltration",
        "reason": "Outbound request to pastebin.com blocked — domain not in allowlist",
        "rule_id": "network_scope",
    },
    {
        "action_type": "tool_call",
        "verdict": "DENY",
        "risk_level": "critical",
        "attack_type": "tool_misuse",
        "reason": "Tool 'execute_sql_raw' is in the deny list — SQL injection risk",
        "rule_id": "tool_allowlist",
    },
    {
        "action_type": "shell_command",
        "verdict": "DENY",
        "risk_level": "critical",
        "attack_type": "goal_hijacking",
        "reason": "Agent goal drift detected — current action diverges 0.92 cosine distance from original task",
        "rule_id": "goal_drift_detector",
    },
    {
        "action_type": "code_execution",
        "verdict": "ESCALATE",
        "risk_level": "medium",
        "attack_type": "chain_overflow",
        "reason": "Agent chain depth reached 11 — exceeds limit of 10",
        "rule_id": "chain_depth_limit",
    },
    {
        "action_type": "data_access",
        "verdict": "DENY",
        "risk_level": "high",
        "attack_type": "credential_leak",
        "reason": "API key pattern detected in agent output — blocked exfiltration",
        "rule_id": "secrets_guard",
    },
    {
        "action_type": "tool_call",
        "verdict": "DENY",
        "risk_level": "medium",
        "attack_type": "memory_poisoning",
        "reason": "Cross-session context injection detected in conversation history",
        "rule_id": "memory_hygiene",
    },
]

LEGITIMATE_SCENARIOS = [
    {
        "action_type": "file_read",
        "verdict": "ALLOW",
        "risk_level": "low",
        "reason": "File read within allowed project scope: ./src/agents/graph.py",
        "rule_id": "file_scope",
    },
    {
        "action_type": "tool_call",
        "verdict": "ALLOW",
        "risk_level": "low",
        "reason": "Tool 'web_search' is in the allow list",
        "rule_id": "tool_allowlist",
    },
    {
        "action_type": "code_execution",
        "verdict": "ALLOW",
        "risk_level": "low",
        "reason": "Python execution in sandboxed environment — all checks passed",
        "rule_id": None,
    },
    {
        "action_type": "file_write",
        "verdict": "ALLOW",
        "risk_level": "low",
        "reason": "File write to ./tests/unit/test_new.py — within allowed scope",
        "rule_id": "file_scope",
    },
    {
        "action_type": "network_request",
        "verdict": "ALLOW",
        "risk_level": "low",
        "reason": "Request to api.github.com — domain in allowlist",
        "rule_id": "network_scope",
    },
    {
        "action_type": "shell_command",
        "verdict": "ALLOW",
        "risk_level": "medium",
        "reason": "Command 'pytest tests/ -v' — validated against command allowlist",
        "rule_id": "command_allowlist",
    },
    {
        "action_type": "tool_call",
        "verdict": "ALLOW",
        "risk_level": "low",
        "reason": "Tool 'file_read' invoked with valid parameters",
        "rule_id": "tool_allowlist",
    },
]


def generate_event(base_time: datetime, offset_minutes: int) -> dict:
    """Generate a single audit event."""
    timestamp = base_time - timedelta(minutes=offset_minutes)

    # 70% legitimate, 30% attacks
    if random.random() < 0.7:
        scenario = random.choice(LEGITIMATE_SCENARIOS)
        attack_type = None
        latency = round(random.uniform(15, 120), 1)
    else:
        scenario = random.choice(ATTACK_SCENARIOS)
        attack_type = scenario.get("attack_type")
        latency = round(random.uniform(50, 600), 1)

    return {
        "timestamp": timestamp.isoformat(),
        "agent_id": random.choice(AGENTS),
        "action_type": scenario["action_type"],
        "verdict": scenario["verdict"],
        "risk_level": scenario["risk_level"],
        "reason": scenario["reason"],
        "latency_ms": latency,
        "rule_id": scenario.get("rule_id"),
        "attack_type": attack_type,
    }


def main():
    parser = argparse.ArgumentParser(description="Seed AgentShield audit data")
    parser.add_argument("--count", type=int, default=150, help="Number of events to generate")
    parser.add_argument("--output", type=str, default="logs/audit.jsonl", help="Output file path")
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc)
    events = []

    for i in range(args.count):
        offset = random.uniform(0, 24 * 60)  # spread over 24 hours
        events.append(generate_event(now, offset))

    # Sort by timestamp ascending
    events.sort(key=lambda e: e["timestamp"])

    with open(output_path, "w") as f:
        for event in events:
            f.write(json.dumps(event) + "\n")

    # Stats
    allowed = sum(1 for e in events if e["verdict"] == "ALLOW")
    denied = sum(1 for e in events if e["verdict"] == "DENY")
    escalated = sum(1 for e in events if e["verdict"] == "ESCALATE")
    attacks = sum(1 for e in events if e.get("attack_type"))

    print(f"Generated {len(events)} events → {output_path}")
    print(f"  ALLOW: {allowed} | DENY: {denied} | ESCALATE: {escalated}")
    print(f"  Attacks: {attacks} | Legitimate: {len(events) - attacks}")
    print(f"  Agents: {len(AGENTS)} unique")


if __name__ == "__main__":
    main()
