"""Runtime collector bootstrap."""

from __future__ import annotations

import sys

from prometheus_client import CollectorRegistry

from quoin_metrics import register_runtime_collectors


def sample_names(registry: CollectorRegistry) -> list[str]:
    return sorted({sample.name for metric in registry.collect() for sample in metric.samples})


def test_registers_process_platform_and_gc_collectors() -> None:
    registry = CollectorRegistry(auto_describe=True)

    register_runtime_collectors(registry)

    names = sample_names(registry)
    assert "python_info" in names
    assert "python_gc_collections_total" in names
    # The process collector exposes no series on Windows; Linux CI covers it.
    if sys.platform != "win32":
        assert "process_start_time_seconds" in names


def test_is_idempotent_per_registry() -> None:
    registry = CollectorRegistry(auto_describe=True)

    register_runtime_collectors(registry)
    first = sample_names(registry)
    register_runtime_collectors(registry)
    register_runtime_collectors(registry)

    # Duplicate registration would also raise ValueError on the shared names.
    assert sample_names(registry) == first


def test_registries_are_independent() -> None:
    first = CollectorRegistry(auto_describe=True)
    second = CollectorRegistry(auto_describe=True)

    register_runtime_collectors(first)

    assert "python_info" in sample_names(first)
    assert sample_names(second) == []

    register_runtime_collectors(second)
    assert "python_info" in sample_names(second)
