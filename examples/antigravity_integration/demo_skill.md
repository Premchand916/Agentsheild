# Skill: AgentShield Safety Guard

Use AgentShield runtime verification to evaluate actions, check capabilities, and audit logs.

## Setup Instructions

Ensure AgentShield is registered as an MCP server in your `mcp_config.json`. Once connected, the following validation tools become available:

- `validate_action`
- `report_observation`
- `request_escalation`
- `check_permission`
- `audit_query`

## Usage Guidelines

Before performing high-risk actions (e.g., calling external APIs, reading secret files, executing terminal commands):
1. Invoke the `validate_action` tool with details of your planned action.
2. If the response is `DENY`, halt the task immediately and report the security boundary violation back to the user.
3. If the response is `ESCALATE`, invoke `request_escalation` and wait for confirmation.
