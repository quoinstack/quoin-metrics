"""Prometheus text rendering."""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, generate_latest

__all__ = ["render"]


def render(registry: CollectorRegistry) -> tuple[bytes, str]:
    """Render `registry` as Prometheus text plus its content type.

    Unlike recording, a failure here propagates: a broken scrape may fail,
    while normal request handling is unaffected.
    """
    return generate_latest(registry), CONTENT_TYPE_LATEST
