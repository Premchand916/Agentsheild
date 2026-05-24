# API Reference

AgentShield exposes tools for validation, reporting, and search over the MCP protocol.

## MCP Tools

### `validate_action`
Validates a proposed action prior to execution.
- **Parameters**:
  - `action_type`: Category string (`tool_call`, `file_write`, `file_read`, etc.)
  - `action_detail`: Object containing parameters (arguments, path, URL, etc.)
  - `agent_id`: String identifying the caller agent.
  - `context`: (Optional) Original task context.

### `report_observation`
Logs a read or received payload.
- **Parameters**:
  - `content`: String representation of findings.
  - `source`: Category (`user_input`, `tool_output`, etc.)
  - `agent_id`: Caller agent ID.

### `request_escalation`
Escalates a decision to a human-in-the-loop.
- **Parameters**:
  - `reason`: String explanation.
  - `risk_level`: String (`low`, `medium`, `high`, `critical`)
  - `agent_id`: Caller agent ID.
