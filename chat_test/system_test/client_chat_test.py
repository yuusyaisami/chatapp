import asyncio
import sys
import os
from prompt_toolkit import PromptSession
from prompt_toolkit.shortcuts import print_formatted_text
from prompt_toolkit.patch_stdout import patch_stdout
from prompt_toolkit.formatted_text import ANSI

from colorama import just_fix_windows_console, Fore, Style
just_fix_windows_console()   # init() の代わり。WSL/Linuxでは実質何もしない

# このファイルから見て2階層上をプロジェクトルートと見なして sys.path に追加
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from core.tcp import TcpCommand as tc
from core.tcp import TcpClient
from core.profile import ProfileStore, ProfileCommand

def ui_print(s: str) -> None:
    # prompt_toolkit と仲良くできる print
    print_formatted_text(ANSI(s))


async def main():
    # ユーザープロファイルを読み込む（なければ新規作成）
    profile = ProfileStore().load_or_create_with_key("macar", default_name="macar")
    cli = TcpClient()
    # プロンプト表示。入力が終わったら画面から消す
    session = PromptSession("> ", erase_when_done=True)
    
    log = {}  # 受信メッセージログ
    # 接続する
    conn = await cli.connect("127.0.0.1", 5000)

    # helloコマンドは自分の登録データです。nameで表示名も送れます t: コマンド名, user_id: ユーザーID, name: 表示名, prefs: ユーザープリファレンス
    # 自分の表示名はネットワーク上では無着色のプレーンテキストで送る
    # カラー表示は端末側で行う（送信時に色付き文字列をそのまま送ると、
    # 受信側で制御文字が文字化けすることがあるため）
    await conn.send({
        "t": "hello",
        ProfileCommand.USERID: profile.user_id,
        ProfileCommand.NAME: profile.display_name,
        ProfileCommand.PREFS: profile.prefs,
    })
    
    async def on_message(conn, msg):
        # Connection オブジェクトとメッセージ (dict) が渡される
        # 自分が送ったメッセージは表示しない（user_id で判定）
        #user_id = msg.get(ProfileCommand.USERID)
        #if user_id == profile.user_id:
        #    return

        cmd = msg.get(tc.CMD)
        if cmd == tc.MSG:
            version = msg.get("version", 0)
            if version in log:
                # 重複メッセージは無視
                return
            log[version] = msg
            # 送信者名を端末側で色付けして表示（ネットワーク上は無着色）
            ui_print(f"[{msg.get('from')}] {msg.get('text')}")
    async def on_close(_conn):
        ui_print(f"[system] disconnected")
        
    conn.on("message", on_message)
    conn.on("close", on_close)

    with patch_stdout():
        while True:
            try:
                line = await session.prompt_async(">") 
            except (EOFError, KeyboardInterrupt):
                line = "/quit"

            line = line.strip()
            if not line:
                continue
            if line in ("/quit", "/exit"):
                await cli.close()
                return

            # 送るメッセージ（プロトコルに合わせて）
            await conn.send({"t": "msg", "text": line})
            
asyncio.run(main())