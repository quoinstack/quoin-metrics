# AGENTS.md

## Purpose

Quoin is the ecosystem's shared Prometheus bootstrap and HTTP RED
instrumentation library (distribution `quoin-metrics`, import package
`quoin_metrics`). As of 2026-12-31, five sibling host apps exact-pin published
releases: Plogger, Ampy3 and mcp-gateway pin `quoin-metrics==0.1.1`, while
Anchor and Dispatch pin `quoin-metrics==0.2.0`; Dossier and Steward do not
consume it. This repo stays standalone and never imports a host.

## Repository layout

- `src/quoin_metrics/` -- the typed import package (`py.typed`):
  `registry`, `http`, `middleware`, `render`, `_constants`.
- `tests/` -- pytest suite covering the metric contract, ASGI semantics,
  fail-open paths and idempotence.
- `pyproject.toml` -- project metadata, uv build backend, ruff/mypy/pytest
  and coverage configuration. `uv.lock` is committed and generated.
- `.github/workflows/ci.yml` -- reusable CI (also called by the publish gate).
- `.github/workflows/publish.yml` -- tag-gated Trusted Publishing to PyPI.

## Commands

- Lock (offline when needed): `uv lock` / `uv lock --offline`
- Install locked: `uv sync --frozen`
- Tests with branch coverage (floor 95%): `uv run pytest`
- Lint: `uv run ruff check .`
- Format check: `uv run ruff format --check .` (write: `uv run ruff format .`)
- Type check (strict): `uv run mypy`
- Build: `uv build` (inspect `dist/` for forbidden files)
- Everything before a commit: `uv lock --check`, `uv sync --frozen`,
  `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`,
  `uv run pytest`, `uv build`

## Conventions

- `requires-python >= 3.14`; the only runtime dependency is
  `prometheus-client>=0.26.0,<1` (hosts resolve their own locked version).
  Never import FastAPI, Starlette, SQLAlchemy, Pydantic or any host.
- No global registry, no import-time metric creation beyond what a host
  explicitly constructs, and no logging configuration. The library logs only
  debug records on swallowed recording failures.
- Metric names, label names and buckets are an operational contract: never
  rename a series in place. A bucket or label contract change is a major
  version plus host dashboard review.
- The middleware is fail-open for metrics and never swallows application
  exceptions; an exception before `http.response.start` records status 500 and
  is re-raised.
- By default route labels come only from `scope["route"].path`, never a raw
  path or user input; unknown values collapse to `unmatched` (route) or `OTHER`
  (method). A custom `route_resolver` must likewise return a bounded template,
  never a raw path or user input, and runs inside the fail-open guard.
- Tests are behavioral: every new branch gets a test, not just a coverage hit.
- `uv.lock` is generated: change dependency ranges in `pyproject.toml`, then
  re-lock; never hand-edit it. `.env` files and secrets are never committed.
- Cross-app behavior follows the ecosystem hub's `docs/principles.md`
  (ADR 0011): standalone first, integrate only at the edge over a public
  contract, and record the edge in the hub's `repos.yaml`.
- Distribution follows ADR 0048 (shared-artifact distribution and
  pin-gating; package decision ADR 0021): public PyPI via Trusted Publishing
  only, tag `quoin-metrics-v<version>` gated on `pyproject.toml`, protected
  `pypi-quoin-metrics` environment, no long-lived tokens; consumers exact-pin
  releases and bump one at a time.
