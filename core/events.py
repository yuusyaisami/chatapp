# chatapp/core/events.py
from __future__ import annotations
import asyncio
import inspect
from collections import defaultdict
from typing import Any, Awaitable, Callable, DefaultDict, List

Handler = Callable[..., Any]

class EventEmitter:
    """
    - on(event, handler): ハンドラ登録
    - emit(event, ...): ハンドラ呼び出し（async handlerもOK）
    例外は握りつぶさず error イベントへ流す（ループを落とさない）
    """
    def __init__(self) -> None:
        self._handlers: DefaultDict[str, List[Handler]] = defaultdict(list)

    def on(self, event: str, handler: Handler) -> Handler:
        self._handlers[event].append(handler)
        return handler

    def off(self, event: str, handler: Handler) -> None:
        if event in self._handlers:
            self._handlers[event] = [h for h in self._handlers[event] if h is not handler]

    async def emit(self, event: str, *args: Any, **kwargs: Any) -> None:
        hs = list(self._handlers.get(event, []))
        for h in hs:
            try:
                r = h(*args, **kwargs)
                if inspect.isawaitable(r):
                    await r
            except Exception as e:
                # handler内例外で通信ループを落とさない
                if event != "error":
                    await self.emit("error", e, event, h)
