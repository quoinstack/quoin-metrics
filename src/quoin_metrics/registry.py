"""Idempotent runtime collector bootstrap for a caller-owned registry."""

from __future__ import annotations

from threading import Lock
from weakref import WeakSet

from prometheus_client import (
    CollectorRegistry,
    GCCollector,
    PlatformCollector,
    ProcessCollector,
)

__all__ = ["register_runtime_collectors"]

_runtime_collector_registries: WeakSet[CollectorRegistry] = WeakSet()
_runtime_collector_lock = Lock()


def register_runtime_collectors(registry: CollectorRegistry) -> None:
    """Attach process, platform and GC collectors to `registry` exactly once.

    Idempotent per registry: re-importing or reloading the module, or reusing
    an application factory, never registers duplicate collectors or series.
    The registry is caller-owned; this package keeps no global registry.

    `registry` should be a `CollectorRegistry(auto_describe=True)`: the
    platform and GC collectors implement only `collect()`, so the registry
    discovers their series by collecting once at registration.
    """
    with _runtime_collector_lock:
        if registry in _runtime_collector_registries:
            return
        ProcessCollector(registry=registry)
        PlatformCollector(registry=registry)
        GCCollector(registry=registry)
        _runtime_collector_registries.add(registry)
