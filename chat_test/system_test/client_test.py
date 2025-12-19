import asyncio
import sys
import os
from colorama import init, Fore, Style
# このファイルから見て2階層上をプロジェクトルートと見なして sys.path に追加
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from core.tcp import TcpClient
from core.profile import ProfileStore, ProfileCommand
init(autoreset=True)

async def main():
    # ユーザープロファイルを読み込む（なければ新規作成）
    profile = ProfileStore().load_or_create(default_name="macar")
    cli = TcpClient()
    # 接続する
    conn = await cli.connect("127.0.0.1", 5000)
    # helloコマンドは自分の登録データです。nameで表示名も送れます t: コマンド名, user_id: ユーザーID, name: 表示名, prefs: ユーザープリファレンス
    await conn.send({
        "t": "hello",
        ProfileCommand.USERID: profile.user_id,
        ProfileCommand.NAME: f"{Fore.GREEN}{profile.display_name}{Style.RESET_ALL}",
        ProfileCommand.PREFS: profile.prefs,
    })
    # jsonメッセージを送信する
    await conn.send({"t": "msg", "text": f"clientしか{Fore.RED}聞こえない{Style.RESET_ALL}"})
    await asyncio.sleep(0.2)
    await cli.close()

asyncio.run(main())

# python3 chat_test/system_test/client_test.py      <-これでクライアント実行できるよ

# python3 chatapp/chat_test/system_test/client_test.py