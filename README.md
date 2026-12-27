# quoin-metrics

Shared Prometheus bootstrap and HTTP RED instrumentation for the Quoin
ecosystem's Python applications: an idempotent runtime collector registration,
the HTTP request counter and duration histogram with the fleet bucket set, a
fail-open raw-ASGI middleware with bounded route-template labels, and a text
render. Hosts keep their registry, domain metrics, route templates, scrape
endpoint and auth policy.

## Status

Published to PyPI: `quoin-metrics` 0.1.1
(<https://pypi.org/project/quoin-metrics/0.1.1/>). Releases are cut from the
`quoin-metrics-v<version>` tag and published by Trusted Publishing from the
protected `pypi-quoin-metrics` environment; five host apps currently pin
`quoin-metrics==0.1.1`.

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
  - `middleware.py` -- `MetricsMiddleware`, `route_template`, `RouteResolver`.
  - `render.py` -- `render`.
  - `_constants.py` -- fleet buckets, scrape path, bounded method set.
- `tests/` -- unit tests for registry, metric contract, middleware and render.
- `.github/workflows/` -- CI and the tag-gated Trusted Publishing workflow.

## Configuration

None from the environment: callers pass the registry, prefix, label names,
skip prefixes and (optionally) a route resolver explicitly. There is no global
registry, no default secret and no logging configuration. Multiprocess mode
(`PROMETHEUS_MULTIPROC_DIR`) is not supported; hosts that need it must decide
separately.

By default the middleware labels routes from `scope["route"].path`, falling
back to `unmatched`. A host whose router stores the matched template elsewhere
can pass `route_resolver=` to `MetricsMiddleware`: a callable taking the ASGI
scope and returning a bounded template string (never a raw path or user
input). It is called lazily when the request is recorded, inside the fail-open
guard, so resolver failures never break a request:

```python
from collections.abc import MutableMapping
from typing import Any

from quoin_metrics import UNMATCHED_ROUTE, MetricsMiddleware, RouteResolver


def resolve(scope: MutableMapping[str, Any]) -> str:
    template = scope.get("route_template")
    return template if isinstance(template, str) and template else UNMATCHED_ROUTE


resolver: RouteResolver = resolve
app = MetricsMiddleware(app, http, route_resolver=resolver)
```

`route_template` remains the default resolver and its `scope["route"].path`
semantics are unchanged.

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
