# Playlist Rotator

iPhone のプレイリスト・アルバムを再生回数をもとに均等にローテーションするための Web API です。再生回数の最も少ないプレイリストからランダムに選択し、均等な再生を実現します。

## 前提条件・構成

### iPhone 側の前提

1. **Apple Music サブスクリプション**
   - Apple Music でプレイリスト・アルバムが利用可能

2. **既存のショートカット構成**
   - プレイリスト/アルバム再生用のショートカットが作成済み
   - それらがフォルダにまとめられている
   - 各ショートカットは特定のプレイリスト/アルバムを再生する

3. **新規作成が必要なショートカット**
   - プレイリスト一覧初期化用（フォルダ内ショートカット名一覧をPOST）
   - ランダム選択・再生用（APIからおすすめを取得して該当ショートカット実行）

### インフラ要件

1. **Raspberry Pi 4**
   - 常時起動
   - インターネット接続
   - Debian 12 (bookworm) または Ubuntu 20.04+

2. **ネットワーク接続**
   - Tailscale VPN などで iPhone と Raspberry Pi を接続
   - または同一 LAN 内での接続

## 機能

- 複数のカテゴリ（chill、jazz、rock など）でプレイリストを管理
- 再生回数の最も少ないプレイリストからランダム選択
- 再生回数の自動カウントアップ
- プレイリスト更新時の自動削除（リストに含まれないものを削除）
- 統計情報の取得
- iPhone ショートカットとの連携に最適化

## セットアップ

### 開発環境

```bash
# uv のインストール（未インストールの場合）
curl -LsSf https://astral.sh/uv/install.sh | sh

# 依存関係のインストール
uv sync

# サーバー起動（開発用）
uv run python app.py

# サーバー起動（本番用）
uv run python app_production.py
```

### テスト実行

```bash
# 全テスト実行
uv run pytest

# カバレッジ付きテスト実行
uv run pytest --cov=app

# 詳細出力でテスト実行
uv run pytest -v

# 特定のテストクラスのみ実行
uv run pytest test_app.py::TestPlaylistRecommendation

# 失敗したテストのみ再実行
uv run pytest --lf
```

## API エンドポイント

### 1. プレイリスト初期化・更新

**iPhone ショートカット専用形式（自動削除機能付き）:**
```bash
POST /playlists/{category}
Content-Type: application/json

{
  "playlists": "Chill Mix 1\nChill Mix 2\nChill Mix 3"
}
```

- リストに含まれないプレイリストは自動削除
- 新しいプレイリストは自動追加

**例:**
```bash
curl -X POST http://raspberrypi:5000/playlists/chill \
  -H "Content-Type: application/json" \
  -d '{"playlists": "Chill Mix 1\nChill Mix 2\nChill Mix 3"}'
```

### 2. おすすめプレイリスト取得

**GET（プレイリスト名のみ、iPhone ショートカット専用）:**
```bash
GET /playlists/{category}/recommend
```

**例:**
```bash
curl http://raspberrypi:5000/playlists/chill/recommend
```

**レスポンス:**
```
Chill Mix 1
```

### 3. 統計情報取得

```bash
GET /playlists/{category}/stats
```

**例:**
```bash
curl http://raspberrypi:5000/playlists/chill/stats
```

**レスポンス:**
```json
{
  "category": "chill",
  "total_playlists": 3,
  "total_plays": 5,
  "min_plays": 1,
  "max_plays": 2,
  "avg_plays": 1.67
}
```

### 4. プレイリスト一覧取得

```bash
GET /playlists/{category}
```

### 5. カテゴリ一覧取得

```bash
GET /categories
```

### 6. ヘルスチェック

```bash
GET /health
```

## カテゴリ名のルール

- 英数字、ハイフン（`-`）、アンダースコア（`_`）のみ使用可能
- 50文字以内
- 空文字は不可

**OK:** `chill`, `jazz-classics`, `workout_music`, `study2024`  
**NG:** `chill music`, `café-jazz`, `rock&roll`

## Raspberry Pi デプロイ

### 前提条件

- Raspberry Pi 4 (推奨)
- Debian 12 (bookworm) または Ubuntu 20.04+
- SSH アクセス権限
- uv パッケージマネージャー

### デプロイ手順

#### 1. SSH 鍵設定（初回のみ）

**Windows:**
```powershell
# SSH 鍵生成
ssh-keygen -t rsa -b 4096

# 公開鍵をコピー
type $env:USERPROFILE\.ssh\id_rsa.pub | ssh user@raspberrypi "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"

# 権限設定
ssh user@raspberrypi "chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys"
```

#### 2. uv インストール（Raspberry Pi 側）

```bash
ssh user@raspberrypi
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.local/bin/env
```

#### 3. 自動デプロイ実行

