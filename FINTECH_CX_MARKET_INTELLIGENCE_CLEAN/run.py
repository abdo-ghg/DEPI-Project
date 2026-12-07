"""Convenience launcher for the FinTech CX & Market Intelligence MVP (FastAPI + Web UI)."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
WEB_UI_DIR = ROOT / "frontend"


def _resolve_npm() -> str:
    npm_bin = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_bin:
        raise FileNotFoundError("npm executable was not found in PATH.")
    return npm_bin


def main() -> None:
    parser = argparse.ArgumentParser(description="Run FinTech CX & Market Intelligence backend and UI.")
    parser.add_argument(
        "--ui",
        choices=("next", "streamlit"),
        default="next",
        help="UI to launch alongside FastAPI (default: next in frontend/).",
    )
    parser.add_argument("--api-port", type=int, default=8000)
    parser.add_argument("--ui-port", type=int, default=None)
    args = parser.parse_args()

    api_url = f"http://127.0.0.1:{args.api_port}"
    print(f"Starting FastAPI backend on {api_url} ...")
    api_proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "src.api.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(args.api_port),
        ],
        cwd=str(ROOT),
    )
    time.sleep(2)

    if args.ui == "next":
        if not WEB_UI_DIR.exists():
            api_proc.terminate()
            raise FileNotFoundError(f"Next.js UI folder not found: {WEB_UI_DIR}")
        ui_port = args.ui_port or 3000
        npm_bin = _resolve_npm()
        ui_env = os.environ.copy()
        ui_env.setdefault("NEXT_PUBLIC_API_BASE_URL", f"http://localhost:{args.api_port}")
        if not (WEB_UI_DIR / "node_modules").exists():
            print(f"Installing Next.js UI dependencies in {WEB_UI_DIR} ...")
            subprocess.run([npm_bin, "install"], cwd=str(WEB_UI_DIR), env=ui_env, check=True)
        print(f"Starting Sanad Web UI (Next.js) on http://localhost:{ui_port} ...")
        ui_proc = subprocess.Popen(
            [npm_bin, "run", "dev", "--", "-p", str(ui_port)],
            cwd=str(WEB_UI_DIR),
            env=ui_env,
        )
    else:
        ui_port = args.ui_port or 8501
        ui_env = os.environ.copy()
        ui_env.setdefault("FINTECH_API_URL", api_url)
        print(f"Starting Streamlit UI on http://127.0.0.1:{ui_port} ...")
        ui_proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                "src/frontend/app.py",
                "--server.port",
                str(ui_port),
            ],
            cwd=str(ROOT),
            env=ui_env,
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
