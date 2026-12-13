"""Small helpers for driving Docker Compose from the host (standard library only)."""
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = os.getenv("HOST_API_URL", "http://localhost:8080")

# So files written to ./results belong to you on Linux.
if hasattr(os, "getuid"):
    os.environ.setdefault("HOST_UID", str(os.getuid()))
    os.environ.setdefault("HOST_GID", str(os.getgid()))


def compose(*args, **kwargs):
    return subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True, **kwargs)


def tools(*args):
    """Run a Python module inside the Compose network."""
    compose("--profile", "tools", "run", "--rm", "--no-deps", "tools", "python", "-m", *args)


def request(path, body=None, base=API):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as reply:
        return json.load(reply)


def scale(workers: int):
    compose("up", "-d", "--wait", "--no-recreate", "--scale", f"worker={workers}")
    for _ in range(30):
        try:
            if request("/workers")["count"] == workers:
                return
        except OSError:
            pass
        time.sleep(2)
    raise SystemExit(f"did not reach {workers} workers")
