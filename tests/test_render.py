"""Text rendering."""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter

from quoin_metrics import render


def test_render_returns_prometheus_text_and_content_type() -> None:
    registry = CollectorRegistry()
    counter = Counter("demo_requests_total", "Demo requests", registry=registry)
    counter.inc()

    body, content_type = render(registry)

    assert content_type == CONTENT_TYPE_LATEST
    assert isinstance(body, bytes)
    assert b"demo_requests_total 1.0" in body


def test_render_of_an_empty_registry_is_empty_text() -> None:
    body, content_type = render(CollectorRegistry())

    assert body == b""
    assert content_type == CONTENT_TYPE_LATEST
