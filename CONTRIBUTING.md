Contributing to retry-engine
============================

Small, focused contributions are welcome. Open an issue before making a substantial API or behavior change so the scope can be discussed.

Development
-----------

Use Python 3.11 or newer and an isolated virtual environment:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest --cov=src --cov-report=term-missing --cov-fail-under=80
python -m ruff check .
python -m build
```

On Windows, activate with `.venv\Scripts\activate`.

Write a failing test that describes the behavior before implementing a change. Include invalid inputs, error paths and regression cases. Tests must work without credentials or external services. Keep modules focused and avoid adding dependencies without a concrete reason.

Pull requests
-------------

Create a feature branch and use conventional commit messages such as `fix: handle empty input`. Explain the problem, user impact and verification results using the pull request template. All checks must pass before merge. A maintainer reviews and merges pull requests manually.

Do not submit secrets, private logs, real credentials or reports containing personal data. Use synthetic fixtures. By contributing, you agree that your contributions are licensed under the repository's MIT License and that you will follow the Code of Conduct.
