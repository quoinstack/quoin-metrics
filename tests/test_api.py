"""Public surface."""

from __future__ import annotations

import quoin_metrics


def test_version_is_exposed() -> None:
    assert quoin_metrics.__version__ == "0.1.0"


def test_public_names_are_exported() -> None:
    expected = {
        "FLEET_BUCKETS",
        "KNOWN_METHODS",
        "METRICS_PATH",
        "OTHER_METHOD",
        "UNMATCHED_ROUTE",
        "HttpMetrics",
        "MetricsMiddleware",
        "bounded_method",
        "register_runtime_collectors",
        "render",
        "route_template",
    }
    assert expected <= set(quoin_metrics.__all__)
    for name in expected:
        assert hasattr(quoin_metrics, name)
