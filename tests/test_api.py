"""Public surface."""

from __future__ import annotations

import tomllib
from pathlib import Path

import quoin_metrics


def test_version_matches_pyproject() -> None:
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    assert quoin_metrics.__version__ == data["project"]["version"]


def test_public_names_are_exported() -> None:
    expected = {
        "FLEET_BUCKETS",
        "KNOWN_METHODS",
        "METRICS_PATH",
        "OTHER_METHOD",
        "UNMATCHED_ROUTE",
        "HttpMetrics",
        "MetricsMiddleware",
        "RouteResolver",
        "__version__",
        "bounded_method",
        "register_runtime_collectors",
        "render",
        "route_template",
    }
    assert expected <= set(quoin_metrics.__all__)
    for name in expected:
        assert hasattr(quoin_metrics, name)
