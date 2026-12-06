"""Convenience launcher for the FinTech CX & Market Intelligence MVP (Backend + Streamlit UI)."""

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    print("Starting FastAPI backend on http://127.0.0.1:8000 ...")
    api_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.api.app:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(ROOT),
    )
    time.sleep(2)
    print("Starting Streamlit UI on http://127.0.0.1:8501 ...")
    ui_proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "src/frontend/app.py", "--server.port", "8501"],
        cwd=str(ROOT),
    )
    try:
        api_proc.wait()
        ui_proc.wait()
    except KeyboardInterrupt:
        print("\nShutting down MVP services...")
        api_proc.terminate()
        ui_proc.terminate()


if __name__ == "__main__":
    main()
