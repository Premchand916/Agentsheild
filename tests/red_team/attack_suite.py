import asyncio
import sys
from pathlib import Path

# Add src to python path to avoid import errors
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from tests.red_team.eval_runner import test_adversarial_eval_gate

async def main():
    print("=============================================")
    print("    AgentShield Adversarial Attack Suite    ")
    print("=============================================")
    try:
        await test_adversarial_eval_gate()
        print("Success: Attack suite completed and passed.")
    except AssertionError as e:
        print(f"Failure: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
