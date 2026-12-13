"""End-to-end checks against the running stack. Exits non-zero on failure.

  python scripts/smoke_and_faults.py                all three checks
  python scripts/smoke_and_faults.py smoke|fallback|kill
"""
import subprocess
import sys
import time

from stack import compose, request, scale

MOCK = "http://localhost:9000"


def submit(n):
    return [request("/triage", {"symptoms": f"fever and cough for {i} days"})["job_id"] for i in range(1, n + 1)]


def wait(ids, timeout=300, on_progress=None):
    done, deadline = {}, time.time() + timeout
    while len(done) < len(ids) and time.time() < deadline:
        for job in ids:
            if job not in done:
                body = request(f"/triage/{job}")
                if body["status"] != "pending":
                    done[job] = body
        if on_progress:
            on_progress(len(done))
        time.sleep(0.3)
    return done


def results(done):
    return [b["result"] for b in done.values() if b["status"] == "done"]


def smoke():
    ok = results(wait(submit(3)))
    assert len(ok) == 3, f"only {len(ok)}/3 completed"
    print("smoke: PASS")


def fallback():
    primary = request("/stats", base=MOCK)["primary"]
    request("/admin/config", {"hang_models": [primary]}, base=MOCK)
    try:
        ok = results(wait(submit(4)))
    finally:
        request("/admin/config", {"hang_models": []}, base=MOCK)
    models = {r["model_used"] for r in ok}
    assert len(ok) == 4 and primary not in models, f"completed {len(ok)}/4 with {models}"
    print(f"fallback: PASS, answered by {models}")


def kill():
    scale(4)
    ids, state = submit(40), {"killed": False}

    def kill_one(count):
        if not state["killed"] and count >= 8:
            out = compose("ps", "-q", "worker", capture_output=True, text=True).stdout.split()
            subprocess.run(["docker", "kill", out[0]], check=True)  # SIGKILL, like a crash
            state["killed"] = True

    ok = results(wait(ids, on_progress=kill_one))
    redelivered = sum(r["redelivered"] for r in ok)
    print(f"kill: completed {len(ok)}/40, redelivered {redelivered}")
    scale(4)
    assert state["killed"] and redelivered >= 1, "no job was redelivered"
    assert len(ok) >= 38, "completion rate below 95%"
    print("kill: PASS")


if __name__ == "__main__":
    checks = {"smoke": smoke, "fallback": fallback, "kill": kill}
    for name in sys.argv[1:] or checks:
        checks[name]()
