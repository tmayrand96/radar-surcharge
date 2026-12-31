# Copilot Instructions for radar-surcharge

## Architecture & Principles

This repository follows a **strict separation between deterministic logic and generative layers**:

- **Deterministic logic** (calculations, algorithms): isolated in `src/app/`, no randomness, fully testable, verified with unit tests
- **Generative layer** (context, BER-UDeS integration): to be isolated from core logic, documented separately
- **No business logic in environment**: all decisions must be explicit in code, not in `.env` or runtime config

## Development Workflow

### Project Management
- Use `uv` as the package manager (Python 3.12+)
- Dependencies: manage in `pyproject.toml`; `uv.lock` is generated automatically and **committed**
- Never modify `uv.lock` manually; run `uv lock --upgrade` or `uv add <pkg>` for changes

### Code Quality
Before opening a pull request, **all of these must pass**:
1. `uv run ruff check .` — linting (security, error detection)
2. `uv run ruff format --check .` — format verification (run `uv run ruff format .` to fix)
3. `uv run pytest -q` — test suite must pass

### No Secrets or `.env` in Git
- **Never commit** `.env`, `.env.local`, API keys, or any secrets
- If you add environment variables, document them in `README.md` with example values only
- Secrets are handled per-environment (CI, production, dev)

### Commit Messages
Follow Conventional Commits:
- `feat: ...` — new feature
- `fix: ...` — bug fix
- `chore: ...` — maintenance, dependencies, tooling
- `docs: ...` — documentation updates
- `test: ...` — test additions or fixes
- `refactor: ...` — code restructuring (no behavior change)

Example: `feat: add user authentication module`

### Pull Request Checklist
- [ ] All code is in `src/app/` (deterministic logic)
- [ ] Tests pass locally: `uv run pytest -q`
- [ ] Linting passes: `uv run ruff check . && uv run ruff format --check .`
- [ ] No new `.env` or secrets added
- [ ] Commit message follows Conventional Commits

## CI/CD
- **Trigger**: Pull requests and pushes to `main`
- **Environment**: `ubuntu-24.04`
- **Steps**:
  1. Checkout code
  2. Set up Python 3.12 and uv (with `uv.lock` cache)
  3. Run `uv sync --locked --dev`
  4. Run formatters and linters: `ruff check . && ruff format --check .`
  5. Run tests: `pytest -q`

## Questions?
Refer to the main `README.md` or open an issue.
