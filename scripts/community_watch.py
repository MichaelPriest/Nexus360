"""Compare reviewed public upstream refs, without downloading or executing their code."""
import argparse
import json
import pathlib
import re
import subprocess

REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*")
BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
SHA = re.compile(r"[a-f0-9]{40}")


def current_head(repo, branch):
    completed = subprocess.run(["gh", "api", f"repos/{repo}/commits/{branch}", "--jq", ".sha"],
                               capture_output=True, text=True, timeout=25, check=True)
    return completed.stdout.strip()


def compare(registry, lookup):
    entries = registry["sources"]
    if not isinstance(entries, list) or not 0 < len(entries) <= 30:
        raise ValueError("invalid registry size")
    seen = set()
    results = []
    for row in entries:
        repo, branch, previous = row["repo"], row["branch"], row["reviewed"]
        if (not REPO.fullmatch(repo) or not BRANCH.fullmatch(branch) or
                not SHA.fullmatch(previous) or (repo, branch) in seen):
            raise ValueError("invalid or duplicate upstream ref")
        seen.add((repo, branch))
        try:
            head = lookup(repo, branch)
            if not SHA.fullmatch(head):
                raise ValueError("invalid head")
            status = "unchanged" if head == previous else "review-required"
        except (OSError, ValueError, subprocess.SubprocessError):
            head = None
            status = "lookup-failed"
        results.append({"repo": repo, "branch": branch, "reviewed": previous,
                        "observed": head, "status": status})
    return {"format": "nexus-community-watch-v1", "results": results,
            "scope": "head metadata only; no compatibility, licensing or security approval"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    args = parser.parse_args()
    report = compare(json.loads(args.registry.read_text()), current_head)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2)
        out.write("\n")
    for row in report["results"]:
        print(f'{row["repo"]}: {row["status"]} ({row["observed"] or "unavailable"})')
    # This report never authorizes or blocks dependency upgrades automatically.


if __name__ == "__main__":
    main()
