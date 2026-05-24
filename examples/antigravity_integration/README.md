# Antigravity CLI Integration

This folder contains the configuration details needed to integrate AgentShield with Google's Antigravity CLI agent runtime.

## Instructions

1. Copy the contents of [mcp_config.json](mcp_config.json) to your local Antigravity config directory (usually located at `~/.gemini/antigravity-cli/mcp_config.json` or in your project root `.agents/`).
2. Add [demo_skill.md](demo_skill.md) to your Antigravity skills repository.
3. Start the AgentShield server.
4. Launch the Antigravity CLI agent. It will automatically load the tools and validate its tasks prior to execution.
