"""Print the next release tag from the labels of PRs merged since the last version tag.

Reads the repository's closed PRs as JSON lines on stdin, as printed by
`gh api --paginate repos/OWNER/REPO/pulls -f state=closed --jq '.[] | @json'`.
Prints nothing when no merged PR since the last tag carries a release label.
"""

import json
import re
import subprocess
import sys

VERSION = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
RELEASE_LABELS = {"release:major": 0, "release:minor": 1, "release:patch": 2}


def git(*args):
    return subprocess.run(["git", *args], check=True, text=True, stdout=subprocess.PIPE).stdout


def version(tag):
    return tuple(map(int, VERSION.fullmatch(tag).groups()))


def release_bump(pull_requests, commits):
    """Return the largest bump (0 major, 1 minor, 2 patch) among PRs merged into commits."""
    bumps = []
    for pr in pull_requests:
        if not pr.get("merged_at") or pr.get("merge_commit_sha") not in commits:
            continue
        labels = RELEASE_LABELS.keys() & {label["name"] for label in pr["labels"]}
        if len(labels) > 1:
            raise ValueError(f"PR #{pr['number']} must have at most one release label")
        bumps.extend(RELEASE_LABELS[label] for label in labels)
    return min(bumps, default=None)


def next_tag(last_tag, bump):
    current = version(last_tag) if last_tag else (0, 0, 0)
    bumped = (*current[:bump], current[bump] + 1, *([0] * (2 - bump)))
    return "v" + ".".join(map(str, bumped))


def plan(pull_requests):
    tags = [tag for tag in git("tag", "--merged", "HEAD", "--list", "v*").split() if VERSION.fullmatch(tag)]
    last_tag = max(tags, key=version, default=None)
    commits = set(git("rev-list", f"{last_tag}..HEAD" if last_tag else "HEAD").split())
    bump = release_bump(pull_requests, commits)
    if bump is None:
        print("No merged PR since the last version tag requires a release.", file=sys.stderr)
        return None
    tag = next_tag(last_tag, bump)
    if git("tag", "--list", tag).strip():
        raise ValueError(f"Release tag {tag} already exists on another history")
    return tag


def main():
    try:
        tag = plan(json.loads(line) for line in sys.stdin if line.strip())
    except (ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
    if tag:
        print(tag)


if __name__ == "__main__":
    main()
