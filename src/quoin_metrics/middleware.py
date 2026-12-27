"""Raw-ASGI HTTP RED middleware with a bounded route-template label."""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable, MutableMapping, Sequence
from typing import Any

from quoin_metrics._constants import METRICS_PATH, UNMATCHED_ROUTE
from quoin_metrics.http import HttpMetrics

__all__ = ["MetricsMiddleware", "RouteResolver", "route_template"]

type Scope = MutableMapping[str, Any]
type Message = MutableMapping[str, Any]
type Receive = Callable[[], Awaitable[Message]]
type Send = Callable[[Message], Awaitable[None]]
type ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]
type RouteResolver = Callable[[Scope], str]


def route_template(scope: Scope) -> str:
    """Return the router's template for `scope`, or :data:`UNMATCHED_ROUTE`.

    Only `scope["route"].path` is read: a raw path, an id or any other
    user-supplied segment never becomes a label value.
    """
    route = scope.get("route")
    path = getattr(route, "path", None)
    if isinstance(path, str) and path:
        return path
    return UNMATCHED_ROUTE


class MetricsMiddleware:
    """Record HTTP RED metrics for one ASGI application.

    Raw ASGI rather than `BaseHTTPMiddleware` so streaming responses are
    untouched. Latency is time to first byte: it stops when
    `http.response.start` is sent, so a streamed body never skews the
    histogram. Non-HTTP scopes pass through unrecorded. Paths starting with a
    skip prefix (by default the scrape path) are not recorded.

    Recording failures are swallowed; application exceptions are not. An
    exception before the response starts is recorded as status 500 and then
    re-raised.

    The route label comes from ``route_resolver`` (default
    :func:`route_template`, which reads only ``scope["route"].path``). The
    resolver is called lazily when the request is recorded, inside the
    fail-open guard, so a host can supply its own bounded template resolver
    and a resolver failure never breaks the request.
    """

    def __init__(
        self,
        app: ASGIApp,
        metrics: HttpMetrics,
        *,
        skip_prefixes: Sequence[str] = (METRICS_PATH,),
        route_resolver: RouteResolver = route_template,
    ) -> None:
        self.app = app
        self.metrics = metrics
        self.skip_prefixes = tuple(prefix for prefix in skip_prefixes if prefix)
        self.route_resolver = route_resolver

    def _skipped(self, path: str) -> bool:
        return any(path.startswith(prefix) for prefix in self.skip_prefixes)

    def _record_safely(self, scope: Scope, status: int, started: float) -> None:
        try:
            self.metrics.record(
                str(scope.get("method") or ""),
                self.route_resolver(scope),
                status,
                time.perf_counter() - started,
            )
        except Exception:  # noqa: BLE001 - metrics degrade, requests still serve
            pass

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        if self._skipped(str(scope.get("path") or "")):
            await self.app(scope, receive, send)
            return

        started = time.perf_counter()
        recorded = False

        async def send_wrapper(message: Message) -> None:
            nonlocal recorded
            if message.get("type") == "http.response.start" and not recorded:
                recorded = True
                status = message.get("status")
                self._record_safely(scope, status if isinstance(status, int) else 500, started)
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception:
            if not recorded:
                recorded = True
                self._record_safely(scope, 500, started)
            raise
