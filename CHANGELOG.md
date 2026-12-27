# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-12-27

### Added

- `MetricsMiddleware(route_resolver=...)`: optional bounded route-template
  resolver (default `route_template`, preserving `scope["route"].path`
  behavior). The resolver runs lazily at recording time inside the fail-open
  guard, so hosts can resolve templates from their own router without
  duplicating `_record_safely`; resolver failures never break a request.
- `RouteResolver` type alias exported from `quoin_metrics` and
  `quoin_metrics.middleware`.

## [0.1.1] - 2026-12-20

### Changed

- Allow `prometheus-client>=0.26.0,<1` instead of pinning `==0.26.0`, so
  hosts resolving either 0.26.0 or 0.27.0 can consume the same release.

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