**Windows PowerShell:**
```powershell
.\deploy\deploy-windows.ps1 -RaspberryPiHost raspberrypi -Username user
```

または IP アドレス指定:
```powershell
.\deploy\deploy-windows.ps1 -RaspberryPiHost 192.168.1.100 -Username user
```

#### 4. 動作確認

```bash
# サービス状態確認
ssh user@raspberrypi "sudo systemctl status playlist-rotator"

# API テスト
curl -X POST http://raspberrypi:5000/playlists/chill \
  -H "Content-Type: application/json" \
  -d '{"playlists": "Test Mix 1\nTest Mix 2"}'

curl http://raspberrypi:5000/playlists/chill/recommend
```

## iPhone ショートカット設定

### 1. プレイリスト初期化ショートカット

**目的:** フォルダ内の既存ショートカット名一覧を API に送信してプレイリストを初期化

**設定手順:**
1. 「ショートカット」アプリを開く
2. 「自動化」または「マイショートカット」で新規作成
3. 以下のアクションを追加:

**アクション構成:**
```
1. [プレイリストフォルダから名前一覧を取得]
   - 「フォルダからショートカットを取得」
   - 目的のプレイリストフォルダを指定

2. [API リクエスト送信]
   - 「URL の内容を取得」
   - URL: http://raspberrypi:5000/playlists/chill
   - メソッド: POST
   - 本文: テキスト
     - JSON 形式:
       - キー: playlists
       - 値: [マイショートカット]（上記で取得したショートカット一覧）
```

### 2. ランダム再生ショートカット

**目的:** API からおすすめプレイリストを取得し、該当するショートカットを実行

**アクション構成:**
```
1. [おすすめプレイリスト取得]
   - 「URL の内容を取得」
   - URL: http://raspberrypi:5000/playlists/chill/recommend
   - メソッド: GET

2. [該当ショートカット実行]
   - 「ショートカットを実行」
   - ショートカット: [URL の内容]（上記で取得したプレイリスト名）
```

### 3. ネットワーク設定

**Tailscale VPN 使用の場合:**
```
URL例: http://100.64.0.100:5000/playlists/chill/recommend
```

**ローカル LAN の場合:**
```
URL例: http://192.168.1.100:5000/playlists/chill/recommend
```

## プロジェクト構成

```
playlist_rotator/
├── app.py                    # 開発用アプリケーション
├── app_production.py         # 本番用アプリケーション
├── test_app.py              # テストスイート
├── pyproject.toml           # uv プロジェクト設定
├── uv.lock                  # 依存関係ロックファイル
├── pytest.ini              # pytest 設定
├── CLAUDE.md               # 開発者向けドキュメント
├── deploy/                  # デプロイ設定
│   ├── deploy-windows.ps1   # Windows デプロイスクリプト
│   ├── SSH-SETUP.md        # SSH 設定ガイド
│   └── playlist-rotator.service # systemd サービス設定
├── data/                    # データディレクトリ（自動作成）
│   ├── chill.json
│   ├── jazz.json
│   └── ...
└── README.md
```

## 使用例・ワークフロー

### 1. 初期セットアップ

1. Raspberry Pi に API デプロイ
2. iPhone に初期化ショートカット作成
3. iPhone にランダム再生ショートカット作成
4. 既存のプレイリスト再生ショートカットをフォルダに整理

### 2. 日常の使用

1. **新しいプレイリストを追加した場合:**
   - プレイリスト用ショートカット作成
   - フォルダに配置
   - 初期化ショートカットを実行（自動で API に反映）

2. **ランダム再生:**
   - ランダム再生ショートカットを実行
   - API が最も再生回数の少ないプレイリストから選択
   - 該当するショートカットが自動実行され Apple Music で再生開始

3. **統計確認:**
   - Web ブラウザで `http://raspberrypi:5000/playlists/chill/stats` にアクセス

## トラブルシューティング

### API 接続エラー

```bash
# Raspberry Pi サービス確認
ssh user@raspberrypi "sudo systemctl status playlist-rotator"

# ログ確認
ssh user@raspberrypi "sudo journalctl -u playlist-rotator -f"

# ネットワーク確認
ping raspberrypi
```

### テスト失敗時

```bash
# 詳細なエラー情報表示
uv run pytest -v --tb=long

# 最初の失敗で停止
uv run pytest -x
```

### データファイル確認

```bash
# ローカル
ls -la data/
cat data/chill.json

# Raspberry Pi
ssh user@raspberrypi "ls -la /srv/playlist-rotator/data/"
```

## セキュリティ考慮事項

- VPN（Tailscale など）経由でのアクセス推奨
- プライベートネットワーク内での運用推奨
- API に認証機能は含まれていません（信頼できるネットワーク前提）

## ライセンス

MIT License