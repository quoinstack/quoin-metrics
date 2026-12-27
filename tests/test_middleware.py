"""Raw-ASGI RED middleware semantics."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from types import SimpleNamespace
from typing import Any

import pytest
from prometheus_client import CollectorRegistry

from quoin_metrics import UNMATCHED_ROUTE, HttpMetrics, MetricsMiddleware, route_template

Scope = dict[str, Any]
Message = dict[str, Any]
Sent = list[Message]


def make_middleware(
    app: Callable[[Scope, Any, Any], Awaitable[None]],
    *,
    skip_prefixes: Sequence[str] = ("/metrics",),
    route_resolver: Callable[[Scope], str] = route_template,
) -> tuple[MetricsMiddleware, CollectorRegistry]:
    registry = CollectorRegistry()
    metrics = HttpMetrics("dispatch", registry)
    return (
        MetricsMiddleware(
            app,
            metrics,
            skip_prefixes=skip_prefixes,
            route_resolver=route_resolver,
        ),
        registry,
    )


async def invoke(middleware: MetricsMiddleware, scope: Scope) -> Sent:
    sent: Sent = []

    async def receive() -> Message:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: Message) -> None:
        sent.append(message)

    await middleware(scope, receive, send)
    return sent


def send_app(
    status: int = 200,
    *,
    after_start: Callable[[], Awaitable[None]] | None = None,
    raise_before_start: bool = False,
    raise_after_start: bool = False,
    starts: int = 1,
) -> Callable[[Scope, Any, Any], Awaitable[None]]:
    async def app(scope: Scope, receive: Any, send: Any) -> None:
        if raise_before_start:
            raise RuntimeError("before start")
        for _ in range(starts):
            await send({"type": "http.response.start", "status": status, "headers": []})
        if after_start is not None:
            await after_start()
        if raise_after_start:
            raise RuntimeError("after start")
        await send({"type": "http.response.body", "body": b"ok"})

    return app


def http_scope(path: str = "/api/v1/tasks/123", route: str | None = None) -> Scope:
    scope: Scope = {"type": "http", "method": "GET", "path": path}
    if route is not None:
        scope["route"] = SimpleNamespace(path=route)
    return scope


def test_records_route_template_not_raw_path() -> None:
    middleware, registry = make_middleware(send_app(), skip_prefixes=())

    asyncio.run(invoke(middleware, http_scope(route="/api/v1/tasks/{task_id}")))

    labels = {"method": "GET", "route": "/api/v1/tasks/{task_id}", "status": "200"}
    assert registry.get_sample_value("dispatch_http_requests_total", labels) == 1
    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": "/api/v1/tasks/123", "status": "200"},
        )
        is None
    )


def test_unmatched_requests_use_the_bounded_fallback() -> None:
    middleware, registry = make_middleware(send_app(), skip_prefixes=())

    asyncio.run(invoke(middleware, http_scope(path="/nope/123")))

    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": UNMATCHED_ROUTE, "status": "200"},
        )
        == 1
    )
    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": "/nope/123", "status": "200"},
        )
        is None
    )


def test_route_template_ignores_empty_scope_route() -> None:
    assert route_template(http_scope(route="")) == UNMATCHED_ROUTE
    assert route_template({"type": "http", "route": SimpleNamespace(path=None)}) == UNMATCHED_ROUTE


def test_metrics_scrape_is_skipped_by_default() -> None:
    middleware, registry = make_middleware(send_app())

    asyncio.run(invoke(middleware, http_scope(path="/metrics")))

    assert registry.get_sample_value("dispatch_http_requests_total") is None


def test_custom_skip_prefixes() -> None:
    middleware, registry = make_middleware(send_app(), skip_prefixes=("/internal",))

    asyncio.run(invoke(middleware, http_scope(path="/internal/health")))
    asyncio.run(invoke(middleware, http_scope(path="/api/x")))

    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": UNMATCHED_ROUTE, "status": "200"},
        )
        == 1
    )


def test_non_http_scopes_pass_through_unrecorded() -> None:
    called: list[str] = []

    async def app(scope: Scope, receive: Any, send: Any) -> None:
        called.append(scope["type"])

    middleware, registry = make_middleware(app)

    asyncio.run(invoke(middleware, {"type": "websocket", "path": "/ws"}))
    asyncio.run(invoke(middleware, {"type": "lifespan"}))

    assert called == ["websocket", "lifespan"]
    assert registry.get_sample_value("dispatch_http_requests_total") is None


def test_duration_is_time_to_first_byte(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = iter([10.0, 10.25, 99.0])
    monkeypatch.setattr("quoin_metrics.middleware.time.perf_counter", lambda: next(clock))
    middleware, registry = make_middleware(send_app(), skip_prefixes=())

    asyncio.run(invoke(middleware, http_scope(route="/x")))

    assert registry.get_sample_value(
        "dispatch_http_request_duration_seconds_sum", {"method": "GET", "route": "/x"}
    ) == pytest.approx(0.25)


def test_exception_before_response_start_records_500_and_reraises() -> None:
    middleware, registry = make_middleware(send_app(raise_before_start=True), skip_prefixes=())

    with pytest.raises(RuntimeError, match="before start"):
        asyncio.run(invoke(middleware, http_scope(route="/x")))

    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": "/x", "status": "500"},
        )
        == 1
    )


def test_exception_after_response_start_records_once_and_reraises() -> None:
    middleware, registry = make_middleware(
        send_app(status=201, raise_after_start=True), skip_prefixes=()
    )

    with pytest.raises(RuntimeError, match="after start"):
        asyncio.run(invoke(middleware, http_scope(route="/x")))

    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": "/x", "status": "201"},
        )
        == 1
    )
    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": "/x", "status": "500"},
        )
        is None
    )


def test_only_the_first_response_start_is_recorded() -> None:
    middleware, registry = make_middleware(send_app(starts=2), skip_prefixes=())

    asyncio.run(invoke(middleware, http_scope(route="/x")))

    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": "/x", "status": "200"},
        )
        == 1
    )


def test_missing_method_is_bounded_to_other() -> None:
    middleware, registry = make_middleware(send_app(), skip_prefixes=())
    scope = http_scope(route="/x")
    del scope["method"]

    asyncio.run(invoke(middleware, scope))

    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "OTHER", "route": "/x", "status": "200"},
        )
        == 1
    )


def test_recording_failure_never_breaks_the_request() -> None:
    class BrokenMetrics:
        def record(self, method: str, route: str, status: int, duration: float) -> None:
            raise RuntimeError("metrics down")

    sent: Sent = []

    async def receive() -> Message:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: Message) -> None:
        sent.append(message)

    middleware = MetricsMiddleware(send_app(), BrokenMetrics())  # type: ignore[arg-type]

    asyncio.run(middleware(http_scope(route="/x"), receive, send))

    assert [message["type"] for message in sent] == [
        "http.response.start",
        "http.response.body",
    ]


def test_default_resolver_is_route_template_and_matches_explicit_default() -> None:
    default, default_registry = make_middleware(send_app(), skip_prefixes=())
    explicit, explicit_registry = make_middleware(
        send_app(), skip_prefixes=(), route_resolver=route_template
    )
    assert default.route_resolver is route_template

    asyncio.run(invoke(default, http_scope(route="/api/v1/tasks/{task_id}")))
    asyncio.run(invoke(explicit, http_scope(route="/api/v1/tasks/{task_id}")))

    labels = {"method": "GET", "route": "/api/v1/tasks/{task_id}", "status": "200"}
    assert default_registry.get_sample_value("dispatch_http_requests_total", labels) == 1
    assert explicit_registry.get_sample_value("dispatch_http_requests_total", labels) == 1


def test_default_resolver_keeps_unmatched_fallback() -> None:
    middleware, registry = make_middleware(send_app(), skip_prefixes=())

    asyncio.run(invoke(middleware, http_scope(path="/raw/123")))

    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": UNMATCHED_ROUTE, "status": "200"},
        )
        == 1
    )


def test_custom_route_resolver_supplies_the_label() -> None:
    def resolver(scope: Scope) -> str:
        return "/custom/{template}"

    middleware, registry = make_middleware(send_app(), skip_prefixes=(), route_resolver=resolver)

    asyncio.run(invoke(middleware, http_scope(route="/ignored/{x}")))

    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": "/custom/{template}", "status": "200"},
        )
        == 1
    )
    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": "/ignored/{x}", "status": "200"},
        )
        is None
    )


def test_route_resolver_runs_once_at_recording_time_after_app_routing() -> None:
    calls: list[Scope] = []

    def resolver(scope: Scope) -> str:
        calls.append(scope)
        return route_template(scope)

    async def routing_app(scope: Scope, receive: Any, send: Any) -> None:
        scope["route"] = SimpleNamespace(path="/late/{task_id}")
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    middleware, registry = make_middleware(routing_app, skip_prefixes=(), route_resolver=resolver)
    scope = http_scope(path="/api/v1/tasks/123")

    asyncio.run(invoke(middleware, scope))

    assert len(calls) == 1
    assert calls[0] is scope
    assert (
        registry.get_sample_value(
            "dispatch_http_requests_total",
            {"method": "GET", "route": "/late/{task_id}", "status": "200"},
        )
        == 1
    )


def test_route_resolver_is_not_called_for_skipped_or_non_http_scopes() -> None:
    calls: list[str] = []

    def resolver(scope: Scope) -> str:
        calls.append(str(scope.get("type")))
        return "/never"

    middleware, registry = make_middleware(
        send_app(), skip_prefixes=("/metrics",), route_resolver=resolver
    )

    asyncio.run(invoke(middleware, http_scope(path="/metrics")))
    asyncio.run(invoke(middleware, {"type": "lifespan"}))

    assert calls == []
    assert registry.get_sample_value("dispatch_http_requests_total") is None


def test_route_resolver_failure_is_fail_open() -> None:
    def broken(scope: Scope) -> str:
        raise RuntimeError("resolver down")

    middleware, registry = make_middleware(send_app(), skip_prefixes=(), route_resolver=broken)

    sent = asyncio.run(invoke(middleware, http_scope(route="/x")))

    assert [message["type"] for message in sent] == [
        "http.response.start",
        "http.response.body",
    ]
    assert registry.get_sample_value("dispatch_http_requests_total") is None


def test_route_resolver_failure_does_not_mask_application_exception() -> None:
    def broken(scope: Scope) -> str:
        raise RuntimeError("resolver down")

    middleware, registry = make_middleware(
        send_app(raise_before_start=True), skip_prefixes=(), route_resolver=broken
    )

    with pytest.raises(RuntimeError, match="before start"):
        asyncio.run(invoke(middleware, http_scope(route="/x")))

    assert registry.get_sample_value("dispatch_http_requests_total") is None
