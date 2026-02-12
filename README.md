# Command Assistant - ChatGPT風コマンド実行アプリ

ChatGPTのようなインターフェースで、自然言語の要求をPythonやPowerShellのコマンドに変換して実行するアプリケーションです。

## 主な機能

- **自然言語からコマンド生成**: ChatGPT APIを使用して、日本語の要求をPython/PowerShellコマンドに変換
- **コマンド実行**: 生成されたコマンドをワンクリックで実行
- **履歴保存**: 実行したコマンドを自動保存
- **使用頻度順ソート**: よく使うコマンドが上位に表示される
- **メニューからの再実行**: 過去のコマンドをメニューから選択して再実行
- **履歴管理**: 個別削除・全削除・詳細表示機能
- **スクリプトキャッシュ**: 同じ要求の高速実行
- **危険操作確認**: ファイル削除・移動時のみ確認ダイアログ表示
- **システム情報送信**: OS・バージョン・パッケージマネージャー情報をAIに自動送信

## システム要件

- Python 3.6以上
- tkinter (通常Pythonに含まれています)
- インターネット接続（AI API使用のため）

### Debian/Ubuntu システム依存関係

```bash
sudo apt-get update
sudo apt-get install python3 python3-pip python3-tk
```

## セットアップ手順

### 1. 必要な依存関係をインストール

```bash
pip install -r requirements.txt
```

### 2. APIキーの設定

`config.json`ファイルを編集して、使用するAPIサービスのキーを設定してください：

#### OpenRouter API を使用する場合（推奨）
```json
{
    "OPENROUTER_API_KEY": "sk-or-v1-xxxxxxxxxxxxxxxxxxxxxx",
    "OPENROUTER_API_ENDPOINT": "https://api.openrouter.ai/api/v1/chat/completions",
    "model": "openai/gpt-4o-mini",
    "max_tokens": 1000,
    "temperature": 0.7,
    "history_file": "command_history.json",
    "max_history": 100
}
```

#### OpenAI API を使用する場合
```json
{
    "openai_api_key": "sk-xxxxxxxxxxxxxxxxxxxxxx",
    "model": "gpt-3.5-turbo",
    "max_tokens": 1000,
    "temperature": 0.7,
    "history_file": "command_history.json",
    "max_history": 100
}
```

### 3. アプリケーションの実行

#### 通常の起動方法
```bash
python3 main.py
```

#### Debian/Ubuntuでの実行

**自動インストール:**
```bash
./install_debian.sh
```

**手動実行:**
```bash
# 推奨: 起動スクリプトを使用（依存関係チェック付き）
./run_harry.sh

# または直接実行
./harry

# またはPythonで直接実行
python3 main.py
```

**システムワイドインストール後:**
```bash
harry
```

## 使用方法

### 基本操作
1. **要求入力**: 右側の入力エリアに、実行したい作業を日本語で入力
2. **自動実行**: Enterキーで自動的にコマンド生成・実行（危険操作時のみ確認）
3. **履歴から選択**: 左側の履歴リストから過去のコマンドをダブルクリックで再実行

### 履歴管理
- **選択削除**: 履歴項目を選択して「選択削除」ボタンまたは右クリックメニューから削除
- **全削除**: 「履歴を全削除」ボタンで全ての履歴を一括削除
- **詳細表示**: 右クリックメニューから実行日時・使用回数・完全なレスポンスを確認
- **右クリックメニュー**: 実行・削除・詳細表示の各機能にアクセス

### 高度な機能
- **スクリプトキャッシュ**: 同じ要求は自動的にキャッシュされ高速実行
- **自動ライブラリインストール**: 不足ライブラリを自動検出・インストール
- **エラー自動修正**: 実行エラー時にAIが自動修正を試行

## ファイル構成

- `main.py`: メインアプリケーション
- `harry`: 実行可能ファイル
- `run_harry.sh`: 起動スクリプト（依存関係チェック付き）
- `install_debian.sh`: Debian/Ubuntu用自動インストールスクリプト
- `config.json`: 設定ファイル（APIキー、モデル設定等）
- `requirements.txt`: 必要なPythonパッケージ (openai, requests, psutil, distro)
- `command_history.json`: コマンド履歴（自動生成）
- `script_cache/`: スクリプトキャッシュディレクトリ（自動生成）
- `script_cache.json`: スクリプトキャッシュ管理ファイル（自動生成）

## 設定項目

`config.json`で以下の項目を設定できます：

### OpenRouter API使用時
- `OPENROUTER_API_KEY`: OpenRouter APIキー
- `OPENROUTER_API_ENDPOINT`: OpenRouter APIエンドポイント
- `model`: 使用するモデル（例：openai/gpt-4o-mini, anthropic/claude-3-haiku）

### OpenAI API使用時  
- `openai_api_key`: OpenAI APIキー
- `model`: 使用するGPTモデル（gpt-3.5-turbo推奨）

### 共通設定
- `max_tokens`: 生成するレスポンスの最大トークン数
- `temperature`: 生成テキストのランダム性（0.0-1.0）
- `history_file`: 履歴保存ファイル名
- `max_history`: 保存する履歴の最大数

## EXE ビルド（Windows配布用）

PyInstaller を使用して単一 EXE ファイルを生成できます。

### ビルド手順

```bash
# PyInstaller をインストール
pip install pyinstaller

# EXE をビルド（不要パッケージ除外で軽量化）
pyinstaller --onefile --windowed --name "Harry Command Assistant" --icon beagle_icon.ico --exclude-module torch --exclude-module torchvision --exclude-module scipy --exclude-module numpy --exclude-module pandas --exclude-module matplotlib --exclude-module PIL --exclude-module cv2 --exclude-module sympy --exclude-module lxml --exclude-module openpyxl --exclude-module sqlalchemy --exclude-module pyarrow --exclude-module transformers --exclude-module datasets --exclude-module onnxruntime --exclude-module imageio --exclude-module yt_dlp --exclude-module pydantic --exclude-module uvicorn --exclude-module Crypto --exclude-module pygments --exclude-module jinja2 --exclude-module pdfminer --exclude-module pypdfium2 --noconfirm main.py
```

生成先: `dist/Harry Command Assistant.exe`

### 配布方法

EXE と同じフォルダに `config.json` を配置してから実行してください。
`script_cache/` と `command_history.json` は実行時に自動生成されます。

```
配布フォルダ/
├── Harry Command Assistant.exe
└── config.json  ← ユーザーが用意
```

### 注意

- `config.json` は API キーを含むため EXE にバンドルされません
- `--exclude-module` オプションは、ビルド環境にインストールされている不要パッケージを除外するためのものです。環境に応じて調整してください
- `build/` と `dist/` は `.gitignore` 対象です

## 注意事項

- OpenRouter APIまたはOpenAI APIキーが必要です
- OpenRouter APIは複数のAIモデルにアクセス可能で料金も安価です
- 生成されたコマンドを実行する前に内容を確認してください
- システムを変更するコマンドの実行には注意が必要です