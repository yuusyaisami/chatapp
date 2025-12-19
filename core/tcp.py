# chatapp/core/tcp.py
from __future__ import annotations
import asyncio
from dataclasses import dataclass, field
from typing import Dict, Optional, Set, Any
import itertools
from .connection import Connection

# 低レイヤーの TCP サーバ/クライアント用ユーティリティ
# - TcpServer は asyncio.start_server によって接続を受け付け、Connection を生成して管理する
# - 接続イベント（connect/disconnect/error）は EventEmitter を通じて伝播される
# - Connection は内部で受信ループを起動し、message イベントを発行する
# - イベントは非同期で呼ばれるため、エラーをうまく扱ってループを落とさない設計にしている

class TcpEvent:
    CONNECT = "connect"
    DISCONNECT = "disconnect"
    ERROR = "error"
    MESSAGE = "message"
class TcpCommand:
    CMD = "t"
    HELLO = "hello"
    MSG = "msg"
class TcpServer:
    def __init__(self) -> None:
        self._server: Optional[asyncio.AbstractServer] = None
        self.connections: Set[Connection] = set()

        # events:
        # - "connect"(conn)
        # - "disconnect"(conn)
        # - "error"(exc, where)
        self.events = Connection.__bases__[0]()  # ダミー回避用（使わない）
        # ↑やらない。普通に EventEmitter を使う
        from .events import EventEmitter
        self.events = EventEmitter()
    # イベントハンドラ登録
    def on(self, event: str, handler):
        return self.events.on(event, handler)
    # サーバー開始
    async def start(self, host: str, port: int) -> None:
        self._server = await asyncio.start_server(self._on_client, host, port)
    # すべての接続にメッセージを送信（ブロードキャスト）
    # - 各接続への送信は個別に扱い、1つの失敗が全体を止めないようにする
    # - 送信は並列に行って、遅いクライアントが他に影響しないようにする
    async def broadcast(self, msg: Dict[str, Any]) -> None:
        tasks = []
        for c in list(self.connections):
            async def _send(c=c):
                try:
                    await c.send(msg)
                except Exception as e:
                    # 個別の送信エラーは error イベントで通知するが、ブロードキャストは継続
                    await self.events.emit("error", e, "broadcast")
            tasks.append(asyncio.create_task(_send()))
        if tasks:
            # return_exceptions=True にして個別の例外がここで再スローされないようにする
            await asyncio.gather(*tasks, return_exceptions=True)
    # 特定の接続にメッセージを送信
    async def send(self, conn: Connection, msg: Dict[str, Any]) -> None:
        await conn.send(msg)
    # サーバーを永続的に実行
    async def serve_forever(self) -> None:
        if self._server is None:
            raise RuntimeError("server not started")
        async with self._server:
            await self._server.serve_forever()
    # サーバー停止
    async def stop(self) -> None:
        if self._server:
            self._server.close()
            await self._server.wait_closed()
        for c in list(self.connections):
            await c.close()
        self.connections.clear()

    async def _on_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        # 新しいクライアント接続が確立されると asyncio がこのコールバックを呼ぶ
        # - Connection を作成して集合に登録
        # - close/error を監視するハンドラをセットする
        # - conn.start() で読み取りタスクをバックグラウンドで起動してから connect イベントを通知
        conn = Connection(reader, writer)
        self.connections.add(conn)

        conn.on("close", lambda c: self._on_close(c))
        conn.on("error", lambda e, where, h: self.events.emit("error", e, where))

        # 読み取りループを開始
        conn.start()
        # 接続イベントを同期的に await して、ハンドラが async 関数であればここで待つ
        await self.events.emit("connect", conn)
        # 接続が閉じられるまで待機（close イベントで終了する）
        await conn.wait_closed()

    def _on_close(self, conn: Connection) -> None:
        if conn in self.connections:
            self.connections.remove(conn)
        # disconnectイベントはasyncなので fire-and-forget
        asyncio.create_task(self.events.emit("disconnect", conn))


class TcpClient:
    def __init__(self) -> None:
        self.conn: Optional[Connection] = None

    async def connect(self, host: str, port: int) -> Connection:
        reader, writer = await asyncio.open_connection(host, port)
        self.conn = Connection(reader, writer)
        self.conn.start()
        return self.conn

    async def close(self) -> None:
        if self.conn:
            await self.conn.close()
            self.conn = None
@dataclass
class Session:
    user_id: Optional[str] = None
    display_name: str = "guest"
    prefs: Dict[str, Any] = field(default_factory=dict)
    authed: bool = False  # hello 済みフラグ

class Hub:
    def __init__(self):
        self._sessions_by_conn: Dict[object, Session] = {}
        self._guest_seq = itertools.count(1)

    def on_connect(self, conn):
        s = Session(display_name=f"guest{next(self._guest_seq)}")
        self._sessions_by_conn[conn] = s

    def on_disconnect(self, conn):
        self._sessions_by_conn.pop(conn, None)

    async def on_message(self, conn, msg: dict):
        s = self._sessions_by_conn.get(conn)
        if s is None:
            return

        t = msg.get("t")
        if t == "hello":
            # ここで「conn ↔ user_id」を確定させる
            user_id = str(msg.get("user_id", ""))
            name = str(msg.get("name", ""))

            if not user_id:
                await conn.send({"t":"err","code":"BAD_HELLO","text":"missing user_id"})
                return

            s.user_id = user_id
            s.display_name = name or s.display_name
            s.prefs = dict(msg.get("prefs", {}))
            s.authed = True

            # 例: join通知など
            # await self.broadcast({"t":"system","text":f"{s.display_name} joined"})
            return

        if not s.authed:
            await conn.send({"t":"err","code":"NEED_HELLO","text":"send hello first"})
            return

        if t == "msg":
            text = str(msg.get("text", ""))
            # 以降の処理で user_id/name を使える
            # await self.broadcast({"t":"chat","from": s.display_name, "text": text})
            return