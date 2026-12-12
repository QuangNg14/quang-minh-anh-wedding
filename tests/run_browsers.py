"""Run the guest journeys in both browser engines. No live submissions."""
import os
from pathlib import Path
import subprocess
import sys


if __name__ == "__main__":
    failures = []
    for engine in ("chromium", "webkit"):
        env = dict(os.environ, PW_BROWSER=engine)
        if engine == "webkit":
            env.pop("PW_CHANNEL", None)
        print(f"\nPlaywright: {env.get('PW_CHANNEL') or engine}", flush=True)
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "guest_*.py", "-v"],
            cwd=Path(__file__).resolve().parents[1], env=env,
        )
        if result.returncode:
            failures.append(engine)
    if failures:
        sys.exit("Failed Playwright engines: " + ", ".join(failures))
