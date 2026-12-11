import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from plan_release import next_tag, release_bump

SCRIPT = Path(__file__).resolve().with_name("plan_release.py")


def pr(sha, *labels, merged=True, number=42):
    return {
        "number": number,
        "merge_commit_sha": sha,
        "merged_at": "2026-12-01T00:00:00Z" if merged else None,
        "labels": [{"name": label} for label in labels],
    }


class PlanTests(unittest.TestCase):
    def test_highest_label_among_merged_prs_wins(self):
        prs = [
            pr("old", "release:major"), pr("patch", "release:patch"),
            pr("minor", "release:minor"), pr("closed", "release:major", merged=False),
            pr("docs", "documentation"),
        ]
        self.assertEqual(release_bump(prs, {"patch", "minor", "closed", "docs"}), 1)
        self.assertIsNone(release_bump(prs, {"docs"}))

    def test_two_release_labels_fail(self):
        with self.assertRaisesRegex(ValueError, "PR #42"):
            release_bump([pr("sha", "release:patch", "release:minor")], {"sha"})

    def test_next_tag_resets_lower_parts(self):
        self.assertEqual(next_tag("v1.2.3", 0), "v2.0.0")
        self.assertEqual(next_tag("v1.2.3", 1), "v1.3.0")
        self.assertEqual(next_tag("v1.2.3", 2), "v1.2.4")
        self.assertEqual(next_tag(None, 2), "v0.0.1")

    def test_next_tag_is_greater_for_every_small_version_and_bump(self):
        for major in range(3):
            for minor in range(3):
                for patch in range(3):
                    last = (major, minor, patch)
                    for bump in range(3):
                        tag = next_tag("v%d.%d.%d" % last, bump)
                        parts = tuple(map(int, tag[1:].split(".")))
                        self.assertGreater(parts, last)
                        self.assertEqual(parts[:bump], last[:bump])
                        self.assertEqual(parts[bump + 1:], (0,) * (2 - bump))

    def test_plan_uses_only_prs_merged_since_the_latest_tag(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)

            def git(*args):
                return subprocess.run(
                    ["git", "-c", "user.name=Tests", "-c", "user.email=tests@example.com",
                     "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                    cwd=repo, check=True, text=True, capture_output=True,
                ).stdout.strip()

            def plan(*prs):
                return subprocess.run(
                    [sys.executable, "-B", str(SCRIPT)], cwd=repo, text=True, capture_output=True,
                    input="".join(json.dumps(item) + "\n" for item in prs),
                )

            git("init", "--quiet")
            git("commit", "--quiet", "--allow-empty", "-m", "released")
            released = git("rev-parse", "HEAD")
            git("tag", "v0.0.9")
            git("tag", "v0.0.10")
            git("tag", "latest")
            git("commit", "--quiet", "--allow-empty", "-m", "fix")
            fixed = git("rev-parse", "HEAD")

            result = plan(pr(released, "release:major"), pr(fixed, "release:patch"))
            self.assertEqual((result.returncode, result.stdout), (0, "v0.0.11\n"), result.stderr)
            self.assertEqual(plan(pr(fixed, "documentation")).stdout, "")
            self.assertEqual(plan().stdout, "")

            side = git("commit-tree", "-p", released, "-m", "unmerged", f"{released}^{{tree}}")
            git("tag", "v0.0.11", side)
            clash = plan(pr(fixed, "release:patch"))
            self.assertNotEqual(clash.returncode, 0)
            self.assertIn("already exists", clash.stderr)


if __name__ == "__main__":
    unittest.main()
