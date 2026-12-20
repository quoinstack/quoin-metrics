"""Shared constants for the HTTP RED contract.

These values are an operational contract: changing a bucket, a metric suffix
or the fallback route label changes dashboards and alerts.
"""

from __future__ import annotations

#: Fleet-wide histogram buckets, in seconds. Kept identical across hosts so a
#: dashboard query means the same thing in every app.
FLEET_BUCKETS: tuple[float, ...] = (
    0.001,
    0.005,
    0.01,
    0.025,
    0.05,
    0.1,
    0.25,
    0.5,
    1.0,
    2.5,
    5.0,
)

#: Canonical scrape path. Hosts may serve metrics elsewhere, but this is the
#: path the middleware skips by default.
METRICS_PATH = "/metrics"

#: Route label for requests the router did not template.
UNMATCHED_ROUTE = "unmatched"

#: HTTP methods that keep their own series. Anything else is bucketed.
KNOWN_METHODS: frozenset[str] = frozenset(
    {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}
)

#: Label value for an unknown or empty method.
OTHER_METHOD = "OTHER"


def bounded_method(method: object) -> str:
    """Return a bounded label value for a sender-supplied HTTP method.

    Known methods are uppercased (ASGI methods are conventionally uppercase);
    everything else -- the empty string, `None`, bytes, numbers or any other
    non-text value -- collapses to :data:`OTHER_METHOD` so the label set
    stays finite and this seam never raises.
    """
    if not isinstance(method, str):
        return OTHER_METHOD
    normalized = method.upper()
    return normalized if normalized in KNOWN_METHODS else OTHER_METHOD
