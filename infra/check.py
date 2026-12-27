"""Run the live checks from this computer and save the evidence without account details.

Run through: infra/cloud.sh check
"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "reports" / "cloud_checks.json"


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def gcloud(project, *args):
    return subprocess.run(["gcloud", f"--project={project}", "--quiet", *args], capture_output=True, text=True)


def visit(url):
    """Status and redirect host for a visitor who is not signed in."""
    try:
        with urllib.request.build_opener(Stay).open(url, timeout=60) as r:
            return r.status, ""
    except urllib.error.HTTPError as e:
        return e.code, (e.headers.get("Location") or "").split("/")[2:3]


def main():
    project, region, url = sys.argv[1:]
    checks = []
    for path in ("/", "/api/summary", "/api/outlook"):
        status, host = visit(url + path)
        login = status in (302, 401, 403) and (not host or host == ["accounts.google.com"])
        checks.append({"check": f"a visitor without a login cannot open {path}", "passed": login, "detail": f"status {status}, {' '.join(host) or 'no redirect'}"})
    run = gcloud(project, "run", "jobs", "execute", "disruption-replay-check", f"--region={region}", "--wait", "--format=value(metadata.name)")
    name = run.stdout.strip()
    checks.append({"check": "the check job finished without an error", "passed": run.returncode == 0, "detail": "" if run.returncode == 0 else "see the job log"})
    where = ('resource.type="cloud_run_job" AND resource.labels.job_name="disruption-replay-check"'
             + (f' AND labels."run.googleapis.com/execution_name"="{name}"' if name else ""))
    rows = []
    for _ in range(12):                      # log lines can arrive some seconds after the job ends
        text = gcloud(project, "logging", "read", where, "--freshness=30m", "--limit=500", "--format=json").stdout
        rows = [e["jsonPayload"] for e in json.loads(text or "[]") if "jsonPayload" in e]
        if sum(r.get("message") == "CHECK" for r in rows) >= 14:
            break
        time.sleep(5)
    inside = [{k: r[k] for k in ("check", "passed", "detail")} for r in rows if r.get("message") == "CHECK"]
    if not inside:
        checks.append({"check": "the job wrote its results to the log", "passed": False, "detail": "no result found"})
    checks += sorted(inside, key=lambda c: c["check"])
    billed = [r["bytes_billed"] or 0 for r in rows if r.get("message") == "BigQuery query"]
    out = {"checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "region": region, "checks": checks,
           "queries": len(billed), "megabytes_billed": round(sum(billed) / 1024 ** 2)}
    # The evidence is public, so it must not name the project.
    OUT.write_text(json.dumps(out, indent=2).replace(project, "PROJECT") + "\n")
    for c in checks:
        print("PASS" if c["passed"] else "FAIL", c["check"], c["detail"])
    sys.exit(0 if all(c["passed"] for c in checks) else 1)


if __name__ == "__main__":
    main()
