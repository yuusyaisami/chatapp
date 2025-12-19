import argparse
import socket
import sys

# 単純な TCP クライアント
# - 引数で送信先ホストとポート、送信メッセージを指定する
# - 送信メッセージの末尾に改行を付けて送る（サーバーが行単位で扱いやすくするため）
# - `socket.create_connection` のコンテキストマネージャで接続を作成し、`sendall` で UTF-8 バイト列を送信する
# - コネクションは with ブロックを抜けると自動でクローズされ、タイムアウトは 5 秒に設定
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--msg", default="hello from client\n")
    args = ap.parse_args()

    payload = args.msg
    if not payload.endswith("\n"):
        payload += "\n"

    with socket.create_connection((args.host, args.port), timeout=5) as s:
        s.sendall(payload.encode("utf-8"))
    print("[client] sent")

if __name__ == "__main__":
    main()

# python3 chat_test/first_test/send_client.py --host <windowsのIPアドレス> --port 5000 --msg "clientしか聞こえない"        <- これで送信できるよ
# 現在のディレクトリが chatapp であることを想定しています

# もしWindowsに送信するのではなく、wsl内だけで試したい場合は、localhostを指定してください
# python3 chatapp/chat_test/first_test/send_client.py --host 127.0.0.1 --port 5000 --msg "WSL内テスト"

# 192.168.11.13

#  python3 chat_test/first_test/send_client.py --host 192.168.11.13 --port 5000 --msg "clientしか聞こえない"