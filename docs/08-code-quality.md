# Step 8 — Code Quality Tooling

## Goal

Enforce consistent style, catch type errors before runtime, and prevent bad commits from entering the repository — all automatically.

## Tools Overview

| Tool | Purpose |
|------|---------|
| **Ruff** | Linting + formatting (replaces flake8, isort, black) |
| **MyPy** | Static type checking |
| **pre-commit** | Git hooks that run checks before every commit |

## 1. Ruff (Linting & Formatting)

Ruff is written in Rust and runs in milliseconds, making it practical as both a CI check and a save-on-type formatter.

### Configuration (pyproject.toml)

```toml
[tool.ruff]
target-version = "py312"
line-length = 100

[tool.ruff.lint]
select = [
    "E",    # pycodestyle errors
    "W",    # pycodestyle warnings
    "F",    # pyflakes (unused imports, undefined names)
    "I",    # isort
    "UP",   # pyupgrade (modernise syntax)
    "B",    # bugbear (common bugs)
    "C4",   # flake8-comprehensions
    "DJ",   # flake8-django
    "T20",  # disallow print statements
]
ignore = ["E501"]  # line length handled by formatter

[tool.ruff.lint.isort]
known-first-party = ["apps", "hotel"]

[tool.ruff.format]
quote-style = "double"
```

### Usage

```bash
# Check only (CI)
ruff check .

# Auto-fix safe issues
ruff check --fix .

# Format (like Black)
ruff format .
```

## 2. MyPy (Static Type Checking)

### Configuration (pyproject.toml)

```toml
[tool.mypy]
python_version = "3.12"
plugins = ["mypy_django_plugin.main"]
strict = true
ignore_missing_imports = true

[[tool.mypy.overrides]]
module = "*.migrations.*"
ignore_errors = true

[tool.django-stubs]
django_settings_module = "hotel.settings.development"
```

`django-stubs` provides type information for Django's ORM, QuerySets, and views so MyPy understands them.

### Example Annotated Model Method

```python
from datetime import date
from decimal import Decimal

class Booking(models.Model):
    def calculate_cost(self) -> Decimal:
        nights: int = (self.check_out - self.check_in).days
        return Decimal(nights) * self.room.price_per_night

    @staticmethod
    def has_conflict(
        room_id: int,
        check_in: date,
        check_out: date,
        exclude_id: int | None = None,
    ) -> bool:
        ...
```

### Usage

```bash
mypy apps hotel
```

## 3. pre-commit Hooks

### .pre-commit-config.yaml

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: trailing-whitespace       # remove trailing spaces
      - id: end-of-file-fixer         # ensure newline at EOF
      - id: check-yaml                # validate YAML syntax
      - id: check-toml                # validate TOML syntax
      - id: check-added-large-files   # block files > 1 MB
      - id: check-merge-conflict      # block unresolved markers
      - id: debug-statements          # block pdb / breakpoint()
      - id: check-case-conflict       # catch case-insensitive FS issues

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.4.7
    hooks:
      - id: ruff                      # lint
        args: ["--fix"]
      - id: ruff-format               # format

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.10.0
    hooks:
      - id: mypy
        additional_dependencies:
          - django-stubs
          - djangorestframework-stubs
          - types-python-dateutil
```

### Installation & Usage

```bash
# Install hooks into .git/hooks/
pre-commit install

# Run manually against all files
pre-commit run --all-files

# Skip hooks for a single commit (emergency only)
git commit --no-verify -m "emergency fix"
```

### What Happens on git commit

```
▶ trailing-whitespace...................Passed
▶ end-of-file-fixer.....................Passed
▶ check-yaml............................Passed
▶ ruff..................................Passed
▶ ruff-format...........................Passed
▶ mypy..................................Passed
```

If any hook fails the commit is **blocked** and the output tells you exactly what to fix.

## 4. CI Integration

All three tools should also run in CI (GitHub Actions / GitLab CI) so the branch is validated even if a developer bypasses local hooks:

```yaml
# .github/workflows/ci.yml (excerpt)
- name: Lint & type-check
  run: |
    ruff check .
    ruff format --check .
    mypy apps hotel
```

## Next Step

[Step 9 — Containerisation](09-containerization.md)
