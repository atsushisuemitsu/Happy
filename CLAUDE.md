# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

"Harry" は自然言語からPythonスクリプトを生成・実行するTkinter GUIアプリケーション。OpenAI APIまたはOpenRouter API経由でコマンドを生成し、危険操作の自動検出・確認、スクリプトキャッシュ、エラー自動修正（最大5回リトライ）、不足ライブラリの自動インストールを行う。

## Development Commands

```bash
pip install -r requirements.txt   # 依存関係インストール（openai, requests, psutil, distro）
python main.py                    # メインアプリ起動（Windows）
python3 main.py                   # メインアプリ起動（Linux/macOS）
./install_debian.sh               # Debian/Ubuntu自動セットアップ
./run_harry.sh                    # Linux起動スクリプト（依存関係チェック付き）
```

テストフレームワークは未導入。`test_*.py`ファイルは個別の手動テストスクリプト（自動テストスイートではない）。

### PyInstallerビルド（Windows配布用）
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "Harry Command Assistant" --icon beagle_icon.ico --exclude-module torch --exclude-module torchvision --exclude-module scipy --exclude-module numpy --exclude-module pandas --exclude-module matplotlib --exclude-module PIL --exclude-module cv2 --noconfirm main.py
```
`*.spec`、`dist/`、`build/`、`Harry_*_Release/`は全て`.gitignore`対象。

## Architecture

### メインエントリポイント（6つのバリアント）
| ファイル | クラス | 特徴 |
|---------|--------|------|
| `main.py` | `CommandAssistantApp` (~2100行) | **本番用メインアプリ**。OpenAI SDK使用可 |
| `main_patched.py` | `CommandAssistantApp` | main.pyのパッチ版 |
| `harry_auto_execute.py` | `HarryAutoExecute` | スクリプトファイル作成・自動実行版 |
| `harry_task_focused.py` | `HarryTaskFocused` | タスク実行優先版 |
| `harry_fixed_execute.py` | `HarryFixedExecute` | Python実行修正版 |
| `harry_standalone.py` | `HarryStandalone` | 完全スタンドアローン版（Python自動インストール付き） |

全バリアントはほぼ同じ構造（`load_config → init_cache → create_widgets`）だが、コマンド実行戦略が異なる。共通コードの抽出はされていない。`main.py`のみOpenAI SDKを使用し、他バリアントは`requests`で直接API呼び出し。

### API統合（デュアルプロバイダー）
- `main.py`の`init_openai()`: `config.json`の`OPENROUTER_API_KEY`存在時はOpenRouter（requestsベース）、`openai_api_key`存在時はOpenAI SDK使用
- `api_client.py`: **別プロジェクト（CodeReview）用**のスタンドアロンAPIクライアント。`.env`/`OpenRouter.env`から設定読み込み。main.pyとは独立して動作

### コマンド生成・実行フロー（main.py）
1. ユーザー入力 → `auto_generate_and_ask_execute()` (L789)
2. スクリプトキャッシュ確認（MD5ハッシュベース）→ ヒット時は`execute_cached_script()`
3. キャッシュミス → `get_system_info()` (L232)で収集したOS/CPU/メモリ/パッケージマネージャー情報付きプロンプトでAPI呼び出し
4. AIレスポンスからPythonコード抽出: `extract_command()` (L1242) — ` ```python``` `ブロック解析、bashコマンド除外
5. `is_dangerous_operation()` (L1350) → 危険操作（rm, mv, shutil.rmtree等の正規表現パターン）は確認ダイアログ、安全操作は自動実行
6. 実行エラー時 → `attempt_execution_error_fix()` (L1186) でAIに修正依頼（最大5回リトライ）
7. 不足ライブラリ検出 → `auto_install_from_response()` (L1367) でimport文解析・pip install指示・コメント内のライブラリ要件を検出して自動インストール。import名→pipパッケージ名マッピングあり（bs4→beautifulsoup4等）
8. スクリプトは`save_python_script()` (L401)でファイル保存 → `execute_script_with_retry_loop()` (L497)でsubprocess実行。PyInstaller環境では`_get_python_executable()` (L488)でPATHからpythonを探索

### 永続化（全て`.gitignore`対象）
- **`config.json`**: API設定（キー、エンドポイント、モデル、max_tokens、temperature）。`sample_config.json`をテンプレートとして使用
- **`command_history.json`**: コマンド履歴 + 使用回数カウント（`defaultdict`）。使用頻度順ソートでUI表示
- **`script_cache/`ディレクトリ + `script_cache.json`**: 生成済みPythonスクリプトのファイルキャッシュ

## Configuration

`config.json`（`.gitignore`対象）でAPIプロバイダーを切り替え。`sample_config.json`をコピーして作成：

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

共通オプション: `max_tokens`(デフォルト1000), `temperature`(デフォルト0.7), `history_file`, `max_history`(デフォルト100)

## Important Notes

- GUIはすべて日本語。コメント・ログ・AIへのプロンプトも日本語
- クロスプラットフォーム対応（Windows/Linux/macOS）で、各OS固有のコードパスあり（`get_system_info()`内のwinreg、distro、mac_ver等）
- キーバインド: Enter=送信、Shift+Enter=改行、Ctrl+Enter=改行
- `psutil`と`distro`はオプショナル依存（ImportError時はNoneにフォールバック）
- `openai`パッケージはmain.pyのみで使用（`from openai import OpenAI`）。他バリアントはrequestsのみ
