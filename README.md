# create-release-pr-action

Github Action composite for [create-release-pr](https://github.com/igtm/create-release-pr)

## Usage

Replace `ACTION_COMMIT_SHA` in the example with the full commit SHA of this
Action that includes the CLI v0.0.5 update. The Action verifies the release
archive against the SHA-256 digest published by GitHub before installing it.

If an existing workflow fails with `No SHA-256 digest available` for CLI v0.0.4,
update its `uses:` reference to the fixed Action commit.

.github/workflows/create-release-pr-master.yaml

```yaml
name: Create PullRequest from staging to master
on:
  push:
    branches:
      - staging

jobs:
  create_release_pr_job:
    runs-on: ubuntu-latest
    name: create-release-pr
    steps:
      - uses: actions/checkout@v3
        with:
          fetch-depth: 0
      - uses: igtm/create-release-pr-action@ACTION_COMMIT_SHA
        with:
          base: "master"
          head: "staging"
          args: "--no-fetch" # optional
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```
