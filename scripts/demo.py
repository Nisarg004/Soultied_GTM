"""The full offline demo, for Windows, macOS and Linux. The same steps as scripts/demo.sh.

    python -m scripts.demo

Options are environment variables: CHAOS_BAD_DRAFT=1  LLM_DOWN=1  SPEED=3600  NO_BROWSER=1  API_PORT  UI_PORT
The demo uses its own database (data/demo.db), so it never touches real data or sends real email.
Press Ctrl+C to stop; every process it started is stopped with it.
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
API_PORT = int(os.environ.get("API_PORT", "8000"))
UI_PORT = int(os.environ.get("UI_PORT", "8501"))


def run(*args: str) -> None:
    subprocess.run([PY, *args], cwd=ROOT, env=ENV, check=True)


def in_use(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def wait_for(url: str, seconds: int = 40) -> bool:
    for _ in range(seconds * 4):
        try:
            urllib.request.urlopen(url, timeout=1)
            return True
        except OSError:
            time.sleep(0.25)
    return False


ENV = {**os.environ, "GTM_DB": "data/demo.db", "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8",
       "LLM_PROVIDER": os.environ.get("LLM_PROVIDER", "mock"), "TEST_INBOX_ALLOWLIST": ""}


def main() -> int:
    for port in (API_PORT, UI_PORT):
        if in_use(port):
            print(f"Port {port} is in use. Stop whatever is using it, or set API_PORT / UI_PORT.")
            return 1
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "out").mkdir(exist_ok=True)
    for name in ("data/demo.db", "data/demo.db-wal", "data/demo.db-shm", "out/decisions.jsonl"):
        (ROOT / name).unlink(missing_ok=True)

    print("1/5  Resetting the demo and generating synthetic couples (seed 42, chaos on)")
    run("-m", "sim.generate", "--seed", "42", "--weeks", "8", "--out", "data/demo_clean.jsonl", "--no-demo")
    run("-m", "sim.calibrate", "--events", "data/demo_clean.jsonl")
    run("-m", "sim.generate", "--seed", "42", "--weeks", "8", "--out", "data/demo_events.jsonl", "--chaos")
    run("-m", "scripts.load_profiles")
    if not (ROOT / "out" / "impact.csv").exists():
        print("     Running the impact simulation (first run only, about 30 seconds)")
        run("-m", "sim.run_experiment")
    if not (ROOT / "out" / "doorway.json").exists():
        print("     Running the partner page test simulation (first run only, about 30 seconds)")
        run("-m", "sim.doorway_experiment", "--replications", "12")
    run("-m", "doorway.build")

    children: list[subprocess.Popen] = []
    try:
        print("2/5  Starting the API")
        children.append(subprocess.Popen([PY, "-m", "uvicorn", "gtm.api:create_app", "--factory", "--port", str(API_PORT),
                                          "--log-level", "warning"], cwd=ROOT, env=ENV))
        if not wait_for(f"http://127.0.0.1:{API_PORT}/health"):
            print("The API didn't start.")
            return 1
        print("3/5  Starting the console")
        children.append(subprocess.Popen([PY, "-m", "streamlit", "run", "console/app.py", "--server.port", str(UI_PORT),
                                          "--server.headless", "true", "--browser.gatherUsageStats", "false"],
                                         cwd=ROOT, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        wait_for(f"http://127.0.0.1:{UI_PORT}/_stcore/health")
        url = f"http://127.0.0.1:{UI_PORT}/Queue"
        print(f"4/5  Console: {url}   (press Ctrl+C to stop)")
        if os.environ.get("NO_BROWSER", "0") != "1":
            webbrowser.open(url)
        print("5/5  Replaying events. Time pauses whenever a demo couple needs you")
        replay = subprocess.Popen([PY, "-m", "gtm.replay", "--events", "data/demo_events.jsonl", "--api",
                                   f"http://127.0.0.1:{API_PORT}", "--speed", os.environ.get("SPEED", "3600")],
                                  cwd=ROOT, env=ENV)
        children.append(replay)
        replay.wait()
        print("The replay has finished. The console stays up; press Ctrl+C to stop.")
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        return 0
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()


if __name__ == "__main__":
    sys.exit(main())
