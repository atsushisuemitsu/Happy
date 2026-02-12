# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

"Harry" は自然言語からPython/PowerShellコマンドを生成・実行するTkinter GUIアプリケーション。OpenAI APIまたはOpenRouter API経由でコマンドを生成し、危険操作の自動検出・確認、スクリプトキャッシュ、エラー自動修正、不足ライブラリの自動インストールを行う。

## Development Commands

```bash
pip install -r requirements.txt   # 依存関係インストール
python main.py                    # メインアプリ起動（Windows）
python3 main.py                   # メインアプリ起動（Linux/macOS）
./install_debian.sh               # Debian/Ubuntu自動セットアップ
./run_harry.sh                    # Linux起動スクリプト（依存関係チェック付き）
```

テストフレームワークは未導入。`test_*.py`ファイルは個別の手動テストスクリプト。

## Architecture

### メインエントリポイント（3つのバリアント）
- **`main.py`**: 本番用メインアプリ。`CommandAssistantApp`クラス（約1300行のモノリシック構造）
- **`harry_auto_execute.py`**: `HarryAutoExecute` - スクリプトファイル作成・自動実行版
- **`harry_task_focused.py`**: `HarryTaskFocused` - タスク実行優先版（検索は必要時のみ）

3つのバリアントはほぼ同じ構造（load_config → init_cache → create_widgets）だが、コマンド実行戦略が異なる。共通コードの抽出はされていない。

### API統合（デュアルプロバイダー）
- `CommandAssistantApp.init_openai()`: config.jsonの`OPENROUTER_API_KEY`存在時はOpenRouter、`openai_api_key`存在時はOpenAI SDKを使用
- `api_client.py`: 別プロジェクト（CodeReview）用のスタンドアロンAPIクライアント。`.env`/`OpenRouter.env`から設定読み込み。Harryのmain.pyとは独立

### コマンド生成・実行フロー
1. ユーザー入力 → `auto_generate_and_ask_execute()`
2. スクリプトキャッシュ確認（MD5ハッシュベース）→ ヒット時はキャッシュ実行
3. キャッシュミス → システム情報付きプロンプトでAPI呼び出し
4. AIレスポンスからPythonコード抽出（`extract_command()` - ```python```ブロック解析、bashコマンド除外）
5. `is_dangerous_operation()` → 危険操作（rm, mv, shutil.rmtree等）は確認ダイアログ、安全操作は自動実行
6. 実行エラー時 → `attempt_execution_error_fix()` でAIに修正依頼（最大リトライ）
7. 不足ライブラリ検出 → `check_and_install_missing_libraries()` で自動pip install

### 永続化
- **`config.json`**: API設定（キー、エンドポイント、モデル、max_tokens、temperature）
- **`command_history.json`**: コマンド履歴 + 使用回数カウント（`defaultdict`）。使用頻度順ソートでUI表示
- **`script_cache/`ディレクトリ + `script_cache.json`**: 生成済みPythonスクリプトのファイルキャッシュ

### PyInstallerビルド
`*.spec`ファイルが複数存在（Harry Auto Execute, Harry Command Assistant v2/v3, Harry Task Focused等）。各バリアント用のビルド設定。`dist/`と`build/`はビルド出力。

## Configuration

`config.json`でAPIプロバイダーを切り替え：

```json
// OpenRouter（推奨）
{
    "OPENROUTER_API_KEY": "sk-or-v1-...",
    "OPENROUTER_API_ENDPOINT": "https://openrouter.ai/api/v1/chat/completions",
    "model": "openai/gpt-4o-mini"
}

// OpenAI
{
    "openai_api_key": "sk-...",
    "model": "gpt-3.5-turbo"
}
```

共通オプション: `max_tokens`, `temperature`, `history_file`, `max_history`

## Important Notes

- GUIはすべて日本語。コメント・ログ・プロンプトも日本語
- `get_system_info()` はOS、CPU、メモリ、パッケージマネージャー情報を収集し、AIプロンプトに含める
- クロスプラットフォーム対応（Windows/Linux/macOS）だが、各OS固有のコードパスあり
- Enter=送信、Shift+Enter=改行、Ctrl+Enter=改行