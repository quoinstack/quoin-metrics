"""Framework-free Prometheus bootstrap and HTTP RED instrumentation.

Hosts own their registry, domain metrics, route templates, scrape endpoint and
auth policy. This package supplies only the shared runtime collector
bootstrap, the HTTP RED pair, the fail-open raw-ASGI middleware and the text
render.
"""

from __future__ import annotations

from importlib.metadata import version

from quoin_metrics._constants import (
    FLEET_BUCKETS,
    KNOWN_METHODS,
    METRICS_PATH,
    OTHER_METHOD,
    UNMATCHED_ROUTE,
    bounded_method,
)
from quoin_metrics.http import HttpMetrics
from quoin_metrics.middleware import MetricsMiddleware, RouteResolver, route_template
from quoin_metrics.registry import register_runtime_collectors
from quoin_metrics.render import render

__all__ = [
    "FLEET_BUCKETS",
    "KNOWN_METHODS",
    "METRICS_PATH",
    "OTHER_METHOD",
    "UNMATCHED_ROUTE",
    "HttpMetrics",
    "MetricsMiddleware",
    "RouteResolver",
    "bounded_method",
    "register_runtime_collectors",
    "render",
    "route_template",
    "__version__",
]

__version__ = version("quoin-metrics")
