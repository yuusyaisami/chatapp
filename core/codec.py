# chatapp/core/codec.py
from __future__ import annotations
import json
from typing import Any, Dict

class JsonLineCodec:
    """
    1メッセージ = 1行(JSON)。
    - TCP はストリームなのでメッセージ境界を保持しない。改行で区切る (JSON Lines) アプローチを使う。
    - 受信時は行の末尾の改行を取り除き、JSON を復元する。
    - 注意: 受信行の長さに制限がないとメモリを大量に消費する可能性があるため、現実的には
      上位でメッセージサイズの検査や制限を追加することが推奨されます。
    """
    def encode(self, msg: Dict[str, Any]) -> bytes:
        line = json.dumps(msg, ensure_ascii=False, separators=(",", ":"))
        return (line + "\n").encode("utf-8")

    def decode_line(self, line: bytes) -> Dict[str, Any]:
        s = line.decode("utf-8", errors="strict").rstrip("\r\n")
        return json.loads(s)
