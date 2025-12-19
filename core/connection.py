# chatapp/core/connection.py
from __future__ import annotations
import asyncio
from typing import Any, Dict, Optional

from .events import EventEmitter
from .codec import JsonLineCodec

# 定数の定義です。
# asyncio が StreamReader/Writer でソケットを抽象化しています。


class Connection:
    """
    アプリは recv/readline を触らない。
    - conn.on("message", handler)
    - await conn.send({...})
    """
    def __init__(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        codec: Optional[JsonLineCodec] = None,
    ) -> None:
        self.reader = reader
        self.writer = writer
        self.codec = codec or JsonLineCodec()
        self.events = EventEmitter()

        self._task: Optional[asyncio.Task] = None
        self._closed = asyncio.Event()
        self._send_lock = asyncio.Lock()
        self.state: dict[str, Any] = {}

    def on(self, event: str, handler):
        return self.events.on(event, handler)

    def peer(self) -> str:
        p = self.writer.get_extra_info("peername")
        return str(p)

    def get_name(self) -> str:
        return self.state.get("name", self.peer())

    def start(self) -> None:
        if self._task is not None:
            return
        self._task = asyncio.create_task(self._read_loop())

    async def wait_closed(self) -> None:
        await self._closed.wait()

    async def close(self) -> None:
        # 読み取りタスク停止
        if self._task is not None:
            self._task.cancel()
        # writer close
        try:
            self.writer.close()
            await self.writer.wait_closed()
        except Exception:
            pass
        self._closed.set()

    async def send(self, msg: Dict[str, Any]) -> None:
        # メッセージをバイト列にエンコードして送信する
        # - 他のコルーチンから同時に send() が呼ばれた場合にデータが混ざらないようロックを取る
        # - writer.write はデータをユーザ空間のバッファに入れるだけで、OS へ送信されるのは非同期
        # - await writer.drain() は送信バッファが大きくならないようフロー制御のために待機する
        data = self.codec.encode(msg)
        async with self._send_lock:
            self.writer.write(data)
            await self.writer.drain()

    async def _read_loop(self) -> None:
        try:
            while True:
                # StreamReader.readline は '\n' が来るまで読む。ここが実際の受信点（低レイヤ）
                # - 長い行が来るとメモリに読み込まれるため、上位でサイズ制限や検証を行うべき
                # - ここでは 1 行単位で JSON を復元してイベントに渡す
                line = await self.reader.readline()  # ここが“受信”ブラックボックス, 開発者は触らない
                if not line:
                    # 空バイト列はリモートのクローズを意味する
                    break
                try:
                    # デコードに失敗した場合は error イベントだけ通知して接続は継続する
                    msg = self.codec.decode_line(line)
                except Exception as e:
                    await self.events.emit("error", e, "decode", None)
                    continue
                # メッセージ受信イベントを発火（ハンドラは async をサポート）
                await self.events.emit("message", self, msg)

        except asyncio.CancelledError:
            # タスクキャンセルは正常なシャットダウン手段
            pass
        except Exception as e:
            # ループ内のその他例外は error イベントへ通知
            await self.events.emit("error", e, "read_loop", None)
        finally:
            # close イベントを発火して、クローズ処理へ移行
            await self.events.emit("close", self)
            self._closed.set()
            try:
                # writer を閉じて TCP コネクションを解放する
                self.writer.close()
                await self.writer.wait_closed()
            except Exception:
                pass
