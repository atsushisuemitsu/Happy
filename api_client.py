#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
OpenRouter対応APIクライアントモジュール
.envファイルからAPI設定を読み込んで使用
"""

import os
import logging
import requests
import json
from typing import Optional, Dict, List

# 依存関係の自動インストール
try:
    from auto_install_dependencies import safe_import_with_install
    dotenv = safe_import_with_install('dotenv', 'python-dotenv>=0.19.0')
    if dotenv:
        load_dotenv = dotenv.load_dotenv
    else:
        load_dotenv = None
except ImportError:
    # フォールバック: 直接インポートを試行
    try:
        from dotenv import load_dotenv
    except ImportError:
        print("[WARNING] python-dotenvがインストールされていないため、.envファイルからの環境変数の読み込みをスキップします。")
        load_dotenv = None

# 環境変数の読み込み（優先順位付き）
if load_dotenv:
    # 現在のスクリプトディレクトリを取得（動的）
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    print(f"[ULTRA-FIX] 🔧 動的ディレクトリ使用: {script_dir}")
    print(f"[ULTRA-FIX] 🚫 フォルダ自動検索を無効化")
    
    # OpenRouter.envを最優先で読み込み
    openrouter_env_path = os.path.join(script_dir, 'OpenRouter.env')
    if os.path.exists(openrouter_env_path):
        load_dotenv(openrouter_env_path, override=True)
        os.environ['API_PROVIDER'] = 'OpenRouter'  # 強制設定
        print(f"[INFO] OpenRouter.envファイルから環境変数を読み込みました。")
        print(f"[DEBUG] OpenRouter.envファイルパス: {openrouter_env_path}")
    
    # 2. .envをフォールバックとして読み込み（既存の値は上書きしない）
    env_path = os.path.join(script_dir, '.env')
    if os.path.exists(env_path):
        load_dotenv(env_path, override=False)  # override=Falseで既存値を保護
        print(f"[INFO] .envファイルもフォールバックとして読み込みました。")
        print(f"[DEBUG] .envファイルパス: {env_path}")
    
    # 3. API_PROVIDERの確認と表示
    api_provider = os.getenv('API_PROVIDER', 'none')
    print(f"[INFO] 使用するAPIプロバイダー: {api_provider}")
else:
    print("[WARNING] dotenvライブラリが利用できないため、環境変数の自動読み込みをスキップします。")

# ロギングの設定
logger = logging.getLogger(__name__)

def get_openrouter_response(messages: list, timeout: int = 300, max_retries: int = 1) -> Optional[Dict]:
    """
    OpenRouter APIを使用してレスポンスを取得する
    
    Args:
        messages: OpenAI互換のメッセージリスト
        timeout: タイムアウト秒数
        max_retries: 最大リトライ回数
        
    Returns:
        Optional[Dict]: 応答を含む辞書型オブジェクト
    """
    endpoint = os.getenv("OPENROUTER_API_ENDPOINT")
    api_key = os.getenv("OPENROUTER_API_KEY")
    model = os.getenv("OPENROUTER_MODEL", "openai/gpt-3.5-turbo")
    
    if not endpoint or not api_key:
        error_msg = "OPENROUTER_API_ENDPOINTまたはOPENROUTER_API_KEYが未設定です"
        logger.error(error_msg)
        return {"error": error_msg, "content": error_msg}
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/CodeReview",  # オプション
        "X-Title": "CodeReview System"  # オプション
    }
    
    # メッセージの内容を検証
    if not messages or not any(m.get("content", "").strip() for m in messages):
        logger.error("送信するメッセージが空です")
        return {"error": "Empty message", "content": "メッセージが空のため処理できません"}
    
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 4000
    }
    
    for attempt in range(max_retries):
        try:
            logger.info(f"OpenRouter API呼び出し (試行 {attempt + 1}/{max_retries})")
            logger.debug(f"Model: {model}")
            logger.debug(f"Endpoint: {endpoint}")
            
            response = requests.post(endpoint, json=payload, headers=headers, timeout=min(timeout, 30))
            logger.debug(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                logger.info(f"OpenRouter APIからの応答を取得しました (長さ: {len(content)}文字)")
                return {"content": content}
            else:
                error_msg = f"OpenRouter API error: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return {"error": error_msg, "content": error_msg}
                
        except KeyboardInterrupt:
            logger.info("OpenRouter API呼び出しがユーザーにより中断されました")
            return {"error": "User interrupt", "content": "レビューが中断されました"}
        except requests.exceptions.Timeout:
            error_msg = f"OpenRouter API timeout after {min(timeout, 30)} seconds (試行 {attempt + 1}/{max_retries})"
            logger.error(error_msg)
            if attempt == max_retries - 1:
                return {"error": "Timeout", "content": "タイムアウトによりレビューを完了できませんでした"}
            time.sleep(2 ** attempt)  # 指数バックオフ
        except requests.exceptions.RequestException as e:
            error_msg = f"OpenRouter API Request error: {str(e)}"
            logger.error(error_msg)
            if attempt == max_retries - 1:
                return {"error": error_msg, "content": error_msg}
            time.sleep(2 ** attempt)  # 指数バックオフ
        except Exception as e:
            logger.error(f"OpenRouter APIエラー: {str(e)}")
            return {"error": str(e), "content": f"APIエラー: {str(e)}"}
    
    return {"error": "Max retries exceeded", "content": "最大リトライ回数を超えました"}

#S変更箇所-APIリクエストのプロンプトを分割して送信する機能を追加-2025/06/04 11:48:07
# 変更前コード
# def get_ai_response(messages, timeout: int = 240, max_retries: int = 1, response_type: str = "Review") -> Optional[Dict]:
#     """
#     統一インターフェース：API設定に基づいてレスポンスを取得
#     
#     Args:
#         messages: メッセージのリストまたはプロンプト文字列
#         timeout: タイムアウト秒数
#         max_retries: 最大リトライ回数
#         response_type: レスポンスのタイプ
#         
#     Returns:
#         Optional[Dict]: 応答を含む辞書型オブジェクト
#     """
#     # .envのAPI_PROVIDERを確認
#     api_provider = os.getenv('API_PROVIDER', 'openrouter').lower()
#     
#     # messagesパラメータが文字列の場合はメッセージリストに変換
#     if isinstance(messages, str):
#         messages = [{"role": "user", "content": messages}]
#     
#     if api_provider == 'openrouter':
#         return get_openrouter_response(messages, timeout, max_retries)
#     elif api_provider == 'ollama':
#         # Ollama用の処理
#         from api_client_ollama_only import get_ai_response as get_ollama_response
#         return get_ollama_response(messages, timeout, max_retries, response_type)
#     else:
#         error_msg = f"未対応のAPIプロバイダー: {api_provider}"
#         logger.error(error_msg)
#         return {"error": error_msg, "content": error_msg}
# 変更後コード
def split_messages(messages, max_tokens=7000):
    """
    大きなメッセージを分割する
    
    Args:
        messages: メッセージのリスト
        max_tokens: 1つのメッセージあたりの最大トークン数（推定）
        
    Returns:
        List[List]: 分割されたメッセージのリスト
    """
    # システムメッセージとユーザーメッセージを分離
    system_messages = [m for m in messages if m.get("role") == "system"]
    user_messages = [m for m in messages if m.get("role") == "user"]
    other_messages = [m for m in messages if m.get("role") not in ["system", "user"]]
    
    # ユーザーメッセージがなければ分割の必要なし
    if not user_messages:
        return [messages]
    
    # 文字数を基準にしてトークン数を推定（日本語は1文字約2トークン）
    result_parts = []
    current_part = system_messages.copy() + other_messages.copy()
    current_tokens = sum(len(m.get("content", "")) * 2 for m in current_part)
    
    for msg in user_messages:
        content = msg.get("content", "")
        estimated_tokens = len(content) * 2  # 日本語を考慮した大雑把な推定
        
        # このメッセージを加えると最大トークン数を超える場合は分割
        if current_tokens + estimated_tokens > max_tokens:
            result_parts.append(current_part)
            current_part = system_messages.copy() + other_messages.copy()
            current_tokens = sum(len(m.get("content", "")) * 2 for m in current_part)
        
        current_part.append(msg)
        current_tokens += estimated_tokens
    
    if current_part:
        result_parts.append(current_part)
    
    logger.info(f"メッセージを{len(result_parts)}パートに分割しました")
    return result_parts

