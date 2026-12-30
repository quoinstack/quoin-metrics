# quoin-metrics

Shared Prometheus bootstrap and HTTP RED instrumentation for the Quoin
ecosystem's Python applications: an idempotent runtime collector registration,
the HTTP request counter and duration histogram with the fleet bucket set, a
fail-open raw-ASGI middleware with bounded route-template labels, and a text
render. No web framework is imported; the middleware operates on raw ASGI
scope dicts. Hosts keep their registry, domain metrics, route templates,
scrape endpoint and auth policy.

## Status

Published on PyPI: <https://pypi.org/project/quoin-metrics/>. Sibling host apps
consume exact-pinned releases; see [CHANGELOG.md](CHANGELOG.md) and GitHub
releases for version history. Releases are cut from the
`quoin-metrics-v<version>` tag and published by Trusted Publishing from the
protected `pypi-quoin-metrics` environment (ADR 0012); `__version__` is read
from installed distribution metadata.

## Installation

Requires Python >= 3.14 and has one runtime dependency,
`prometheus-client>=0.26.0,<1` (hosts resolve their own locked version). The
distribution is typed (`py.typed`).

```sh
uv add quoin-metrics
# or
pip install quoin-metrics
```

Host projects exact-pin the published release they consume; to work from a
checkout, lock and install the development environment with
`uv sync --frozen` (see `AGENTS.md` for the authoritative command list).

## Usage

```python
from prometheus_client import CollectorRegistry

from quoin_metrics import (
    HttpMetrics,
    MetricsMiddleware,
    register_runtime_collectors,
    render,
)

registry = CollectorRegistry(auto_describe=True)
register_runtime_collectors(registry)
http = HttpMetrics("dispatch", registry)
app = MetricsMiddleware(app, http)  # `app` is the host's raw ASGI application
body, content_type = render(registry)
```

`register_runtime_collectors(registry)` attaches `ProcessCollector`,
`PlatformCollector` and `GCCollector` exactly once per registry (idempotent
per-registry, safe across app factories and reloads). Use a
`CollectorRegistry(auto_describe=True)` so the platform and GC collectors can
discover their series. `render(registry)` returns Prometheus text bytes plus
the content type; unlike recording, a render failure propagates.

### Metric contract

`HttpMetrics(prefix, registry)` registers two series:

- `<prefix>_http_requests_total` with labels `[method_label, route_label,
  status_label]` (defaults `method`, `route`, `status`).
- `<prefix>_http_request_duration_seconds` with labels `[method_label,
  route_label]` and the fixed fleet bucket set `FLEET_BUCKETS` in seconds
  (`0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0`).

Metric names, label names and buckets are an operational contract; label names
can be overridden at construction so hosts can keep existing dashboards, but
the bucket set is not configurable per host. Method labels are bounded by
`bounded_method`: the known methods (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`,
`HEAD`, `OPTIONS`) are uppercased, and every other value collapses to
`OTHER_METHOD = "OTHER"`.

`MetricsMiddleware` records time to first byte (`http.response.start`) so
streaming bodies do not skew the histogram. Non-HTTP scopes pass through
unrecorded, paths starting with `skip_prefixes` (by default
`METRICS_PATH = "/metrics"`) are skipped, and recording failures are
swallowed so metrics degrade without breaking requests. Application
exceptions are never swallowed: an exception before the response starts
records status 500 and is then re-raised.

### Bounded route labels

By default the middleware labels routes from `scope["route"].path` via
`route_template`, falling back to `UNMATCHED_ROUTE = "unmatched"`. A raw path
or user-supplied segment never becomes a label. A host whose router stores the
matched template elsewhere can pass `route_resolver=` (type alias
`RouteResolver`): a callable taking the ASGI scope and returning a bounded
template string (never a raw path or user input). It is called lazily when the
request is recorded, inside the fail-open guard, so resolver failures never
break a request:

```python
from collections.abc import MutableMapping
from typing import Any

from quoin_metrics import UNMATCHED_ROUTE, MetricsMiddleware, RouteResolver


def resolve(scope: MutableMapping[str, Any]) -> str:
    template = scope.get("route_template")
    if isinstance(template, str) and template:
        return template
    return UNMATCHED_ROUTE


resolver: RouteResolver = resolve
app = MetricsMiddleware(app, http, route_resolver=resolver)
```

`route_template` remains the default resolver and its `scope["route"].path`
semantics are unchanged.

## Configuration

None from the environment: callers pass the registry, prefix, label names,
skip prefixes and (optionally) a route resolver explicitly. There is no global
registry and no default secret. There is no logging configuration; the library
logs only debug records on swallowed recording failures. Multiprocess mode
(`PROMETHEUS_MULTIPROC_DIR`) is not supported; hosts that need it must decide
separately.

## Links

- Source, issues and releases: <https://github.com/quoinstack/quoin-metrics>
- Changelog: [CHANGELOG.md](CHANGELOG.md)
- License: [LICENSE](LICENSE) (MIT)

## Layout

- `src/quoin_metrics/` -- the typed import package (`py.typed`).
  - `registry.py` -- `register_runtime_collectors`.
  - `http.py` -- `HttpMetrics` (counter/histogram pair).
  - `middleware.py` -- `MetricsMiddleware`, `route_template`, `RouteResolver`.
  - `render.py` -- `render`.
  - `_constants.py` -- `FLEET_BUCKETS`, `KNOWN_METHODS`, `METRICS_PATH`,
    `OTHER_METHOD`, `UNMATCHED_ROUTE`, `bounded_method`.
- `tests/` -- unit tests for registry, metric contract, middleware and render.
- `.github/workflows/` -- CI and the tag-gated Trusted Publishing workflow.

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

MIT -- see [LICENSE](LICENSE).
