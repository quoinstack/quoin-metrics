"""Runtime collector bootstrap."""

from __future__ import annotations

from prometheus_client import CollectorRegistry

from quoin_metrics import register_runtime_collectors


def sample_names(registry: CollectorRegistry) -> list[str]:
    return sorted({sample.name for metric in registry.collect() for sample in metric.samples})


def collector_types(registry: CollectorRegistry) -> list[str]:
    # The process collector exposes no series on Windows, so the attached
    # collectors are checked by type rather than by sample name.
    return sorted(type(collector).__name__ for collector in registry._collector_to_names)


def test_registers_process_platform_and_gc_collectors() -> None:
    registry = CollectorRegistry(auto_describe=True)

    register_runtime_collectors(registry)

    assert collector_types(registry) == ["GCCollector", "PlatformCollector", "ProcessCollector"]
    names = sample_names(registry)
    assert "python_info" in names
    assert "python_gc_collections_total" in names


def test_is_idempotent_per_registry() -> None:
    registry = CollectorRegistry(auto_describe=True)

    register_runtime_collectors(registry)
    first = (collector_types(registry), sample_names(registry))
    register_runtime_collectors(registry)
    register_runtime_collectors(registry)

    assert (collector_types(registry), sample_names(registry)) == first


def test_registries_are_independent() -> None:
    first = CollectorRegistry(auto_describe=True)
    second = CollectorRegistry(auto_describe=True)

    register_runtime_collectors(first)

    assert collector_types(first) == ["GCCollector", "PlatformCollector", "ProcessCollector"]
    assert collector_types(second) == []

    register_runtime_collectors(second)
    assert collector_types(second) == ["GCCollector", "PlatformCollector", "ProcessCollector"]
