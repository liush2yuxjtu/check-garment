"""Read GitHub main activity. Print evidence for review, never changelog copy."""
import argparse
from datetime import date, datetime
import json
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

LOGS = {"CHANGELOG.md", "CHANGELOG.DX.md", "CHANGELOG.AX.md"}
ZERO = "0" * 40
SHANGHAI = ZoneInfo("Asia/Shanghai")


def run(*args):
    return subprocess.check_output(args, timeout=90, text=True).rstrip("\n")


def git(*args):
    return run("git", *args)


def repo_name(remote):
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                         r"([\w.-]+/[\w.-]+?)(?:\.git)?/?", remote)
    if not match:
        raise ValueError("Expected a GitHub origin. Confirm host and repository.")
    return match[1]


def activity(repo):
    pages = json.loads(run("gh", "api", f"repos/{repo}/activity?ref=refs/heads/main&per_page=100",
                           "--paginate", "--slurp"))
    return [event for page in pages for event in page]


def chain(events, tip, start):
    """Walk the newest-first ref chain. Require a preceding day or branch creation."""
    seen = set()
    cursor = tip
    latest = None
    for event in events:
        if event["ref"] != "refs/heads/main":
            continue
        before, after = event["before"], event["after"]
        when = datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))
        if when.tzinfo is None or not all(re.fullmatch("[a-f0-9]{40}", s) for s in (before, after)):
            raise ValueError("Invalid activity timestamp or commit.")
        key = (before, after, when)
        if key in seen:
            continue
        seen.add(key)
        if after != cursor or (latest and when > latest):
            raise ValueError("Incomplete main activity or stale origin/main. Verify the ref and retry.")
        day = when.astimezone(SHANGHAI).date()
        if day < start:
            return
        if event["activity_type"] in {"force_push", "branch_deletion"} or after == ZERO:
            raise ValueError("Main history changed. Inspect this window manually.")
        yield day, before, after
        if before == ZERO:
            return
        cursor, latest = before, when
    raise ValueError("Missing the start boundary. Do not infer an empty day.")


def evidence(events, tip, start, end):
    if start > end:
        raise ValueError("Start must not follow end.")
    seen = set()
    rows = []
    for day, before, after in reversed(list(chain(events, tip, start))):
        if before != ZERO:
            git("merge-base", "--is-ancestor", before, after)
        if day > end:
            continue
        span = after if before == ZERO else f"{before}..{after}"
        hashes = git("rev-list", "--reverse", "--no-merges", span).splitlines()
        if before == ZERO:
            # Compute the empty tree in the repository's object format, without writing it.
            base = subprocess.check_output(["git", "hash-object", "-t", "tree", "--stdin"],
                                           input=b"").decode().strip()
        else:
            base = before
        files = set(git("diff", "--no-renames", "--name-only", "-z", base, after).split("\0")) - {""}
        if not (files - LOGS):
            continue
        commits = []
        for sha in hashes:
            if sha in seen:
                continue
            seen.add(sha)
            paths = git("diff-tree", "--root", "--no-commit-id", "--no-renames",
                        "--name-only", "-z", "-r", sha)
            if set(paths.split("\0")) - LOGS - {""}:
                commits.append(sha)
        # Even a merge with no qualifying child commit can contain a manual resolution.
        rows.append(dict(day=day.isoformat(), before=base, after=after, commits=commits))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", required=True, type=date.fromisoformat)
    parser.add_argument("--end", required=True, type=date.fromisoformat)
    args = parser.parse_args()
    repo = repo_name(git("remote", "get-url", "origin"))
    tip = git("rev-parse", "--verify", "refs/remotes/origin/main")
    rows = evidence(activity(repo), tip, args.start, args.end)
    print(json.dumps({"repository": repo, "tip": tip, "changes": rows}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Unverified activity: {exc}")
