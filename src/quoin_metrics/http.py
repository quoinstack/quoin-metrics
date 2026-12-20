"""The HTTP RED counter/histogram pair."""

from __future__ import annotations

import logging

from prometheus_client import CollectorRegistry, Counter, Histogram

from quoin_metrics._constants import FLEET_BUCKETS, bounded_method

__all__ = ["HttpMetrics"]

logger = logging.getLogger("quoin_metrics")

_REQUESTS_SUFFIX = "_http_requests_total"
_DURATION_SUFFIX = "_http_request_duration_seconds"


class HttpMetrics:
    """One host's HTTP RED metric pair.

    The metric names are `<prefix>_http_requests_total` and
    `<prefix>_http_request_duration_seconds`. Label names are parameters so a
    host can keep its existing dashboards; the bucket set is the fleet set and
    is not configurable per host.

    Recording is fail-open: :meth:`record` never raises to the request path.
    """

    def __init__(
        self,
        prefix: str,
        registry: CollectorRegistry,
        *,
        route_label: str = "route",
        method_label: str = "method",
        status_label: str = "status",
    ) -> None:
        normalized = prefix.strip("_")
        if not normalized:
            raise ValueError("prefix must contain at least one non-underscore character")
        self.prefix = normalized
        self.registry = registry
        self.route_label = route_label
        self.method_label = method_label
        self.status_label = status_label
        self.requests: Counter = Counter(
            normalized + _REQUESTS_SUFFIX,
            "Total HTTP requests",
            [method_label, route_label, status_label],
            registry=registry,
        )
        self.duration: Histogram = Histogram(
            normalized + _DURATION_SUFFIX,
            "HTTP request duration in seconds (time to response start)",
            [method_label, route_label],
            buckets=FLEET_BUCKETS,
            registry=registry,
        )

    def record(self, method: str, route: str, status: int, duration: float) -> None:
        """Record one observation. Fail-open: never raises to the caller."""
        bounded = bounded_method(method)
        try:
            self.requests.labels(
                **{
                    self.method_label: bounded,
                    self.route_label: route,
                    self.status_label: str(status),
                }
            ).inc()
            self.duration.labels(**{self.method_label: bounded, self.route_label: route}).observe(
                duration
            )
        except Exception:  # noqa: BLE001 - metrics degrade, requests still serve
            logger.debug("http metrics recording failed", exc_info=True)
