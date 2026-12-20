# quoin-metrics

Shared Prometheus bootstrap and HTTP RED instrumentation for the Quoin
ecosystem's Python applications: an idempotent runtime collector registration,
the HTTP request counter and duration histogram with the fleet bucket set, a
fail-open raw-ASGI middleware with bounded route-template labels, and a text
render. Hosts keep their registry, domain metrics, route templates, scrape
endpoint and auth policy.

## Status

Local-only: this package is **not** published to PyPI and has no GitHub remote
yet. The repository is `quoinstack/quoin-metrics` when it is created; releases
will be cut from the `quoin-metrics-v<version>` tag and published by Trusted
Publishing from the protected `pypi-quoin-metrics` environment.

## Links

- Source, issues and releases: <https://github.com/quoinstack/quoin-metrics>
- Changelog: [CHANGELOG.md](CHANGELOG.md)

## Quick start

```powershell
uv sync --frozen
uv run pytest
```

```python
from prometheus_client import CollectorRegistry

from quoin_metrics import HttpMetrics, MetricsMiddleware, register_runtime_collectors, render

registry = CollectorRegistry(auto_describe=True)
register_runtime_collectors(registry)
http = HttpMetrics("dispatch", registry)
app = MetricsMiddleware(app, http)
body, content_type = render(registry)
```

## Layout

- `src/quoin_metrics/` -- the typed import package (`py.typed`).
  - `registry.py` -- `register_runtime_collectors`.
  - `http.py` -- `HttpMetrics` (counter/histogram pair).
  - `middleware.py` -- `MetricsMiddleware`, `route_template`.
  - `render.py` -- `render`.
  - `_constants.py` -- fleet buckets, scrape path, bounded method set.
- `tests/` -- unit tests for registry, metric contract, middleware and render.
- `.github/workflows/` -- CI and the tag-gated Trusted Publishing workflow.

## Configuration

None from the environment: callers pass the registry, prefix, label names and
skip prefixes explicitly. There is no global registry, no default secret and no
logging configuration. Multiprocess mode (`PROMETHEUS_MULTIPROC_DIR`) is not
supported; hosts that need it must decide separately.

## Ecosystem integration

Optional and additive. Sibling apps consume a published release as an exact
pin (ADR 0012) and adopt it one host at a time (ADR 0003); nothing here imports
a host. The package decision is the hub's ADR 0021.

## Verification

The checks CI runs (see `AGENTS.md` for the authoritative commands):
`uv lock --check`, `uv sync --frozen`, `ruff check`, `ruff format --check`,
`mypy` (strict), `pytest` with branch coverage at or above 95%, and
`uv build` plus a wheel/sdist content inspection.

## License

MIT -- see `LICENSE`.
