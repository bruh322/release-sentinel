# Release Sentinel

Release Sentinel is a lightweight preflight for tagged releases. It checks that
the release tag matches the version declared by your project and that the
matching changelog section contains release notes. Run it locally or add it as
a GitHub Action before publishing a package.

It supports static versions in `pyproject.toml`, `package.json`, and
`Cargo.toml`. If a project declares versions in more than one of those files,
all detected versions must agree.

## Why use it?

Release metadata mistakes are easy to miss during a busy release. A tag can
point at the wrong version, or a release can ship without a user-facing summary.
Release Sentinel turns those two checks into a fast, repeatable gate.

The tool is intentionally narrow: it does not build or publish packages, infer
semantic-versioning policy, or replace your test and security workflows.

## GitHub Action

Add this step to a workflow that runs for release tags. Check out your project
before the step. Once this repository has a `v1` tag, the action can be used as
shown below:

```yaml
name: Release preflight

on:
  push:
    tags: ["v*"]

jobs:
  check-release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: bruh322/release-sentinel@v1
        with:
          tag: ${{ github.ref_name }}
```

Inputs:

| Input | Default | Description |
| --- | --- | --- |
| `tag` | `github.ref_name` | Release tag to validate. A leading `v` is accepted. |
| `path` | `.` | Project directory to inspect. |
| `changelog` | `CHANGELOG.md` | Changelog path, relative to `path`. |

The action needs no token, network access, or third-party Python packages.

## Install and run locally

Requires Python 3.11 or newer.

```sh
git clone https://github.com/bruh322/release-sentinel.git
cd release-sentinel
python -m pip install .
release-sentinel --tag v1.2.3
```

Or run it from a checkout without installing:

```sh
PYTHONPATH=src python -m release_sentinel --tag v1.2.3
```

Choose a different project directory or changelog when needed:

```sh
release-sentinel --tag 2.4.0 --path ./packages/widget --changelog HISTORY.md
```

Machine-readable output is available for scripts:

```sh
release-sentinel --tag v1.2.3 --json
```

The command exits with status `0` when every check passes and `1` when a check
fails. Invalid arguments or unreadable project metadata return a nonzero status
with an explanation.

## Checks performed

1. At least one supported manifest has a static version.
2. Each detected manifest version matches the release tag. A single leading
   `v` is removed from the tag before comparison.
3. The configured changelog has a level-two heading for that version and the
   section contains non-comment release notes.

Accepted changelog headings include `## [1.2.3]`, `## [1.2.3] - 2026-11-30`,
and `## 1.2.3`. The section ends at the next level-two heading.

## Development

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

The CI workflow runs the standard-library test suite on supported Python
versions. Runtime code has no third-party dependencies.

## License

MIT. See [LICENSE](LICENSE).

