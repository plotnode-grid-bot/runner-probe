#!/usr/bin/env python3
"""Peak concurrent jobs in a workflow run, from its published job timings.

    python3 scripts/peak_concurrency.py <run id> [--repo OWNER/NAME] [--prefix NAME]

Reads the run's jobs through `gh`, sweeps their start and finish times, and
reports the largest number that overlapped. A job that never started is
counted as queued, not as running.

This is how the concurrency numbers in docs/HANDOFF.md were measured. It works
on any past run, including runs in another repository, because job timings are
public for a public repository. Use --prefix to count one job of a matrix (for
example `generate`) and ignore the plan, evaluate and publish jobs around it.
"""
import argparse
import json
import subprocess
import sys


def jobs_of(run_id, repo=None, prefix=""):
    cmd = ["gh", "run", "view", str(run_id), "--json", "jobs"]
    if repo:
        cmd += ["-R", repo]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit(f"gh failed: {out.stderr.strip()[:300]}")
    rows = json.loads(out.stdout).get("jobs") or []
    return [j for j in rows if j.get("name", "").startswith(prefix)]


def ran(job):
    """True when the job really held a runner.

    A cancelled run is the reason this is not just a startedAt check: GitHub
    stamps startedAt and completedAt on jobs that only ever sat in the queue,
    so a cancelled 39-job run looks like 39 jobs that overlapped. A job that
    never got a runner has no steps, which is the discriminator used here.
    """
    if not job.get("startedAt"):
        return False
    if job.get("status") == "queued":
        return False
    return bool(job.get("steps"))


def peak(rows):
    """(peak, started, queued). An unfinished job is treated as still running."""
    events, started, queued = [], 0, 0
    for j in rows:
        begin, end = j.get("startedAt"), j.get("completedAt")
        if not ran(j):
            queued += 1
            continue
        started += 1
        events.append((begin, 1))
        # A running job has no finish time yet: let it run to the end of the sweep.
        events.append((end or "9999-12-31T23:59:59Z", -1))
    events.sort()
    now = top = 0
    for _, delta in events:
        now += delta
        top = max(top, now)
    return top, started, queued


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run_id")
    ap.add_argument("--repo", default=None, help="OWNER/NAME, default the current repository")
    ap.add_argument("--prefix", default="", help="only count jobs whose name starts with this")
    args = ap.parse_args(argv)
    rows = jobs_of(args.run_id, args.repo, args.prefix)
    if not rows:
        raise SystemExit("no matching jobs")
    top, started, queued = peak(rows)
    print(json.dumps({"run_id": str(args.run_id), "jobs_matched": len(rows), "jobs_started": started,
                      "jobs_never_started": queued, "peak_concurrent": top}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
