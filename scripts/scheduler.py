"""Run the site's timetable from inside one long GitHub Actions job, because GitHub's own cron schedule is
unreliable (it can skip runs for hours). The job dispatches the other workflows on time, then restarts itself.

  update.yml    every 30 minutes
  monitor.yml   every 2 hours
  briefing.yml  once a day at 11:41 UTC (6:41 AM Eastern), unless it already ran today
"""
import json
import subprocess
import sys
import time
from datetime import datetime, timezone

REPO = "elvisteg/carebrief"
RUN_FOR = 5 * 3600 + 40 * 60  # GitHub stops a job at 6 hours
BRIEFING_UTC = (11, 41)


def gh(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode:
        print("  gh error:", (r.stderr or r.stdout).strip()[:200], flush=True)
    return r


def dispatch(workflow):
    r = gh("api", "-X", "POST", f"repos/{REPO}/actions/workflows/{workflow}/dispatches", "-f", "ref=main")
    print(f"{datetime.now(timezone.utc):%H:%M} dispatched {workflow}" + ("" if r.returncode == 0 else " (failed)"), flush=True)


def briefing_ran_today(now):
    day = now.strftime("%Y-%m-%d")
    r = gh("api", f"repos/{REPO}/actions/workflows/briefing.yml/runs?per_page=10&created=>={day}T{BRIEFING_UTC[0]:02d}:00:00Z", "-q",
           "[.workflow_runs[] | select(.conclusion != \"failure\")] | length")
    try:
        return int(r.stdout.strip() or 0) > 0
    except ValueError:
        return True  # if unsure, do not send twice


def main():
    start = time.time()
    next_update = next_monitor = start
    while time.time() - start < RUN_FOR:
        now = datetime.now(timezone.utc)
        t = time.time()
        if t >= next_update:
            dispatch("update.yml")
            next_update = t + 30 * 60
        if t >= next_monitor and t - start > 10 * 60:  # let the first update finish before checking
            dispatch("monitor.yml")
            next_monitor = t + 2 * 3600
        mins = now.hour * 60 + now.minute
        if BRIEFING_UTC[0] * 60 + BRIEFING_UTC[1] <= mins < BRIEFING_UTC[0] * 60 + BRIEFING_UTC[1] + 60 and not briefing_ran_today(now):
            dispatch("briefing.yml")
        time.sleep(60)
    dispatch("scheduler.yml")  # hand over to the next job


if __name__ == "__main__":
    sys.exit(main())
