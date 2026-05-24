# Policy Authoring Guide

AgentShield uses a yaml-based policy structure to define capabilities boundaries for agents.

## Schema Reference

Policies are located in `policies/default_policies.yaml`. A policy document has the following structure:

```yaml
version: "1.0"
name: "Policy Name"
description: "Brief summary of policies"
rules:
  - id: "unique_rule_id"
    description: "Detailed summary of enforcement target"
    condition:
      action_type: "tool_call" # or list ["file_read", "file_write"]
    enforcement: "strict"      # "strict" (DENY immediately) or "escalate"
    allow_list:
      - "approved_tool"
    deny_list:
      - "restricted_tool"
```

## Adding Custom Rules

You can add custom rules directly using the **Visual Policy Manager** tab on the Streamlit dashboard or by modifying the `default_policies.yaml` file in the `policies/` directory. The MCP server reload is automatic if running in development mode.
