"""The HTTP RED metric pair: names, labels, buckets and fail-open recording."""

from __future__ import annotations

import pytest
from prometheus_client import CollectorRegistry, generate_latest

from quoin_metrics import FLEET_BUCKETS, OTHER_METHOD, HttpMetrics, bounded_method

ROUTE = "/api/v1/tasks/{task_id}"


def make_metrics(prefix: str = "dispatch") -> tuple[HttpMetrics, CollectorRegistry]:
    registry = CollectorRegistry()
    return HttpMetrics(prefix, registry), registry


def test_fleet_buckets_are_the_shared_contract() -> None:
    assert FLEET_BUCKETS == (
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


def test_counter_and_histogram_names_labels_and_buckets() -> None:
    metrics, registry = make_metrics()
    metrics.record("GET", ROUTE, 200, 0.012)

    labels = {"method": "GET", "route": ROUTE}
    assert (
        registry.get_sample_value("dispatch_http_requests_total", {**labels, "status": "200"}) == 1
    )
    assert registry.get_sample_value("dispatch_http_request_duration_seconds_count", labels) == 1
    for upper_bound in FLEET_BUCKETS:
        assert (
            registry.get_sample_value(
                "dispatch_http_request_duration_seconds_bucket",
                {**labels, "le": str(upper_bound)},
            )
            is not None
        )
    assert (
        registry.get_sample_value(
            "dispatch_http_request_duration_seconds_bucket", {**labels, "le": "+Inf"}
        )
        == 1
    )


def test_prefix_is_normalized_and_reproducible() -> None:
    metrics, registry = make_metrics("plogger_")
    metrics.record("POST", "/events", 201, 0.1)

    assert metrics.prefix == "plogger"
    assert (
        registry.get_sample_value(
            "plogger_http_requests_total",
            {"method": "POST", "route": "/events", "status": "201"},
        )
        == 1
    )


@pytest.mark.parametrize("prefix", ["", "_", "___"])
def test_empty_prefix_is_rejected(prefix: str) -> None:
    with pytest.raises(ValueError, match="prefix"):
        HttpMetrics(prefix, CollectorRegistry())


def test_label_names_are_configurable() -> None:
    registry = CollectorRegistry()
    metrics = HttpMetrics(
        "gateway",
        registry,
        route_label="endpoint",
        method_label="verb",
        status_label="code",
    )
    metrics.record("GET", "/health", 200, 0.01)

    assert (
        registry.get_sample_value(
            "gateway_http_requests_total",
            {"verb": "GET", "endpoint": "/health", "code": "200"},
        )
        == 1
    )
    assert (
        registry.get_sample_value(
            "gateway_http_request_duration_seconds_count",
            {"verb": "GET", "endpoint": "/health"},
        )
        == 1
    )


def test_method_label_is_bounded() -> None:
    metrics, registry = make_metrics("amp")

    metrics.record("get", "/x", 200, 0.01)
    metrics.record("TRACE", "/x", 200, 0.01)
    metrics.record("", "/x", 200, 0.01)

    assert (
        registry.get_sample_value(
            "amp_http_requests_total", {"method": "GET", "route": "/x", "status": "200"}
        )
        == 1
    )
    assert (
        registry.get_sample_value(
            "amp_http_requests_total",
            {"method": OTHER_METHOD, "route": "/x", "status": "200"},
        )
        == 2
    )


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("GET", "GET"),
        ("post", "POST"),
        ("TRACE", OTHER_METHOD),
        ("", OTHER_METHOD),
        (None, OTHER_METHOD),
        (b"GET", OTHER_METHOD),
        (123, OTHER_METHOD),
    ],
)
def test_bounded_method(raw: object, expected: str) -> None:
    assert bounded_method(raw) == expected


@pytest.mark.parametrize("raw", [None, b"GET", 123])
def test_record_tolerates_non_text_methods(raw: object) -> None:
    metrics, registry = make_metrics("amp")

    metrics.record(raw, "/x", 200, 0.01)  # type: ignore[arg-type]

    assert (
        registry.get_sample_value(
            "amp_http_requests_total",
            {"method": OTHER_METHOD, "route": "/x", "status": "200"},
        )
        == 1
    )


def test_record_is_fail_open(monkeypatch: pytest.MonkeyPatch) -> None:
    metrics, _ = make_metrics()

    class Broken:
        def labels(self, **kwargs: object) -> Broken:
            raise RuntimeError("labels failed")

    monkeypatch.setattr(metrics, "requests", Broken())

    metrics.record("GET", "/x", 200, 0.01)


def test_render_contains_the_series() -> None:
    metrics, registry = make_metrics("dossier")
    metrics.record("GET", "/shows", 200, 0.02)

    text = generate_latest(registry).decode()

    assert "# HELP dossier_http_requests_total Total HTTP requests" in text
    assert "# TYPE dossier_http_request_duration_seconds histogram" in text
    assert 'dossier_http_requests_total{method="GET",route="/shows",status="200"} 1.0' in text
