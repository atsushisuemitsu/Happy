#!/bin/bash
# Harry Command Assistant 起動スクリプト

# スクリプトのディレクトリに移動
cd "$(dirname "$0")"

# 必要な依存関係をチェック
if ! command -v python3 &> /dev/null; then
    echo "エラー: Python3がインストールされていません"
    echo "以下のコマンドでインストールしてください:"
    echo "sudo apt-get update && sudo apt-get install python3 python3-pip python3-tk"
    exit 1
fi

# Tkinterのチェック
if ! python3 -c "import tkinter" 2>/dev/null; then
    echo "エラー: Python3-tkinterがインストールされていません"
    echo "以下のコマンドでインストールしてください:"
    echo "sudo apt-get install python3-tk"
    exit 1
fi

# pip依存関係のチェック
if [ -f "requirements.txt" ]; then
    echo "必要なPythonライブラリをチェック中..."
    python3 -c "
import sys
try:
    import requests
    import openai
    print('依存関係OK')
except ImportError as e:
    print(f'依存関係不足: {e}')
    print('pip install -r requirements.txt を実行してください')
    sys.exit(1)
"
    if [ $? -ne 0 ]; then
        echo "依存関係をインストールしますか? (y/n)"
        read -r response
        if [ "$response" = "y" ] || [ "$response" = "Y" ]; then
            python3 -m pip install -r requirements.txt
        else
            exit 1
        fi
    fi
fi

# config.jsonの存在チェック
if [ ! -f "config.json" ]; then
    echo "警告: config.jsonが見つかりません"
    echo "初回実行時にエラーが発生する可能性があります"
fi

# アプリケーションを起動
echo "Harry Command Assistant を起動中..."
# 仮想環境をアクティベート
if [ -d "venv" ]; then
    source venv/bin/activate
fi
python3 main.py