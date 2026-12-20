# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-20

### Added

- `register_runtime_collectors(registry)`: idempotent per-registry process,
  platform and GC collector bootstrap.
- `HttpMetrics(prefix, registry)`: the `<prefix>_http_requests_total` and
  `<prefix>_http_request_duration_seconds` RED pair with the fleet bucket
  set, configurable label names and bounded HTTP-method labels.
- `MetricsMiddleware`: fail-open raw-ASGI middleware with skip prefixes,
  `scope["route"].path` route-template labels, time-to-first-byte timing and
  500-on-exception recording.
- `render(registry)`: Prometheus text plus content type.
