"""Open (or comment on) one GitHub issue labelled 'site-health', so the owner gets an email.
Usage: report_problem.py TITLE BODY   |   report_problem.py --resolve BODY (closes the open issue)."""
import json
import subprocess
import sys


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True)


def open_issue():
    r = gh("issue", "list", "--label", "site-health", "--state", "open", "--json", "number", "--limit", "1")
    try:
        found = json.loads(r.stdout or "[]")
    except ValueError:
        found = []
    return found[0]["number"] if found else None


def main():
    gh("label", "create", "site-health", "--color", "C2410C", "--description", "Automatic site health alerts")
    if sys.argv[1] == "--resolve":
        n = open_issue()
        if n:
            gh("issue", "close", str(n), "--comment", sys.argv[2])
            print(f"closed #{n}")
        return
    title, body = sys.argv[1], sys.argv[2]
    n = open_issue()
    if n:
        gh("issue", "comment", str(n), "--body", f"**{title}**\n\n{body}")
        print(f"commented on #{n}")
    else:
        r = gh("issue", "create", "--title", f"Sanivius: {title}", "--label", "site-health", "--body", body)
        print(r.stdout or r.stderr)


if __name__ == "__main__":
    main()
