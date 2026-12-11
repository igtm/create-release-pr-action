# create-release-pr-action

Github Action composite for [create-release-pr](https://github.com/igtm/create-release-pr)

## Usage

The example pins the Action to the v0.0.6 release commit. Pin to the commit of
the latest release shown on the Releases page.
The Action verifies the release archive against the SHA-256 digest published
by GitHub before installing it.

If an existing workflow fails with `No SHA-256 digest available` for CLI v0.0.4,
update its `uses:` reference to the fixed Action commit.

.github/workflows/create-release-pr-master.yaml

```yaml
name: Create PullRequest from staging to master
on:
  push:
    branches:
      - staging

permissions: {}

jobs:
  create_release_pr_job:
    runs-on: ubuntu-latest
    name: create-release-pr
    permissions:
      contents: read       # read the history and PR refs
      pull-requests: write # create or update the release PR
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0 # the CLI needs the full history
      - uses: igtm/create-release-pr-action@77ce9d34a00c2a71823af2aa5054ba02a75bc474 # v0.0.6
        with:
          base: "master"
          head: "staging"
          args: "--no-fetch" # optional
        env:
          GITHUB_TOKEN: ${{ github.token }}
```

Add `contents: write` only if you pass `--merge`, because merging writes to the base branch.

The Action passes the job token to the installer for the release lookup on
github.com, so shared runners do not hit the anonymous API rate limit. From the
release that installs CLI v0.0.7, the CLI rejects shallow clones (keep
`fetch-depth: 0`) and treats `--merge-squash` or `--merge-rebase` without
`--merge` as a usage error.

### Inputs and outputs

| Name | Description |
| --- | --- |
| `base` | Base branch of the release PR |
| `head` | Head branch of the release PR |
| `args` | Other CLI options, separated by spaces, tabs, or newlines. They are passed as plain arguments: quotes, `$(...)`, `;`, and globs are not interpreted. |
| `path` (output) | Absolute path of the installed executable. The Action does not add it to `PATH`. |

## Development

CI lints `action.yml` and the workflows with pinned actionlint and zizmor, tests
the release planner, and runs the Action with shell syntax in every input to
check that no input runs as a command.

```sh
bash .github/scripts/lint.sh   # Linux only
python3 -B -m unittest discover -s .github/scripts -v
```

## Releasing

Create these labels once, and apply one to each PR that should be released when
it is merged into `master`.

| Label | Version bump |
| --- | --- |
| `release:major` | Breaking changes |
| `release:minor` | Backward-compatible features |
| `release:patch` | Backward-compatible fixes |

The **Release** workflow computes the next version from the latest `vX.Y.Z` tag
and the highest label among PRs merged since then. It creates the tag and a
GitHub Release at the merged commit through the Releases API, so it needs no
Git push credentials. Unlabeled PRs do not create a release. To retry, run
**Release** from `master`.

The Action version is independent of the CLI version. Each release's notes and
`action.yml` show which CLI version it installs.
