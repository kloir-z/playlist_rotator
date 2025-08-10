# SSH Key Setup for Automatic Deployment

## Windows側での設定

1. SSH鍵ペアを生成（まだない場合）:
```powershell
ssh-keygen -t rsa -b 4096 -C "your_email@example.com"
# Enterを押してデフォルト場所に保存: C:\Users\YourUsername\.ssh\id_rsa
```

2. 公開鍵をRaspberry Piに送信:
```powershell
# 方法1: ssh-copy-idが使える場合
ssh-copy-id pi@raspberrypi.local

# 方法2: 手動でコピー
type $env:USERPROFILE\.ssh\id_rsa.pub | ssh pi@raspberrypi.local "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

## Raspberry Pi側での設定

SSH接続して以下を実行:

```bash
# ファイルの権限を正しく設定
chmod 700 ~/.ssh
chmod 600 ~/.ssh/authorized_keys

# SSHDの設定確認（通常は変更不要）
sudo nano /etc/ssh/sshd_config
# 以下の設定が有効になっていることを確認:
# PubkeyAuthentication yes
# AuthorizedKeysFile .ssh/authorized_keys

# SSHDを再起動（設定変更した場合のみ）
sudo systemctl restart ssh
```

## 接続テスト

Windows PowerShellで:
```powershell
ssh pi@raspberrypi.local "echo 'SSH key authentication working!'"
```

パスワード入力なしで接続できれば成功です。

## デプロイメント実行

VSCodeで:
1. `Ctrl+Shift+P` → "Tasks: Run Task"
2. "Deploy to Raspberry Pi" を選択
3. ホスト名とユーザー名を入力

または:
1. `Ctrl+Shift+P` → "Tasks: Run Task"  
2. "Test and Deploy" を選択（テスト実行後にデプロイ）