# AgentShield Demo Video Storyboard & Script

This document details two methods for creating a demonstration and promotional video explaining the runtime protection flow of AgentShield:
1. **Option 1**: A cinematic AI video generator prompt (e.g. for Runway Gen-2, Sora, or Luma Dream Machine).
2. **Option 3**: A structured screen-recording storyboard and voiceover script to demo the real codebase.

---

## 🎬 Option 1: AI Video Generator Prompt

Copy and paste the following prompt into an AI video generator to create a high-concept visualization of AgentShield:

> **AI Prompt**: *A sleek, high-tech, cinematic 3D motion graphics animation of an AI security system. Start with a glowing digital avatar (representing an AI Agent) attempting to run a script. A transparent cybernetic shield (AgentShield) materializes in front of it. Glowing streams of data (API requests, file reads, and shell commands) flow from the Agent, hitting the shield. The shield scans the data packets, displaying holographic security terms: "PolicyGuard", "Injection Scan", "Action Validator". Safe packets turn green and pass through, while a malicious injection packet glows red and gets bounced back with a "DENY" alert. The camera pans out to show a futuristic dark-themed SOC Dashboard screen populated with real-time cybersecurity charts, a glowing radar mesh mapping threats, and a live alert feed ticking. Sleek neon cyberpunk aesthetic, dark mode, Unreal Engine 5 render style, smooth camera glide, 4k.*

### Cinematic Intro Keyframe Concept:
![Cinematic AgentShield Intro](/Users/premchand/.gemini/antigravity/brain/f1c0b106-2926-4a5d-8838-b67436d80e1b/agentshield_intro_keyframe_1779616297439.png)

---

## 📹 Option 2: Script & Storyboard for a Demo Video

Use this screen-recording script to record and present the live AgentShield system.

### Scene 1: Introduction (Duration: ~15s)
* **Visual**: Show the AgentShield Web Dashboard Overview page running in dark mode. The aggregate numbers (Total Actions Checked, Allowed, Blocked, Avg Latency) are visible, and the timeline logs are updating.
* **Voiceover**: *"Welcome to AgentShield—the open-source runtime guardian for autonomous AI agents. Let's look at how it governs runtime actions in real-time."*

### Scene 2: How Actions are Guarded (Duration: ~30s)
* **Visual**: Split screen. On the left, show a terminal running an AI agent (like Claude Code or Antigravity CLI). On the right, show the policy file `policies/default_policies.yaml` specifying that `/etc/passwd` is a denied path under the `file_scope` rule.
* **Action**: In the terminal, the agent attempts to read the restricted file `/etc/passwd`. The agent's MCP connection intercepts this action and queries AgentShield.
* **Voiceover**: *"When an AI agent plans an action, such as reading a file or making a network request, it first sends a validation request to the AgentShield MCP server."*

### Scene 3: The Guardian Engine Evaluation (Duration: ~30s)
* **Visual**: Zoom in on the console logs of the running FastAPI server where we see the evaluation nodes outputting a warning and immediate block:
  ```json
  {"verdict": "DENY", "reason": "Path '/etc/passwd' matches a denied pattern", "rule_id": "file_scope"}
  ```
* **Voiceover**: *"Within milliseconds, AgentShield's Guardian Engine runs the action through PolicyGuard, the Heuristic Injection Detector, and the Action Validator. If the action violates policy, AgentShield returns a DENY verdict and halts execution immediately."*

### Block Alert Screen Concept:
![AgentShield Deny Alert](/Users/premchand/.gemini/antigravity/brain/f1c0b106-2926-4a5d-8838-b67436d80e1b/agentshield_alert_keyframe_1779616320391.png)

### Scene 4: Real-time Governance Telemetry (Duration: ~35s)
* **Visual**: Navigate to the Live Events and Threat Intel tabs on the Web Dashboard. Show the denied file read event listed at the top, and demonstrate the radar chart mapping the threat to ASI03 (Privilege & Access Overreach).
* **Voiceover**: *"All evaluations are logged to an audit trail. The Sentinel Web Dashboard visualizes these threats instantly, mapping them directly to the OWASP Agentic Top 10 matrix so security teams have complete visibility into agent behavior."*
