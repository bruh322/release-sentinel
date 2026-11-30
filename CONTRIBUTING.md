# Contributing

Thanks for helping make release checks clearer and more dependable.

## Before opening a pull request

- Keep the checks predictable and explainable; avoid network calls during a
  release check.
- Add or update tests for behavior changes.
- Update `CHANGELOG.md` under `[Unreleased]` for user-facing changes.
- Run the standard-library test suite locally:

  ```sh
  PYTHONPATH=src python -m unittest discover -s tests -v
  ```

## Scope

Release Sentinel validates the relationship between static package versions,
release tags, and changelog entries. New checks should stay focused on this
release preflight and should fail with actionable messages.