def get_ai_response(messages, timeout: int = 600, max_retries: int = 1, response_type: str = "Review") -> Optional[Dict]:
    """
    統一インターフェース：API設定に基づいてレスポンスを取得
    
    Args:
        messages: メッセージのリストまたはプロンプト文字列
        timeout: タイムアウト秒数
        max_retries: 最大リトライ回数
        response_type: レスポンスのタイプ
        
    Returns:
        Optional[Dict]: 応答を含む辞書型オブジェクト
    """
    # 🔧 ULTRA FIX: 現在のディレクトリを使用
    script_dir = "/home/suemitsu/APPLI/program/CodeReview"
    print(f"[ULTRA-FIX] 🔧 api_client.py get_ai_response 現在ディレクトリ使用: {script_dir}")
    
    openrouter_env_path = os.path.join(script_dir, 'OpenRouter.env')
    if os.path.exists(openrouter_env_path):
        if load_dotenv:
            load_dotenv(openrouter_env_path, override=True)
        os.environ['API_PROVIDER'] = 'OpenRouter'  # 強制上書き
    
    api_provider = os.getenv('API_PROVIDER', 'openrouter').lower()
    logger.info(f"[DEBUG] API_PROVIDER setting: {api_provider}")
    logger.info(f"[DEBUG] OpenRouter.env exists: {os.path.exists(openrouter_env_path)}")
    
    # messagesパラメータが文字列の場合はメッセージリストに変換
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    
    # 空のメッセージをフィルタリング
    messages = [m for m in messages if m.get("content", "").strip()]
    
    # メッセージが空の場合はデフォルトメッセージを追加
    if not messages:
        messages = [{"role": "user", "content": "この関数にコードレビューをお願いします。"}]
        logger.warning("空のメッセージが検出されたため、デフォルトメッセージを使用します")
    
    # メッセージの長さを確認
    total_chars = sum(len(m.get("content", "")) for m in messages)
    logger.info(f"メッセージ全体の文字数: {total_chars}")
    
    # 8000トークンを超えると推定される場合はメッセージを分割（無効化）
    if total_chars > 20000:  # 分割閾値を大幅に上げて分割処理を抑制
        logger.info("メッセージが大きいため分割して送信します")
        # 分割処理を簡略化
        if api_provider == 'openrouter':
            # 単一メッセージとして処理し、長すぎる場合は切り詰める
            if len(str(messages)) > 10000:
                logger.info("メッセージが長すぎるため切り詰めます")
                # 最初のメッセージのみを使用
                truncated_messages = messages[:1]
                return get_openrouter_response(truncated_messages, timeout, max_retries)
            else:
                return get_openrouter_response(messages, timeout, max_retries)
        elif api_provider == 'ollama':
            from api_client_ollama_only import get_ai_response as get_ollama_response
            return get_ollama_response(messages, timeout, max_retries, response_type)
        else:
            error_msg = f"未対応のAPIプロバイダー: {api_provider}"
            logger.error(error_msg)
            return {"error": error_msg, "content": error_msg}
    else:
        # 分割が不要な場合は通常通り処理
        if api_provider == 'openrouter':
            return get_openrouter_response(messages, timeout, max_retries)
        elif api_provider == 'ollama':
            # Ollama用の処理
            from api_client_ollama_only import get_ai_response as get_ollama_response
            return get_ollama_response(messages, timeout, max_retries, response_type)
        else:
            error_msg = f"未対応のAPIプロバイダー: {api_provider}"
            logger.error(error_msg)
            return {"error": error_msg, "content": f"基本的なレビューを実行します。APIが利用できないため、詳細な分析は含まれません。"}
#E変更箇所-APIリクエストのプロンプトを分割して送信する機能を追加-2025/06/04 11:48:07

# 互換性のためのエクスポート
def is_api_available() -> bool:
    """APIが利用可能かチェック"""
    api_provider = os.getenv('API_PROVIDER', 'openrouter').lower()
    
    if api_provider == 'openrouter':
        return bool(os.getenv("OPENROUTER_API_KEY") and os.getenv("OPENROUTER_API_ENDPOINT"))
    elif api_provider == 'ollama':
        try:
            from api_client_ollama_only import is_ollama_running
            return is_ollama_running()
        except Exception as e:
            logger.warning(f"Ollama接続チェック中にエラー: {e}")
            return False
    
    return False

def get_current_model() -> str:
    """現在のモデル名を取得"""
    api_provider = os.getenv('API_PROVIDER', 'openrouter').lower()
    
    if api_provider == 'openrouter':
        return os.getenv("OPENROUTER_MODEL", "openai/gpt-3.5-turbo")
    elif api_provider == 'ollama':
        from api_client_ollama_only import get_current_model as get_ollama_model
        return get_ollama_model()
    
    return "unknown"