#!/bin/bash
# Harry Command Assistant - Debian インストールスクリプト

set -e

echo "=== Harry Command Assistant インストール ==="

# 管理者権限チェック
if [ "$EUID" -eq 0 ]; then
    echo "このスクリプトは通常ユーザーで実行してください (sudoは自動で使用されます)"
    exit 1
fi

# システム依存関係のインストール
echo "システム依存関係をインストール中..."
sudo apt-get update
sudo apt-get install -y python3 python3-pip python3-tk python3-venv

# Python仮想環境の作成（オプション）
read -p "Python仮想環境を作成しますか？ (推奨) [y/N]: " create_venv
if [[ $create_venv =~ ^[Yy]$ ]]; then
    echo "仮想環境を作成中..."
    python3 -m venv venv
    source venv/bin/activate
    echo "仮想環境が作成されました"
    
    # 起動スクリプトを仮想環境対応に更新
    sed -i '/python3 main.py/i\
# 仮想環境をアクティベート\
if [ -d "venv" ]; then\
    source venv/bin/activate\
fi' run_harry.sh
fi

# Python依存関係のインストール
echo "Python依存関係をインストール中..."
pip3 install -r requirements.txt

# 設定ファイルのチェック
if [ ! -f "config.json" ]; then
    echo "config.jsonを作成しています..."
    cat > config.json << 'EOF'
{
    "OPENROUTER_API_KEY": "YOUR_OPENROUTER_API_KEY_HERE",
    "OPENROUTER_API_ENDPOINT": "https://openrouter.ai/api/v1/chat/completions",
    "model": "openai/gpt-4o-mini",
    "temperature": 0.7,
    "max_tokens": 1000,
    "history_file": "command_history.json",
    "max_history": 100
}
EOF
    echo "config.jsonが作成されました。APIキーを設定してください。"
fi

# デスクトップエントリのインストール（オプション）
read -p "デスクトップエントリを作成しますか？ [y/N]: " install_desktop
if [[ $install_desktop =~ ^[Yy]$ ]]; then
    mkdir -p ~/.local/share/applications
    cp harry.desktop ~/.local/share/applications/
    # パスを現在のディレクトリに更新
    sed -i "s|/home/suemitsu/APPLI/program/Harry|$(pwd)|g" ~/.local/share/applications/harry.desktop
    echo "デスクトップエントリがインストールされました"
fi

# システムワイドインストール（オプション）
read -p "システム全体にインストールしますか？ [y/N]: " system_install
if [[ $system_install =~ ^[Yy]$ ]]; then
    echo "システムワイドインストールには管理者権限が必要です..."
    sudo mkdir -p /opt/harry
    sudo cp -r * /opt/harry/
    sudo ln -sf /opt/harry/run_harry.sh /usr/local/bin/harry
    echo "システムワイドインストールが完了しました"
    echo "どこからでも 'harry' コマンドで起動できます"
fi

echo ""
echo "=== インストール完了 ==="
echo "以下の方法でHarryを起動できます:"
echo "1. ./run_harry.sh"
echo "2. python3 main.py"
echo "3. ./harry"
if [[ $install_desktop =~ ^[Yy]$ ]]; then
    echo "4. アプリケーションメニューから 'Harry Command Assistant'"
fi
if [[ $system_install =~ ^[Yy]$ ]]; then
    echo "5. ターミナルから 'harry' コマンド"
fi
echo ""
echo "注意: 初回起動前にconfig.jsonでAPIキーを設定してください"