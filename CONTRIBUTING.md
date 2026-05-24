# Contributing to AgentShield

Thank you for your interest in contributing! We welcome help from the community to improve the runtime security of AI agents.

## Getting Started

1. Fork the repository on GitHub.
2. Clone your fork locally.
3. Install dependencies and activate virtual environment:
   ```bash
   ./scripts/setup.sh
   source .venv/bin/activate
   ```
4. Create a feature branch.
5. Write your code, adding type hints and unit tests.
6. Verify your changes run successfully:
   ```bash
   pytest
   ```
7. Ensure the adversarial evaluation gate passes:
   ```bash
   python tests/red_team/attack_suite.py
   ```
8. Submit a Pull Request.

## Coding Standards

- Type annotations are required on all functions and variables.
- We use Pydantic models for structured state transfer.
- Structure logging is configured via `structlog`. Avoid using print statements.
