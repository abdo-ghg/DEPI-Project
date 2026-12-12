"""Unified launcher for FinPulse FinTech CX & Financial Intelligence Platform (FastAPI + Next.js)."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / "frontend"


def main() -> None:
    print("Starting FastAPI backend on http://127.0.0.1:8000 ...")
    api_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.api.app:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(ROOT),
    )
    time.sleep(2)

    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    if shutil.which(npm_cmd) is None:
        print("Warning: npm not found on PATH. Please install Node.js 18+ to run the Next.js frontend.")
        api_proc.wait()
        return

    if not (FRONTEND_DIR / "node_modules").exists():
        print("Installing frontend dependencies (first-time setup)...")
        subprocess.run([npm_cmd, "install"], cwd=str(FRONTEND_DIR), check=True)

    print("Starting Next.js frontend on http://localhost:3000 ...")
    ui_proc = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        cwd=str(FRONTEND_DIR),
    )
    try:
        api_proc.wait()
        ui_proc.wait()
    except KeyboardInterrupt:
        print("\nShutting down services...")
        api_proc.terminate()
        ui_proc.terminate()


if __name__ == "__main__":
    main()
