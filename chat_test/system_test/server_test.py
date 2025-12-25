import asyncio
import os
import sys
import random
from colorama import init, Fore, Style
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from core.tcp import TcpServer
from core.tcp import TcpCommand as tc
from core.tcp import TcpEvent as te
from core.profile import ProfileStore
from core.profile import ProfileCommand as ps
init(autoreset=True)
# ここではサーバーを起動し、クライアントからの接続とメッセージを処理します。
# 簡易的なユーザー登録も行うことができます。 これをベースにチャットサーバーなどを作成できます。

async def main():
    server = TcpServer()
    init()
    msg_version = 1 # メッセージログのバージョン
    log = {}  # メッセージログ 
    server_name = f"{Fore.MAGENTA}Server{Style.RESET_ALL}"

    async def on_connect(conn):
        nonlocal msg_version
        print(f"[{server_name}] connect:", conn.peer())
        # 新しく接続したクライアントに過去のメッセージログを送信するなんてこともできる
        #for v in sorted(log.keys()):
        #    await conn.send(log[v])
        
        

    async def on_disconnect(conn):
        nonlocal msg_version
        
        # 接続が切れた
        print(f"[{server_name}] disconnect: {conn.peer()}")
        # 出力用のメッセージは別名 (out) にして元の受信メッセージを上書きしない
        user_name = conn.get_name()
        random_texts = [f"{user_name} さんが去りました。", 
                        f"{user_name} が退出しました。", 
                        f"{user_name} が消えたぞー。",
                        f"{user_name} がいなくなりました。",
                        f"{user_name} はもういません。",
                        f"{user_name} ...",
                        f"{user_name} は去った。",
                            f"{user_name} がやっと去りました。",
                            f"{user_name} が旅立ちました。"
                                ]
        await send_message_broadcast( tc.MSG, server_name, conn, random.choice(random_texts))
        

    async def on_error(exc, where):
        print(f"[{server_name}] error: {where}", exc)

    # 受信はここだけで処理する
    async def on_message(conn, msg):
        # `msg_version` は外側のスコープで定義されているため、ここで更新するには nonlocal を宣言する
        nonlocal msg_version

        cmd = msg.get(tc.CMD)
        if cmd == tc.HELLO:
            # ユーザーを登録する
            conn.state[ps.USERID] = msg.get(ps.USERID)
            conn.state[ps.NAME] = msg.get(ps.NAME)
            user_name = conn.get_name()
            
            # 歓迎メッセージを全員に送信
            random_texts = [f"ようこそ {user_name} さん!", 
                            f"{user_name} が来たぞー!", 
                            f"{user_name} が参加しました!",
                            f"{user_name} さん、こんにちは!",
                            f"{user_name} です、不束者ですがよろしくお願いします!",
                            f"{user_name} が入室しました!",
                            f"{user_name} 参上！",
                            f"いけしゃあしゃあと{user_name} さんが現れた！",
                            f"{user_name} さんが到着しました！",
                            f"{user_name} ... 来たんだ"
                            ]
            await send_message_broadcast(tc.MSG, server_name, conn, f"{random.choice(random_texts)}")
        elif cmd == tc.MSG:
            # メッセージ受信
            print(f"[{conn.get_name()}] ", msg.get("text"))
            
            await send_message_broadcast(tc.MSG, conn.get_name(), conn, msg.get("text"))

    server.on(te.CONNECT, on_connect)
    server.on(te.DISCONNECT, on_disconnect)
    server.on(te.ERROR, on_error)

    await server.start("0.0.0.0", 5000)
    print(f"[{server_name}] listening 0.0.0.0:5000")
    # 接続者ごとにon_messageを登録したいため
    async def attach(conn):
        conn.on(te.MESSAGE, on_message)

    server.on(te.CONNECT, attach)

    await server.serve_forever()
    
    
    
    # helpermethod
    # 全員の表示名を取得
    def get_all_user_names() -> list[str]:
        names = []
        for c in server.connections:
            name = c.get_name()
            if name:
                names.append(name)
        return names
    
    # サーバー停止処理
    async def shutdown():
        print(f"[{server_name}] shutting down...")
        await server.close()
    
    async def send_message_broadcast(cmd, from_name, conn, text):
        nonlocal msg_version
        msg_version += 1
        out = {
            "t": cmd,
            "version": msg_version,
            "from": from_name,
            ps.USERID: conn.state.get(ps.USERID),
            "text": text,
        }
        log[msg_version] = out
        if len(log) > 100:
            # ログは100件まで保持
            oldest = min(log.keys())
            del log[oldest]
        await server.broadcast(out)
        
    async def send_message_to_user_by_name(user_name: str, cmd, from_name, text):
        nonlocal msg_version
        msg_version += 1
        out = {
            "t": cmd,
            "version": msg_version,
            "from": from_name,
            "text": text,
        }
        for c in server.connections:
            if c.get_name() == user_name:
                await c.send(out)
                print(f"[{server_name}] sent message to {user_name}")
                return
        print(f"[{server_name}] user {user_name} not found.")

        
    # 会話内容をCsvに保存する
    async def save_chat_log_csv_in_server(file_path: str):
        import csv
        with open(file_path, mode='w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['version', 'from', 'text']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for v in sorted(log.keys()):
                msg = log[v]
                writer.writerow({
                    'version': msg.get('version'),
                    'from': msg.get('from'),
                    'text': msg.get('text')
                })
        print(f"[{server_name}] chat log saved to {file_path}")
        
    # 特定のユーザーを強制切断する
    async def disconnect_user_by_name(user_name: str):
        for c in server.connections:
            if c.get_name() == user_name:
                print(f"[{server_name}] disconnecting {user_name}...")
                await c.close()
                return
        print(f"[{server_name}] user {user_name} not found.")

asyncio.run(main())

# python3 chat_test/system_test/server_test.py      <-これでサーバー起動できるよ