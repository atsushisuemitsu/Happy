# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

"Harry" は自然言語からPython/PowerShellコマンドを生成・実行するTkinter GUIアプリケーション。OpenAI APIまたはOpenRouter API経由でコマンドを生成し、危険操作の自動検出・確認、スクリプトキャッシュ、エラー自動修正、不足ライブラリの自動インストールを行う。

## Development Commands

```bash
pip install -r requirements.txt   # 依存関係インストール（openai, requests, psutil, distro）
python main.py                    # メインアプリ起動（Windows）
python3 main.py                   # メインアプリ起動（Linux/macOS）
./install_debian.sh               # Debian/Ubuntu自動セットアップ
./run_harry.sh                    # Linux起動スクリプト（依存関係チェック付き）
```

テストフレームワークは未導入。`test_*.py`ファイルは個別の手動テストスクリプト（自動テストスイートではない）。

## Architecture

### メインエントリポイント（5つのバリアント）
| ファイル | クラス | 行数 | 特徴 |
|---------|--------|------|------|
| `main.py` | `CommandAssistantApp` | ~2000行 | 本番用メインアプリ。OpenAI SDK使用可 |
| `main_patched.py` | `CommandAssistantApp` | ~1950行 | main.pyのパッチ版 |
| `harry_auto_execute.py` | `HarryAutoExecute` | ~520行 | スクリプトファイル作成・自動実行版 |
| `harry_task_focused.py` | `HarryTaskFocused` | ~600行 | タスク実行優先版（検索は必要時のみ） |
| `harry_fixed_execute.py` | `HarryFixedExecute` | ~600行 | Pythonスクリプト実行修正版 |
| `harry_standalone.py` | `HarryStandalone` | ~550行 | 完全スタンドアローン版（Python自動インストール付き） |

全バリアントはほぼ同じ構造（`load_config → init_cache → create_widgets`）だが、コマンド実行戦略が異なる。共通コードの抽出はされていない。`main.py`のみOpenAI SDKを使用し、他バリアントは`requests`で直接API呼び出し。

### API統合（デュアルプロバイダー）
- `main.py`の`init_openai()`: `config.json`の`OPENROUTER_API_KEY`存在時はOpenRouter（requestsベース）、`openai_api_key`存在時はOpenAI SDK使用
- `api_client.py`: 別プロジェクト（CodeReview）用のスタンドアロンAPIクライアント。`.env`/`OpenRouter.env`から設定読み込み。main.pyとは独立

### コマンド生成・実行フロー（main.py）
1. ユーザー入力 → `auto_generate_and_ask_execute()` (L789)
2. スクリプトキャッシュ確認（MD5ハッシュベース）→ ヒット時は`execute_cached_script()` (L586)
3. キャッシュミス → `get_system_info()`で収集したシステム情報付きプロンプトでAPI呼び出し
4. AIレスポンスからPythonコード抽出: `extract_command()` (L1236) — ` ```python``` `ブロック解析、bashコマンド除外
5. `is_dangerous_operation()` (L1344) → 危険操作（rm, mv, shutil.rmtree等の正規表現パターン）は確認ダイアログ、安全操作は自動実行
6. 実行エラー時 → `attempt_execution_error_fix()` (L1180) でAIに修正依頼（最大5回リトライ）
7. 不足ライブラリ検出 → `check_and_install_missing_libraries()` (L1361) でimport文解析・自動pip install
8. スクリプトは`save_python_script()` (L401)でファイル保存 → `execute_script_with_retry_loop()` (L497)でsubprocess実行

### 永続化
- **`config.json`**: API設定（キー、エンドポイント、モデル、max_tokens、temperature）。`.gitignore`対象
- **`command_history.json`**: コマンド履歴 + 使用回数カウント（`defaultdict`）。使用頻度順ソートでUI表示。`.gitignore`対象
- **`script_cache/`ディレクトリ + `script_cache.json`**: 生成済みPythonスクリプトのファイルキャッシュ。`.gitignore`対象

### PyInstallerビルド
`*.spec`ファイルで各バリアントのビルド設定を定義（`.gitignore`対象）。`dist/`と`build/`はビルド出力（`.gitignore`対象）。リリース用ディレクトリ名は`Harry_*_Release/`パターン。

## Configuration

`config.json`（リポジトリに含まれない、`.gitignore`対象）でAPIプロバイダーを切り替え：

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
- `get_system_info()` (L232)はOS、CPU、メモリ、パッケージマネージャー情報を収集し、AIプロンプトに含める
- クロスプラットフォーム対応（Windows/Linux/macOS）だが、各OS固有のコードパスあり
- キーバインド: Enter=送信、Shift+Enter=改行、Ctrl+Enter=改行
- `psutil`と`distro`はオプショナル依存（ImportError時はNoneにフォールバック）
