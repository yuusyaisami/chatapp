# 概要
初めにポートプロキシありき...
まず Windows→WSL へのポートフォワードが必要です。
使用するポート番号は5000 (何でもよいです)

1. WSL内テスト：127.0.0.1:5000 で完結（portproxy不要）
2. 別PCから：WindowsIP経由になるので portproxy必要
今回は2で実装を試みます。

- WindowsではPortproxyを追加し、WSLとのポートフォワードをする必要がある
管理者権限あり
```bash
# wslのIPアドレスを取得しておく
wsl.exe -d Ubuntu hostname -I

# この三つは手打ちしてもよい(変数)
$Port = 5000
$Distro = "Ubuntu"
$wslIP = (wsl.exe -d $Distro hostname -I).Trim().Split(" ")[0]

# 二重登録を防ぐために delete
netsh interface portproxy delete v4tov4 listenaddress=0.0.0.0 listenport=$Port | Out-Null
# プロキシを追加 add
netsh interface portproxy add v4tov4 listenaddress=0.0.0.0 listenport=$Port connectaddress=$wslIP connectport=$Port
# 確認 show
netsh interface portproxy show v4tov4

# 5000/TCP の受信許可ルール追加
New-NetFirewallRule -DisplayName "WSL TCP 5000" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 5000 -ErrorAction SilentlyContinue | Out-Null

# ipv4
ipconfig

# 接続テスト
Test-NetConnection 127.0.0.1 -Port 5000
Test-NetConnection <WindowsのIPv4> -Port 5000


```
接続できなくなったら wsl hostname -I → portproxy再登録

プロキシ設定はおｋ

## 簡単な通信テスト
Textフォルダを参照し、send_client.pyとrecv_server.pyを閲覧
ソケットを直接使って送信を試みます

## 実際の通信を行う
asyncio が StreamReader/WriterでSocketを抽象化しているため
直接的な処理は行いません

system_text/server_testではaysncによる非同期処理により、
メッセージを受信する仕組みがあります。

## ファイルの種類ごとに説明
 - server_test.py
 サーバーのテストファイルですベース実装です、基本的に受け取ったデータを外部にブロードキャストしています。
 - client_test.py
 サーバーにデータを送信後、終了するコードです。非常に単純です。送信の仕方を学べます。
 - client_chat_test.py
 チャットのやり方を知りえます。サーバーと永続的な通信を行い、データを受け取ります(logを参加時に受け取りますが、順番が崩れるかもしれません)

## 今後やれそうなこと
1. /におけるコマンドの追加
　コードを記述するとき/exitでチャットを抜けられます。やり方次第ではほかのもいろんなやり方ができると思います！
  考えられるのは/nick(名前変更), /who(だれがいるか), /bomb(爆弾メッセージ)
2. room作成
  ルームを作って、/join room1みたいな感じで参加できても面白いでしょう。
2. ちょっとしたゲーム
  もしかしたら、簡単な通信ゲームができるかもしれません、難しいかもしれませんが、伝言ゲームぐらいならやれるかもしれません、例えば一部文字化けさせた文字をどれぐらい正しく、解読し、一周できるかなど
3. 暗号化
  実はすべてのJsonデータは全部平文で暗号化せず送っています。暗号化してみるのもいいかもしれません.
  サーバーとクライアントが同じキーを保有していないとできないでしょう。課題なら「共通鍵を手動配布」でも成立はしますね。
4. レート制限 / flood対策
  連投でサーバが死なないようにする.


## プロジェクトについて
大学の講義の一環で作ったシステムです。バージョンアップを期待するな！

## コード量（LOC）

2026-11-30時点の既定ブランチにあるGit管理下のソースファイルを `cloc 1.98` で集計しました。空行・コメント行、Markdown、設定・データ、ビルド出力は除外しています。生成C#はC#に合算しています。

| 言語 | コード行数 |
| --- | ---: |
| Python | 550 |

※LOCはコード行数であり、論理的な処理ステップ数とは異なります。
