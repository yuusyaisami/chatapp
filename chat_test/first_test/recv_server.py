import socket

# シンプルな TCP 受信サーバー
# - 指定したホスト/ポートで待ち受け、クライアントから来た接続を受け取ってデータを標準出力に表示する
# - `SO_REUSEADDR` をセットしてサーバーを素早く再起動できるようにする
# - 接続ごとに `accept()` で接続ハンドラを得て、`recv()` をループして受信を続ける
# - `recv()` が空バイト列を返したら切断と判断して接続を閉じる
HOST = "0.0.0.0"
PORT = 5000

def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        # 再利用可能なアドレスオプションをセット
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen(5)
        print(f"[server] listening on {HOST}:{PORT}")

        while True:
            conn, addr = s.accept()
            print(f"[server] connected: {addr}")
            with conn:
                while True:
                    data = conn.recv(4096)
                    if not data:
                        print("[server] disconnected")
                        break
                    print(data.decode("utf-8", errors="replace"), end="")

if __name__ == "__main__":
    main()

# python3 chat_test/first_test/recv_server.py      <-これでサーバー起動できるよ

# ss -lntp | grep 5000      <-これでポート確認できるよ