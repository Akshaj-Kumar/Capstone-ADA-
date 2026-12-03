"""CourierIQ Website Entrypoint (launches the FastAPI + HTML/CSS/JS web server)."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys


def _ensure_venv_if_needed() -> None:
    """Re-launch using the local .venv interpreter if dependencies are not installed globally."""
    try:
        import uvicorn  # noqa: F401
        return
    except ModuleNotFoundError:
        project_dir = Path(__file__).resolve().parent
        candidates = [
            project_dir / ".venv" / "Scripts" / "python.exe",
            project_dir / ".venv" / "bin" / "python",
        ]
        for venv_python in candidates:
            if venv_python.is_file() and Path(sys.executable).resolve() != venv_python.resolve():
                raise SystemExit(subprocess.call([str(venv_python), str(Path(__file__).resolve()), *sys.argv[1:]], env=os.environ.copy()))
        raise


def main() -> None:
    _ensure_venv_if_needed()
    import uvicorn

    parser = argparse.ArgumentParser(description="Launch the CourierIQ Web Application")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    args = parser.parse_args()

    uvicorn.run("server:app", host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
