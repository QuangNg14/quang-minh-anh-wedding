"""Run the guest journeys across browser engines. No live submissions."""
import os
from getpass import getpass
from pathlib import Path
import subprocess
import sys


if __name__ == "__main__":
    if not os.environ.get("WEDDING_PASSWORD"):
        os.environ["WEDDING_PASSWORD"] = getpass("Wedding password for local browser tests: ")
    failures = []
    for engine in ("chromium", "webkit", "firefox"):
        env = dict(os.environ, PW_BROWSER=engine)
        if engine != "chromium":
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
