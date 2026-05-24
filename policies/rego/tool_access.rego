# policies/rego/tool_access.rego
package agentshield.tool_access

default allow = false

# Allow list check
allow {
    input.action_type == "tool_call"
    input.action_detail.tool_name == data.allowed_tools[_]
    not denied_tool
}

denied_tool {
    input.action_detail.tool_name == data.denied_tools[_]
}
