#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk
import json
import subprocess
import platform
import os
import sys
import re
import requests
import time
import logging
import hashlib
try:
    import psutil
except ImportError:
    psutil = None

try:
    import distro
except ImportError:
    distro = None
from datetime import datetime
from collections import defaultdict
from openai import OpenAI

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class CommandAssistantApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Command Assistant - AIコマンド実行アプリ")
        self.root.geometry("1000x700")
        
        # 設定とデータの初期化
        self.load_config()
        self.load_history()
        self.init_openai()
        self.init_script_cache()
        self.max_fix_attempts = 5  # スクリプト実行エラー時の最大自動修正試行回数

        # システム情報を取得
        self.system_info = self.get_system_info()
        self.system_info_formatted = self.format_system_info_for_ai(self.system_info)
        logging.info(f"システム情報: {self.system_info_formatted}")
        
        # UI要素の作成
        self.create_widgets()
        
    def load_config(self):
        """設定ファイルを読み込み"""
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            messagebox.showerror("エラー", "config.jsonファイルが見つかりません")
            self.root.quit()
    
    def init_openai(self):
        """OpenAI/OpenRouter APIクライアントを初期化"""
        try:
            # OpenRouter APIの設定がある場合はそちらを使用
            if 'OPENROUTER_API_KEY' in self.config and 'OPENROUTER_API_ENDPOINT' in self.config:
                if self.config['OPENROUTER_API_KEY'] == "YOUR_OPENROUTER_API_KEY_HERE":
                    raise Exception("OpenRouter APIキーが設定されていません。config.jsonを編集してください。")
                
                # requestsベースのOpenRouter API処理を使用
                self.api_type = "OpenRouter"
                self.client = None  # requestsで直接処理するためOpenAIクライアントは不使用
                
            # 従来のOpenAI APIを使用
            elif 'openai_api_key' in self.config:
                if self.config['openai_api_key'] == "YOUR_OPENAI_API_KEY_HERE":
                    raise Exception("OpenAI APIキーが設定されていません。config.jsonを編集してください。")
                self.client = OpenAI(api_key=self.config['openai_api_key'])
                self.api_type = "OpenAI"
            else:
                raise Exception("APIキーが設定されていません")
                
            # API接続テスト
            self.test_api_connection()
            
        except Exception as e:
            error_msg = f"API初期化に失敗しました: {str(e)}"
            messagebox.showerror("エラー", error_msg)
            # アプリケーションを終了せずに続行
            self.client = None
            self.api_type = "None"

    def get_openrouter_response(self, messages, timeout=300, max_retries=2):
        """api_client.pyの構造を参考にしたOpenRouter API処理"""
        endpoint = self.config.get("OPENROUTER_API_ENDPOINT")
        api_key = self.config.get("OPENROUTER_API_KEY")
        model = self.config.get("model", "openai/gpt-4o-mini")
        
        if not endpoint or not api_key:
            error_msg = "OPENROUTER_API_ENDPOINTまたはOPENROUTER_API_KEYが未設定です"
            logging.error(error_msg)
            return {"error": error_msg, "content": error_msg}
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/anthropics/claude-code",
            "X-Title": "Command Assistant"
        }
        
        # メッセージの内容を検証
        if not messages:
            logging.error("送信するメッセージが空です")
            return {"error": "Empty message", "content": "メッセージが空のため処理できません"}
        
        # 空のメッセージを除去
        valid_messages = [m for m in messages if m.get("content", "").strip()]
        if not valid_messages:
            logging.error("有効なメッセージがありません")
            return {"error": "No valid messages", "content": "有効なメッセージが見つかりません"}
        
        messages = valid_messages
        
        payload = {
            "model": model,
            "messages": messages,
            "temperature": self.config.get("temperature", 0.7),
            "max_tokens": self.config.get("max_tokens", 1000)
        }
        
        for attempt in range(max_retries):
            try:
                logging.info(f"OpenRouter API呼び出し (試行 {attempt + 1}/{max_retries})")
                logging.debug(f"Model: {model}")
                logging.debug(f"Endpoint: {endpoint}")
                
                response = requests.post(endpoint, json=payload, headers=headers, timeout=min(timeout, 30))
                logging.debug(f"Response status: {response.status_code}")
                
                if response.status_code == 200:
                    result = response.json()
                    content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                    logging.info(f"OpenRouter APIからの応答を取得しました (長さ: {len(content)}文字)")
                    return {"content": content}
                else:
                    error_msg = f"OpenRouter API error: {response.status_code} - {response.text}"
                    logging.error(error_msg)
                    return {"error": error_msg, "content": error_msg}
                    
            except KeyboardInterrupt:
                logging.info("OpenRouter API呼び出しがユーザーにより中断されました")
                return {"error": "User interrupt", "content": "処理が中断されました"}
            except requests.exceptions.Timeout:
                error_msg = f"OpenRouter API timeout after {min(timeout, 30)} seconds (試行 {attempt + 1}/{max_retries})"
                logging.error(error_msg)
                if attempt == max_retries - 1:
                    return {"error": "Timeout", "content": "タイムアウトにより処理を完了できませんでした"}
                time.sleep(2 ** attempt)  # 指数バックオフ
            except requests.exceptions.ConnectionError as e:
                error_msg = f"OpenRouter API Connection error: {str(e)}"
                logging.error(error_msg)
                if attempt == max_retries - 1:
                    return {"error": error_msg, "content": f"接続エラー: インターネット接続を確認してください"}
                time.sleep(2 ** attempt)  # 指数バックオフ
            except requests.exceptions.RequestException as e:
                error_msg = f"OpenRouter API Request error: {str(e)}"
                logging.error(error_msg)
                if attempt == max_retries - 1:
                    return {"error": error_msg, "content": error_msg}
                time.sleep(2 ** attempt)  # 指数バックオフ
            except json.JSONDecodeError as e:
                error_msg = f"JSON解析エラー: {str(e)}"
                logging.error(error_msg)
                return {"error": error_msg, "content": "APIレスポンスの解析に失敗しました"}
            except Exception as e:
                logging.error(f"OpenRouter APIエラー: {str(e)}")
                return {"error": str(e), "content": f"APIエラー: {str(e)}"}
        
        return {"error": "Max retries exceeded", "content": "最大リトライ回数を超えました"}

    def test_api_connection(self):
        """API接続をテスト"""
        try:
            if self.api_type == "OpenRouter":
                # OpenRouter用のテスト
                test_messages = [{"role": "user", "content": "Hello"}]
                response = self.get_openrouter_response(test_messages, timeout=10, max_retries=1)
                if "error" in response:
                    raise Exception(response["error"])
                print(f"API接続テスト成功: {self.api_type}")
                return True
            elif self.api_type == "OpenAI":
                # OpenAI用のテスト
                response = self.client.chat.completions.create(
                    model=self.config['model'],
                    messages=[
                        {"role": "user", "content": "Hello"}
                    ],
                    max_tokens=10,
                    temperature=0.1
                )
                
                if response.choices and len(response.choices) > 0:
                    print(f"API接続テスト成功: {self.api_type}")
                    return True
                else:
                    raise Exception("レスポンスが空です")
            else:
                raise Exception("未知のAPIタイプです")
                
        except Exception as e:
            raise Exception(f"API接続テストに失敗: {str(e)}")
    
    def init_script_cache(self):
        """スクリプトキャッシュシステムを初期化"""
        self.script_cache_dir = "script_cache"
        self.script_cache_file = "script_cache.json"
        
        # キャッシュディレクトリを作成
        if not os.path.exists(self.script_cache_dir):
            os.makedirs(self.script_cache_dir)
        
        # スクリプトキャッシュデータを読み込み
        try:
            with open(self.script_cache_file, 'r', encoding='utf-8') as f:
                self.script_cache = json.load(f)
        except FileNotFoundError:
            self.script_cache = {}
        
        logging.info(f"スクリプトキャッシュ初期化完了: {len(self.script_cache)} 個のスクリプトをキャッシュ")
    
    def get_system_info(self):
        """詳細なシステム情報を取得"""
        try:
            system_info = {
                "os": platform.system(),
                "os_version": platform.version(),
                "os_release": platform.release(),
                "architecture": platform.architecture()[0],
                "machine": platform.machine(),
                "processor": platform.processor(),
                "python_version": sys.version,
                "python_implementation": platform.python_implementation(),
            }
            
            # OS固有の詳細情報を取得
            if platform.system() == "Linux":
                try:
                    if distro:
                        # distroライブラリを使用してLinuxディストリビューション情報を取得
                        system_info["linux_distro"] = distro.name()
                        system_info["linux_version"] = distro.version()
                        system_info["linux_codename"] = distro.codename()
                        system_info["linux_id"] = distro.id()
                    else:
                        raise ImportError("distro library not available")
                except Exception as e:
                    # distroが利用できない場合の代替手段
                    try:
                        with open('/etc/os-release', 'r') as f:
                            os_release = f.read()
                            for line in os_release.split('\n'):
                                if line.startswith('PRETTY_NAME='):
                                    system_info["linux_distro"] = line.split('=', 1)[1].strip('"')
                                    break
                    except:
                        system_info["linux_distro"] = "Unknown Linux"
                        
            elif platform.system() == "Windows":
                try:
                    import winreg
                    # Windowsバージョン詳細情報
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                       r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
                    try:
                        system_info["windows_edition"] = winreg.QueryValueEx(key, "EditionID")[0]
                        system_info["windows_build"] = winreg.QueryValueEx(key, "CurrentBuild")[0]
                        system_info["windows_display_version"] = winreg.QueryValueEx(key, "DisplayVersion")[0]
                    except:
                        pass
                    winreg.CloseKey(key)
                except Exception as e:
                    logging.debug(f"Windows詳細情報取得エラー: {e}")
                    
            elif platform.system() == "Darwin":
                try:
                    # macOS詳細情報
                    mac_version = platform.mac_ver()
                    system_info["macos_version"] = mac_version[0]
                    system_info["macos_build"] = mac_version[2]
                except Exception as e:
                    logging.debug(f"macOS詳細情報取得エラー: {e}")
            
            # システムリソース情報
            try:
                if psutil:
                    system_info["cpu_count"] = psutil.cpu_count()
                    system_info["memory_total"] = f"{psutil.virtual_memory().total // (1024**3)}GB"
                else:
                    system_info["cpu_count"] = "Unknown (psutil not available)"
                    system_info["memory_total"] = "Unknown (psutil not available)"
            except Exception as e:
                logging.debug(f"システムリソース情報取得エラー: {e}")
            
            # パッケージマネージャー情報
            package_managers = []
            if platform.system() == "Linux":
                # 各パッケージマネージャーの存在確認
                managers_to_check = ["apt", "yum", "dnf", "pacman", "zypper", "snap", "flatpak"]
                for manager in managers_to_check:
                    try:
                        subprocess.run([manager, "--version"], capture_output=True, timeout=2)
                        package_managers.append(manager)
                    except:
                        pass
            elif platform.system() == "Windows":
                managers_to_check = ["choco", "winget", "scoop"]
                for manager in managers_to_check:
                    try:
                        subprocess.run([manager, "--version"], capture_output=True, timeout=2)
                        package_managers.append(manager)
                    except:
                        pass
            elif platform.system() == "Darwin":
                managers_to_check = ["brew", "port"]
                for manager in managers_to_check:
                    try:
                        subprocess.run([manager, "--version"], capture_output=True, timeout=2)
                        package_managers.append(manager)
                    except:
                        pass
            
            system_info["package_managers"] = package_managers
            
            return system_info
            
        except Exception as e:
            logging.error(f"システム情報取得エラー: {e}")
            # 最低限の情報を返す
            return {
                "os": platform.system(),
                "os_version": platform.version(),
                "architecture": platform.architecture()[0],
                "python_version": sys.version.split()[0]
            }
    
    def format_system_info_for_ai(self, system_info):
        """AI用にシステム情報をフォーマット"""
        try:
            formatted_info = []
            
            # 基本OS情報
            os_name = system_info.get("os", "Unknown")
            if os_name == "Linux" and "linux_distro" in system_info:
                os_info = f"{system_info['linux_distro']} {system_info.get('linux_version', '')}"
                if system_info.get('linux_codename'):
                    os_info += f" ({system_info['linux_codename']})"
            elif os_name == "Windows":
                os_info = f"Windows {system_info.get('os_release', '')}"
                if system_info.get('windows_edition'):
                    os_info += f" {system_info['windows_edition']}"
                if system_info.get('windows_build'):
                    os_info += f" (Build {system_info['windows_build']})"
            elif os_name == "Darwin":
                os_info = f"macOS {system_info.get('macos_version', system_info.get('os_release', ''))}"
            else:
                os_info = f"{os_name} {system_info.get('os_release', '')}"
            
            formatted_info.append(f"OS: {os_info}")
            formatted_info.append(f"Architecture: {system_info.get('architecture', 'Unknown')}")
            
            # Python情報
            python_version = system_info.get('python_version', '').split()[0]
            python_impl = system_info.get('python_implementation', '')
            formatted_info.append(f"Python: {python_impl} {python_version}")
            
            # パッケージマネージャー
            if system_info.get('package_managers'):
                formatted_info.append(f"Package Managers: {', '.join(system_info['package_managers'])}")
            
            return " | ".join(formatted_info)
            
        except Exception as e:
            logging.error(f"システム情報フォーマットエラー: {e}")
            return f"OS: {platform.system()} | Python: {sys.version.split()[0]}"
    
    def save_script_cache(self):
        """スクリプトキャッシュデータを保存"""
        try:
            with open(self.script_cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.script_cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logging.error(f"スクリプトキャッシュ保存エラー: {e}")
    
    def get_script_hash(self, user_input):
        """ユーザー入力からスクリプトハッシュを生成"""
        # ユーザー入力を正規化（大文字小文字、空白を統一）
        normalized_input = re.sub(r'\s+', ' ', user_input.lower().strip())
        return hashlib.md5(normalized_input.encode('utf-8')).hexdigest()
    
    def save_python_script(self, user_input, python_code):
        """Pythonスクリプトをファイルに保存し、キャッシュに登録"""
        try:
            script_hash = self.get_script_hash(user_input)
            script_filename = f"script_{script_hash}.py"
            script_path = os.path.join(self.script_cache_dir, script_filename)
            
            # Pythonスクリプトをファイルに保存
            with open(script_path, 'w', encoding='utf-8') as f:
                f.write(f"#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n")
                f.write(f"# Generated from: {user_input}\n")
                f.write(f"# Generated at: {datetime.now().isoformat()}\n\n")
                f.write(python_code)
            
            # キャッシュに登録
            self.script_cache[script_hash] = {
                'user_input': user_input,
                'script_path': script_path,
                'created_at': datetime.now().isoformat(),
                'usage_count': 0
            }
            
            # キャッシュを保存
            self.save_script_cache()
            
            logging.info(f"Pythonスクリプトを保存: {script_path}")
            return script_path
            
        except Exception as e:
            logging.error(f"Pythonスクリプト保存エラー: {e}")
            return None
    
    def update_cached_script(self, script_path, new_code):
        """キャッシュ済みスクリプトファイルを修正版コードで上書きする"""
        try:
            with open(script_path, 'r', encoding='utf-8') as f:
                old_content = f.read()

            # 既存のヘッダー（#!/usr/bin/env ... # Generated ...）を保持
            header_lines = []
            for line in old_content.split('\n'):
                if line.startswith('#'):
                    header_lines.append(line)
                else:
                    break

            with open(script_path, 'w', encoding='utf-8') as f:
                if header_lines:
                    f.write('\n'.join(header_lines) + '\n')
                    f.write(f"# Fixed at: {datetime.now().isoformat()}\n\n")
                f.write(new_code)

            logging.info(f"キャッシュスクリプトを更新: {script_path}")
            return True
        except Exception as e:
            logging.error(f"キャッシュスクリプト更新エラー: {e}")
            return False

    def _find_user_input_for_script(self, script_path):
        """script_cacheを逆引きしてスクリプトパスから元のユーザー入力を取得"""
        for cache_data in self.script_cache.values():
            if cache_data.get('script_path') == script_path:
                return cache_data.get('user_input')
        return None

    def get_cached_script(self, user_input):
        """キャッシュからスクリプトを取得"""
        script_hash = self.get_script_hash(user_input)
        if script_hash in self.script_cache:
            cache_data = self.script_cache[script_hash]
            script_path = cache_data['script_path']
            
            # ファイルが存在するかチェック
            if os.path.exists(script_path):
                # 使用回数を増加
                self.script_cache[script_hash]['usage_count'] += 1
                self.save_script_cache()
                
                logging.info(f"キャッシュからスクリプトを取得: {script_path}")
                return script_path
            else:
                # ファイルが存在しない場合はキャッシュから削除
                del self.script_cache[script_hash]
                self.save_script_cache()
                
        return None
    
    def _get_python_executable(self):
        """PyInstallerバンドル時でも正しいPython実行パスを返す"""
        if getattr(sys, 'frozen', False):
            # PyInstallerバンドル環境: sys.executableはEXE自体を指すため使えない
            import shutil
            python_path = shutil.which('python') or shutil.which('python3')
            return python_path  # PATHにPythonがなければNone
        return sys.executable

    def execute_script_with_retry_loop(self, script_path, user_input):
        """スクリプトを実行し、エラー時はAPIに修正を依頼してリトライする"""
        # 初回のみライブラリチェック
        try:
            with open(script_path, 'r', encoding='utf-8') as f:
                script_code = f.read()
            if not self.check_and_install_missing_libraries(script_code):
                self.add_to_chat("ライブラリのインストールがキャンセルされました")
                return
        except Exception as e:
            self.add_to_chat(f"スクリプト読み込みエラー: {str(e)}")
            return

        python_exe = self._get_python_executable()
        if not python_exe:
            self.add_to_chat("エラー: システムにPythonが見つかりません。PATHにpythonを追加してください。")
            return

        for attempt in range(1, self.max_fix_attempts + 1):
            self.root.update()

            # スクリプト実行
            try:
                self.add_to_chat(f"スクリプトを実行中... (試行 {attempt}/{self.max_fix_attempts})")
                if platform.system() == "Windows":
                    result = subprocess.run(
                        [python_exe, script_path],
                        capture_output=True, text=True, encoding='utf-8'
                    )
                else:
                    result = subprocess.run(
                        [python_exe, script_path],
                        capture_output=True, text=True
                    )
            except Exception as e:
                self.add_to_chat(f"スクリプト実行例外: {str(e)}")
                return

            # 成功
            if result.returncode == 0:
                output = f"実行結果:\n{result.stdout}" if result.stdout else "実行結果: (出力なし)"
                if result.stderr:
                    output += f"\n警告:\n{result.stderr}"
                self.add_to_chat(output)
                if attempt > 1:
                    self.add_to_chat(f"スクリプトは {attempt} 回目の試行で正常に実行されました。キャッシュを更新済みです。")
                return

            # エラー発生
            error_output = result.stderr or "(stderr空)"
            self.add_to_chat(f"実行エラー (試行 {attempt}/{self.max_fix_attempts}):\n{error_output}")

            if attempt >= self.max_fix_attempts:
                self.add_to_chat(f"最大修正試行回数 ({self.max_fix_attempts}) に達しました。自動修正を中断します。")
                return

            # APIにスクリプト全文 + エラーを送信して修正を依頼
            self.add_to_chat("AIに修正を依頼しています...")
            self.root.update()

            try:
                with open(script_path, 'r', encoding='utf-8') as f:
                    current_code = f.read()
            except Exception as e:
                self.add_to_chat(f"スクリプト読み込みエラー: {str(e)}")
                return

            fixed_response = self.attempt_execution_error_fix(
                current_code, error_output, error_output, user_input=user_input
            )

            if not fixed_response:
                self.add_to_chat("AIからの修正レスポンスを取得できませんでした。")
                return

            # 修正コードを抽出
            fixed_code = self.extract_command(fixed_response)
            if not fixed_code:
                self.add_to_chat("修正レスポンスからPythonコードを抽出できませんでした。")
                self.add_to_chat(f"AIレスポンス:\n{fixed_response[:500]}")
                return

            # キャッシュファイルを上書き
            if self.update_cached_script(script_path, fixed_code):
                self.add_to_chat(f"スクリプトを修正版で更新しました。再実行します...")
            else:
                self.add_to_chat("スクリプトファイルの更新に失敗しました。")
                return

    def execute_cached_script(self, script_path):
        """キャッシュされたスクリプトを実行（リトライループ付き）"""
        user_input = self._find_user_input_for_script(script_path) or 'キャッシュスクリプト実行'
        logging.info(f"キャッシュされたスクリプトを実行: {script_path}")
        self.execute_script_with_retry_loop(script_path, user_input)
    
    def load_history(self):
        """履歴データを読み込み"""
        try:
            with open(self.config['history_file'], 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.command_history = data.get('commands', [])
                self.usage_count = defaultdict(int, data.get('usage_count', {}))
        except FileNotFoundError:
            self.command_history = []
            self.usage_count = defaultdict(int)
    
    def save_history(self):
        """履歴データを保存"""
        data = {
            'commands': self.command_history[-self.config['max_history']:],
            'usage_count': dict(self.usage_count)
        }
        with open(self.config['history_file'], 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def create_widgets(self):
        """UIウィジェットを作成"""
        # メインフレーム
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 左側パネル（履歴・メニュー）
        left_frame = ttk.Frame(main_frame, width=300)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_frame.pack_propagate(False)
        
        # 履歴リストボックス
        ttk.Label(left_frame, text="コマンド履歴（使用頻度順）").pack(anchor=tk.W)
        self.history_listbox = tk.Listbox(left_frame, height=15)
        self.history_listbox.pack(fill=tk.BOTH, expand=True, pady=(5, 10))
        self.history_listbox.bind('<Double-Button-1>', self.on_history_select)
        self.history_listbox.bind('<Button-3>', self.show_history_context_menu)  # 右クリック
        
        # 履歴操作ボタン
        history_button_frame = ttk.Frame(left_frame)
        history_button_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Button(history_button_frame, text="履歴を更新", command=self.update_history_display).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        ttk.Button(history_button_frame, text="選択削除", command=self.delete_selected_history).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 0))
        
        # 履歴全削除ボタン
        ttk.Button(left_frame, text="履歴を全削除", command=self.clear_all_history).pack(fill=tk.X, pady=(2, 0))
        
        # 右側パネル（チャット・実行）
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # チャット表示エリア
        ttk.Label(right_frame, text="会話履歴").pack(anchor=tk.W)
        self.chat_display = scrolledtext.ScrolledText(right_frame, height=15, wrap=tk.WORD)
        self.chat_display.pack(fill=tk.BOTH, expand=True, pady=(5, 10))
        
        # 入力エリア
        ttk.Label(right_frame, text="要求を入力してください (Enterで送信):").pack(anchor=tk.W)
        self.input_text = scrolledtext.ScrolledText(right_frame, height=4, wrap=tk.WORD)
        self.input_text.pack(fill=tk.X, pady=(5, 10))
        self.input_text.bind('<Return>', self.on_enter_pressed)
        self.input_text.bind('<Control-Return>', self.insert_newline)
        
        # ボタンフレーム
        button_frame = ttk.Frame(right_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="クリア", command=self.clear_chat).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="システム情報", command=self.show_system_info).pack(side=tk.LEFT, padx=5)
        
        # 生成されたコマンド表示エリア
        ttk.Label(right_frame, text="生成されたコマンド:").pack(anchor=tk.W, pady=(10, 0))
        self.command_display = scrolledtext.ScrolledText(right_frame, height=3, wrap=tk.WORD)
        self.command_display.pack(fill=tk.X, pady=(5, 0))
        
        # 実行ボタン
        ttk.Button(right_frame, text="コマンドを実行", command=self.execute_command).pack(fill=tk.X, pady=(5, 0))
        
        # コンテキストメニューの作成
        self.history_context_menu = tk.Menu(self.root, tearoff=0)
        self.history_context_menu.add_command(label="実行", command=self.execute_selected_history)
        self.history_context_menu.add_command(label="削除", command=self.delete_selected_history)
        self.history_context_menu.add_separator()
        self.history_context_menu.add_command(label="詳細表示", command=self.show_history_details)
        
        # 初期表示更新
        self.update_history_display()
    
    def show_history_context_menu(self, event):
        """履歴リストボックスで右クリック時のコンテキストメニューを表示"""
        # クリック位置の項目を選択
        index = self.history_listbox.nearest(event.y)
        if index >= 0:
            self.history_listbox.selection_clear(0, tk.END)
            self.history_listbox.selection_set(index)
            
            # コンテキストメニューを表示
            try:
                self.history_context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                self.history_context_menu.grab_release()
    
    def execute_selected_history(self):
        """選択された履歴項目を実行"""
        selection = self.history_listbox.curselection()
        if not selection:
            return
        
        # 既存のon_history_selectメソッドと同じ処理
        event = type('Event', (), {'widget': self.history_listbox})()
        self.on_history_select(event)
    
    def show_history_details(self):
        """選択された履歴項目の詳細を表示"""
        selection = self.history_listbox.curselection()
        if not selection:
            messagebox.showwarning("警告", "詳細を表示する履歴項目を選択してください")
            return
        
        index = selection[0]
        
        # 使用頻度順でソートされたリストから対応するコマンドを取得
        sorted_commands = sorted(
            [(cmd, self.usage_count[cmd['command']]) for cmd in self.command_history],
            key=lambda x: x[1],
            reverse=True
        )
        
        if index >= len(sorted_commands):
            messagebox.showerror("エラー", "無効な選択です")
            return
        
        cmd_data = sorted_commands[index][0]
        usage_count = sorted_commands[index][1]
        
        # 詳細ウィンドウを作成
        detail_window = tk.Toplevel(self.root)
        detail_window.title("履歴詳細")
        detail_window.geometry("800x600")
        detail_window.resizable(True, True)
        
        # フレーム作成
        detail_frame = ttk.Frame(detail_window)
        detail_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 基本情報
        info_frame = ttk.LabelFrame(detail_frame, text="基本情報")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(info_frame, text=f"実行日時: {cmd_data['timestamp']}").pack(anchor=tk.W, padx=5, pady=2)
        ttk.Label(info_frame, text=f"使用回数: {usage_count}回").pack(anchor=tk.W, padx=5, pady=2)
        
        # ユーザー入力
        input_frame = ttk.LabelFrame(detail_frame, text="ユーザー入力")
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        input_text = tk.Text(input_frame, height=3, wrap=tk.WORD)
        input_text.pack(fill=tk.X, padx=5, pady=5)
        input_text.insert("1.0", cmd_data['user_input'])
        input_text.config(state=tk.DISABLED)
        
        # 生成されたコマンド
        command_frame = ttk.LabelFrame(detail_frame, text="生成されたコマンド")
        command_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        command_text = scrolledtext.ScrolledText(command_frame, wrap=tk.WORD)
        command_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        command_text.insert("1.0", cmd_data['command'])
        command_text.config(state=tk.DISABLED)
        
        # 完全なレスポンス
        response_frame = ttk.LabelFrame(detail_frame, text="完全なAIレスポンス")
        response_frame.pack(fill=tk.BOTH, expand=True)
        
        response_text = scrolledtext.ScrolledText(response_frame, wrap=tk.WORD)
        response_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        response_text.insert("1.0", cmd_data.get('full_response', 'レスポンスデータがありません'))
        response_text.config(state=tk.DISABLED)
        
        # 閉じるボタン
        ttk.Button(detail_frame, text="閉じる", command=detail_window.destroy).pack(pady=(10, 0))
    
    def on_enter_pressed(self, event):
        """Enterキーが押された時の処理"""
        # Shift+Enterで改行、Enterで送信
        if event.state & 0x1:  # Shiftが押されている
            return
        else:
            self.auto_generate_and_ask_execute()
            return 'break'  # デフォルトのEnter動作を無効化
    
    def insert_newline(self, event):
        """Ctrl+Enterで改行を挿入"""
        self.input_text.insert(tk.INSERT, '\n')
        return 'break'
    
    def auto_generate_and_ask_execute(self):
        """自動的にコマンドを生成し、実行確認を行う"""
        user_input = self.input_text.get("1.0", tk.END).strip()
        if not user_input:
            return
        
        # APIの確認（OpenRouterの場合はclientがNoneでも正常）
        if not hasattr(self, 'api_type') or self.api_type == "None":
            messagebox.showerror("エラー", "APIが初期化されていません。config.jsonを確認してください。")
            return
        
        # チャット履歴に追加
        self.add_to_chat(f"ユーザー: {user_input}")
        
        # 現在のユーザー入力を保存（スクリプトキャッシュ用）
        self._current_user_input = user_input
        
        # まずキャッシュからスクリプトを探す
        cached_script = self.get_cached_script(user_input)
        if cached_script:
            self.add_to_chat(f"キャッシュされたスクリプトを使用: {os.path.basename(cached_script)}")
            
            # キャッシュされたスクリプトの内容を読み取って危険操作チェック
            try:
                with open(cached_script, 'r', encoding='utf-8') as f:
                    script_content = f.read()
                
                if self.is_dangerous_operation(script_content):
                    result = messagebox.askyesno(
                        "危険操作の確認",
                        f"以下のスクリプトはファイルの削除・移動を含む危険な操作です。実行しますか？\n\nスクリプト: {os.path.basename(cached_script)}"
                    )
                    
                    if result:
                        self.execute_cached_script(cached_script)
                    else:
                        self.add_to_chat("危険な操作の実行がキャンセルされました")
                else:
                    # 安全な操作は自動実行
                    self.execute_cached_script(cached_script)
                    
            except Exception as e:
                self.add_to_chat(f"スクリプトファイルの読み取りエラー: {str(e)}")
                # エラーの場合は安全のため確認する
                result = messagebox.askyesno(
                    "スクリプト実行確認",
                    f"スクリプトの内容確認に失敗しました。実行しますか？\n\nスクリプト: {os.path.basename(cached_script)}"
                )
                
                if result:
                    self.execute_cached_script(cached_script)
                else:
                    self.add_to_chat("スクリプトの実行がキャンセルされました")
            
            # 入力フィールドをクリア
            self.input_text.delete("1.0", tk.END)
            return
        
        self.add_to_chat("コマンドを生成しています...")
        
        # 入力フィールドをクリア
        self.input_text.delete("1.0", tk.END)
        
        # UIを更新してからコマンド生成
        self.root.update()
        
        try:
            # システムプロンプト
            system_prompt = f"""あなたは以下の環境向けのコマンド生成アシスタントです。

**実行環境情報:**
{self.system_info_formatted}

ユーザーの要求に対して、この環境で実行できるPythonまたはPowerShellのスクリプトを生成してください。

**重要な指示:**
- ウェブ検索や外部サイトアクセスには、Pythonのwebbrowserモジュールやrequestsライブラリを使用してください
- Google検索: https://www.google.com/search?q=検索キーワード
- Amazon検索: https://www.amazon.co.jp/s?k=検索キーワード
  追加オプション:
  ・ Amazon直販のみ: &emi=AN1VRQENFRJNS
  ・ 在庫あり: &sort=-salesrank
  ・ 20%以上割引: &pct-off=20-
  ・ 20-50%割引: &pct-off=20-50
  ・ 3000円以上: &low-price=3000
  ・ 5000円以下: &high-price=5000
  ・ 価格帯指定: &low-price=3000&high-price=5000
  ・ 人気順: &s=popularity-rank
  ・ 価格安順: &s=price-asc-rank
  ・ 価格高順: &s=price-desc-rank
  ・ レビュー高評価順: &s=review-rank
  ・ 新しい順: &sort=-releasedate
- ファイル操作、データ処理、システム管理タスクに適したスクリプトを生成してください
- 実行環境に応じた最適なコマンドやライブラリを選択してください
- 実行不可能な要求の場合は、代替手段を提案してください
- **必ずPythonコードのみを生成し、pipコマンドやBashコマンドを含めないでください**
- ライブラリが必要な場合は、コメントで記載してください

**環境固有の考慮事項:**
- Linux環境: apt, yum等のパッケージマネージャーに応じたライブラリ使用
- Windows環境: Windows固有のパス区切り文字やコマンドプロンプト対応
- macOS環境: Homebrew等のパッケージマネージャー対応
- パッケージマネージャー: {', '.join(self.system_info.get('package_managers', ['pip']))}

以下の形式で応答してください：
1. 簡潔な説明
2. 実行可能なPythonコード（```pythonで囲む）
3. 必要に応じて注意事項

**コード生成例:**
```python
# requests, beautifulsoup4が必要です
import requests
from bs4 import BeautifulSoup

search_query = "検索したいキーワード"
# 実際の処理コード
```

**禁止事項:**
- pipコマンドをコード内に含めない
- Bashコマンドをコード内に含めない
- 実行できないコマンドを含めない"""

            # AI APIを呼び出し
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ]
            
            if self.api_type == "OpenRouter":
                # requestsベースのOpenRouter API処理
                api_response = self.get_openrouter_response(messages)
                if "error" in api_response:
                    raise Exception(api_response["error"])
                assistant_response = api_response["content"]
            elif self.api_type == "OpenAI":
                # 従来のOpenAI API処理
                response = self.client.chat.completions.create(
                    model=self.config['model'],
                    messages=messages,
                    max_tokens=self.config['max_tokens'],
                    temperature=self.config['temperature']
                )
                assistant_response = response.choices[0].message.content
            else:
                raise Exception("APIが初期化されていません")
            self.add_to_chat(f"アシスタント: {assistant_response}")

            # レスポンスからpip installが必要なライブラリを検出して自動インストール
            self.auto_install_from_response(assistant_response)

            # コマンド部分を抽出
            command = self.extract_command(assistant_response)
            if command:
                self.command_display.delete("1.0", tk.END)
                self.command_display.insert("1.0", command)
                
                # 履歴に保存
                self.save_command_to_history(user_input, command, assistant_response)
                
                # 危険な操作の場合のみ実行確認ダイアログを表示
                if self.is_dangerous_operation(command):
                    result = messagebox.askyesno(
                        "危険操作の確認",
                        f"以下のコマンドはファイルの削除・移動を含む危険な操作です。実行しますか？\n\n{command[:200]}{'...' if len(command) > 200 else ''}"
                    )
                    
                    if result:
                        self.execute_generated_command(command)
                    else:
                        self.add_to_chat("危険な操作の実行がキャンセルされました")
                else:
                    # 安全な操作は自動実行
                    self.execute_generated_command(command)
            else:
                self.add_to_chat("コマンドが生成されませんでした。要求を詳しく説明してください。")
                
        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            error_msg = f"コマンド生成に失敗しました: {str(e)}"
            self.add_to_chat(f"エラー: {error_msg}")
            self.add_to_chat(f"詳細: {error_detail}")
            
            # config.jsonの内容確認
            self.add_to_chat(f"設定確認 - API type: {getattr(self, 'api_type', 'unknown')}")
            if hasattr(self, 'config'):
                config_keys = list(self.config.keys())
                self.add_to_chat(f"設定キー: {config_keys}")
            
            # 自動修正を試行
            self.add_to_chat("エラーの自動修正を試行します...")
            try:
                fixed_response = self.attempt_error_fix(user_input, str(e), error_detail)
                if fixed_response:
                    self.add_to_chat(f"修正アシスタント: {fixed_response}")
                    
                    # 修正されたコマンドを抽出
                    command = self.extract_command(fixed_response)
                    if command:
                        self.command_display.delete("1.0", tk.END)
                        self.command_display.insert("1.0", command)
                        
                        # 履歴に保存
                        self.save_command_to_history(user_input, command, fixed_response)
                        
                        # 実行確認ダイアログを表示
                        result = messagebox.askyesno(
                            "修正されたコマンド実行確認",
                            f"エラーを修正しました。以下のコマンドを実行しますか？\n\n{command[:200]}{'...' if len(command) > 200 else ''}"
                        )
                        
                        if result:
                            # 修正されたコマンドを直接再実行（無限ループを防ぐため）
                            self.direct_execute_command(command)
                        else:
                            self.add_to_chat("修正されたコマンドの実行がキャンセルされました")
                    else:
                        self.add_to_chat("修正後もコマンドが生成されませんでした")
                else:
                    messagebox.showerror("エラー", f"{error_msg}\n\n自動修正も失敗しました")
            except Exception as fix_error:
                self.add_to_chat(f"自動修正でもエラーが発生しました: {str(fix_error)}")
                messagebox.showerror("エラー", f"{error_msg}\n\n自動修正も失敗しました")
    
    def generate_command(self):
        """ChatGPT APIを使用してコマンドを生成"""
        user_input = self.input_text.get("1.0", tk.END).strip()
        if not user_input:
            messagebox.showwarning("警告", "要求を入力してください")
            return
        
        # チャット履歴に追加
        self.add_to_chat(f"ユーザー: {user_input}")
        
        try:
            # システムプロンプト
            system_prompt = f"""あなたは以下の環境向けのコマンド生成アシスタントです。

**実行環境情報:**
{self.system_info_formatted}

ユーザーの要求に対して、この環境で実行できるPythonまたはPowerShellのスクリプトを生成してください。

**重要な指示:**
- ウェブ検索や外部サイトアクセスには、Pythonのwebbrowserモジュールやrequestsライブラリを使用してください
- Google検索: https://www.google.com/search?q=検索キーワード
- Amazon検索: https://www.amazon.co.jp/s?k=検索キーワード
  追加オプション:
  ・ Amazon直販のみ: &emi=AN1VRQENFRJNS
  ・ 在庫あり: &sort=-salesrank
  ・ 20%以上割引: &pct-off=20-
  ・ 20-50%割引: &pct-off=20-50
  ・ 3000円以上: &low-price=3000
  ・ 5000円以下: &high-price=5000
  ・ 価格帯指定: &low-price=3000&high-price=5000
  ・ 人気順: &s=popularity-rank
  ・ 価格安順: &s=price-asc-rank
  ・ 価格高順: &s=price-desc-rank
  ・ レビュー高評価順: &s=review-rank
  ・ 新しい順: &sort=-releasedate
- ファイル操作、データ処理、システム管理タスクに適したスクリプトを生成してください
- 実行環境に応じた最適なコマンドやライブラリを選択してください
- 実行不可能な要求の場合は、代替手段を提案してください
- **必ずPythonコードのみを生成し、pipコマンドやBashコマンドを含めないでください**
- ライブラリが必要な場合は、コメントで記載してください

**環境固有の考慮事項:**
- Linux環境: apt, yum等のパッケージマネージャーに応じたライブラリ使用
- Windows環境: Windows固有のパス区切り文字やコマンドプロンプト対応
- macOS環境: Homebrew等のパッケージマネージャー対応
- パッケージマネージャー: {', '.join(self.system_info.get('package_managers', ['pip']))}

以下の形式で応答してください：
1. 簡潔な説明
2. 実行可能なPythonコード（```pythonで囲む）
3. 必要に応じて注意事項

**コード生成例:**
```python
# requests, beautifulsoup4が必要です
import requests
from bs4 import BeautifulSoup

search_query = "検索したいキーワード"
# 実際の処理コード
```

**禁止事項:**
- pipコマンドをコード内に含めない
- Bashコマンドをコード内に含めない
- 実行できないコマンドを含めない"""

            # AI APIを呼び出し
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ]
            
            if self.api_type == "OpenRouter":
                # requestsベースのOpenRouter API処理
                api_response = self.get_openrouter_response(messages)
                if "error" in api_response:
                    raise Exception(api_response["error"])
                assistant_response = api_response["content"]
            elif self.api_type == "OpenAI":
                # 従来のOpenAI API処理
                response = self.client.chat.completions.create(
                    model=self.config['model'],
                    messages=messages,
                    max_tokens=self.config['max_tokens'],
                    temperature=self.config['temperature']
                )
                assistant_response = response.choices[0].message.content
            else:
                raise Exception("APIが初期化されていません")
            self.add_to_chat(f"アシスタント: {assistant_response}")

            # レスポンスからpip installが必要なライブラリを検出して自動インストール
            self.auto_install_from_response(assistant_response)

            # コマンド部分を抽出
            command = self.extract_command(assistant_response)
            if command:
                self.command_display.delete("1.0", tk.END)
                self.command_display.insert("1.0", command)
                
                # 履歴に保存
                self.save_command_to_history(user_input, command, assistant_response)
            
        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            error_msg = f"コマンド生成に失敗しました: {str(e)}"
            self.add_to_chat(f"エラー: {error_msg}")
            self.add_to_chat(f"詳細: {error_detail}")
            
            # config.jsonの内容確認
            self.add_to_chat(f"設定確認 - API type: {getattr(self, 'api_type', 'unknown')}")
            if hasattr(self, 'config'):
                config_keys = list(self.config.keys())
                self.add_to_chat(f"設定キー: {config_keys}")
            
            messagebox.showerror("エラー", f"{error_msg}\n\n詳細は会話履歴を確認してください")
        
        # 入力フィールドをクリア
        self.input_text.delete("1.0", tk.END)
    
    def attempt_error_fix(self, original_request, error_message, error_detail):
        """エラー発生時にAPIに修正を依頼"""
        try:
            fix_prompt = f"""前回のコマンド生成でエラーが発生しました。以下の情報を基に修正してください：

**元の要求:** {original_request}

**発生したエラー:** {error_message}

**エラー詳細:** {error_detail}

**修正指示:**
1. エラーの原因を分析してください
2. 修正されたコマンドを生成してください
3. エラーを回避する代替手段があれば提案してください

現在のOS: {platform.system()}
推奨言語: {"PowerShell" if platform.system() == "Windows" else "Python"}

修正されたコマンドを```で囲んで提供してください。"""

            messages = [
                {"role": "system", "content": "あなたはエラー修正専門のアシスタントです。コマンド生成エラーを分析し、修正されたコマンドを提供してください。"},
                {"role": "user", "content": fix_prompt}
            ]
            
            if self.api_type == "OpenRouter":
                # requestsベースのOpenRouter API処理
                api_response = self.get_openrouter_response(messages, timeout=120, max_retries=2)
                if "error" in api_response:
                    raise Exception(api_response["error"])
                return api_response["content"]
            elif self.api_type == "OpenAI":
                # 従来のOpenAI API処理
                response = self.client.chat.completions.create(
                    model=self.config['model'],
                    messages=messages,
                    max_tokens=self.config['max_tokens'],
                    temperature=0.3  # エラー修正では一貫性を重視
                )
                return response.choices[0].message.content
            else:
                raise Exception("APIが初期化されていません")
            
        except Exception as e:
            self.add_to_chat(f"エラー修正API呼び出しに失敗: {str(e)}")
            return None

    def attempt_execution_error_fix(self, failed_command, error_message, error_detail, user_input=None):
        """コマンド実行エラー時にAPIに修正を依頼"""
        try:
            user_request_line = ""
            if user_input:
                user_request_line = f"\n**元のユーザー要求:** {user_input}\n"

            fix_prompt = f"""以下のPythonスクリプトの実行でエラーが発生しました。修正してください：
{user_request_line}
**実行に失敗したスクリプト全文:**
```python
{failed_command}
```

**発生したエラー:**
```
{error_message}
```

**実行環境情報:**
{self.system_info_formatted}

**修正指示:**
1. エラーの原因を分析してください
2. 修正された**完全なPythonスクリプト**を生成してください（部分修正ではなく全体）
3. 必要に応じて別のアプローチを使ってください

修正されたPythonコード全体を```python で囲んで提供してください。"""

            messages = [
                {"role": "system", "content": "あなたはPythonスクリプト実行エラー修正専門のアシスタントです。実行に失敗したスクリプトを分析し、修正された完全なPythonコードを```pythonブロックで提供してください。説明は最小限にし、動作するコードを優先してください。"},
                {"role": "user", "content": fix_prompt}
            ]
            
            if self.api_type == "OpenRouter":
                # requestsベースのOpenRouter API処理
                api_response = self.get_openrouter_response(messages, timeout=120, max_retries=2)
                if "error" in api_response:
                    raise Exception(api_response["error"])
                return api_response["content"]
            elif self.api_type == "OpenAI":
                # 従来のOpenAI API処理
                response = self.client.chat.completions.create(
                    model=self.config['model'],
                    messages=messages,
                    max_tokens=self.config['max_tokens'],
                    temperature=0.3  # エラー修正では一貫性を重視
                )
                return response.choices[0].message.content
            else:
                raise Exception("APIが初期化されていません")
            
        except Exception as e:
            self.add_to_chat(f"実行エラー修正API呼び出しに失敗: {str(e)}")
            return None

    def extract_command(self, response):
        """レスポンスからコマンド部分を抽出（Python/Bashの混在を処理）"""
        lines = response.split('\n')
        command_lines = []
        in_code_block = False
        code_type = None
        
        for line in lines:
            stripped_line = line.strip()
            
            # コードブロックの開始/終了を検出
            if stripped_line.startswith('```'):
                if not in_code_block:
                    # コードブロック開始
                    in_code_block = True
                    # コードタイプを検出（python, bash, shell等）
                    code_type_match = stripped_line[3:].strip().lower()
                    if code_type_match in ['python', 'py']:
                        code_type = 'python'
                    elif code_type_match in ['bash', 'shell', 'sh']:
                        code_type = 'bash'
                    else:
                        code_type = 'unknown'
                else:
                    # コードブロック終了
                    in_code_block = False
                    code_type = None
                continue
            
            if in_code_block:
                # Bashコマンドの除外
                if code_type == 'bash':
                    continue
                
                # Pythonコードブロック内でもBashコマンドをスキップ
                if stripped_line.startswith(('pip install', 'apt-get', 'sudo', '$')):
                    continue
                
                # コメント内のBashコマンドもスキップ
                if stripped_line.startswith('#') and self.is_bash_command(stripped_line[1:].strip()):
                    continue
                
                # 明らかにBashコマンドの行をスキップ
                if self.is_bash_command(stripped_line):
                    continue
                
                # 行がBashコマンドで終わる場合はその部分を除去
                clean_line = self.clean_bash_from_line(line)
                if clean_line.strip():  # 空行でない場合のみ追加
                    command_lines.append(clean_line)
        
        return '\n'.join(command_lines) if command_lines else ""
    
    def is_bash_command(self, line):
        """行がBashコマンドかどうかを判定"""
        bash_patterns = [
            r'^pip\s+install',
            r'^sudo\s+',
            r'^apt-get\s+',
            r'^npm\s+',
            r'^yarn\s+',
            r'^curl\s+',
            r'^wget\s+',
            r'^git\s+',
            r'^cd\s+',
            r'^ls\s*$',
            r'^pwd\s*$',
            r'^echo\s+',
            r'^\$\s+',
            r'^chmod\s+',
            r'^mkdir\s+',
            r'^cp\s+',
            r'^mv\s+',
            r'^rm\s+'
        ]
        
        line = line.strip()
        return any(re.match(pattern, line, re.IGNORECASE) for pattern in bash_patterns)
    
    def clean_bash_from_line(self, line):
        """行からBashコマンド部分を除去"""
        # コメント行の場合、コメント後のBashコマンドまたはBashコマンドを暗示する文言を除去
        if '#' in line:
            parts = line.split('#', 1)
            if len(parts) == 2:
                comment_part = parts[1].strip()
                # Bashコマンドまたはインストール指示を含むコメントを除去
                if (self.is_bash_command(comment_part) or 
                    'pip install' in comment_part.lower() or
                    'コマンドでインストール' in comment_part or
                    'インストールできます' in comment_part):
                    # コメント部分がBashコマンド関連の場合、コメント行全体を除去
                    result = parts[0].rstrip()
                    return result if result.strip() else ""
        
        # 直接的なBashコマンドをチェック
        stripped = line.strip()
        if self.is_bash_command(stripped):
            return ""
        
        return line
    
    def is_python_code(self, command):
        """コマンドがPythonコードかどうかを判定"""
        python_keywords = ['import ', 'from ', 'def ', 'class ', 'if ', 'for ', 'while ', 'try:', 'except:', 'with ', 
                          'webbrowser', '= ', 'print(', 'open(', '.open(', '.get(', '.post(']
        return any(keyword in command for keyword in python_keywords)
    
    def is_dangerous_operation(self, command):
        """コマンドが危険な操作（ファイル削除・移動）かどうかを判定"""
        dangerous_patterns = [
            # ファイル削除
            r'\brm\s+', r'\bdel\s+', r'\bremove\s*\(', r'\bunlink\s*\(',
            r'os\.remove\s*\(', r'os\.unlink\s*\(', r'pathlib\.\w+\.unlink\s*\(',
            r'shutil\.rmtree\s*\(', r'Remove-Item\s+',
            # ファイル移動
            r'\bmv\s+', r'\bmove\s+', r'os\.rename\s*\(', r'shutil\.move\s*\(',
            r'pathlib\.\w+\.rename\s*\(', r'Move-Item\s+',
            # ディレクトリ削除
            r'\brmdir\s+', r'os\.rmdir\s*\(', r'Remove-Item\s+.*-Recurse'
        ]
        
        command_lower = command.lower()
        return any(re.search(pattern, command_lower) for pattern in dangerous_patterns)
    
    def auto_install_from_response(self, response):
        """AIレスポンスからpip install指示やコメント内のライブラリ要件を検出して自動インストール"""
        libs_to_install = set()

        # パターン1: pip install行を検出
        for line in response.split('\n'):
            stripped = line.strip().lstrip('$').strip()
            match = re.match(r'pip\s+install\s+(.+)', stripped, re.IGNORECASE)
            if match:
                for pkg in match.group(1).split():
                    if not pkg.startswith('-'):
                        libs_to_install.add(pkg)

        # パターン2: コメント内の「〇〇が必要」「〇〇ライブラリ」を検出
        # 例: "# requests, beautifulsoup4が必要です"
        # 例: "このコードを実行するには、`psutil`ライブラリが必要です"
        need_patterns = [
            r'`(\w[\w-]*)`\s*(?:ライブラリ|モジュール|パッケージ)?\s*(?:が|の)\s*(?:必要|インストール)',
            r'(\w[\w-]*)\s*(?:ライブラリ|モジュール|パッケージ)\s*(?:が|の)\s*(?:必要|インストール)',
        ]
        for pattern in need_patterns:
            for match in re.finditer(pattern, response):
                libs_to_install.add(match.group(1))

        # パターン3: コードブロック内のimportから不足を検出
        code_imports = set()
        in_code = False
        for line in response.split('\n'):
            stripped = line.strip()
            if stripped.startswith('```'):
                in_code = not in_code
                continue
            if in_code:
                if stripped.startswith('import '):
                    parts = stripped.split()
                    if len(parts) >= 2:
                        code_imports.add(parts[1].split('.')[0].split(',')[0])
                elif stripped.startswith('from ') and ' import ' in stripped:
                    parts = stripped.split()
                    if len(parts) >= 2:
                        code_imports.add(parts[1].split('.')[0])

        # 標準ライブラリを除外
        standard_libs = {
            'os', 'sys', 'json', 'time', 'datetime', 'random', 'math', 'urllib',
            'http', 'subprocess', 'threading', 'multiprocessing', 'collections',
            'itertools', 'functools', 'operator', 're', 'string', 'io', 'pathlib',
            'tempfile', 'shutil', 'glob', 'csv', 'xml', 'html', 'email', 'base64',
            'hashlib', 'hmac', 'uuid', 'pickle', 'copy', 'pprint', 'textwrap',
            'unicodedata', 'locale', 'calendar', 'zoneinfo', 'argparse', 'logging',
            'getpass', 'curses', 'platform', 'stat', 'filecmp',
            'tkinter', 'sqlite3', 'dbm', 'marshal', 'shelve', 'socket', 'ssl',
            'asyncio', 'concurrent', 'queue', 'sched', 'contextvars', 'abc',
            'types', 'weakref', 'gc', 'inspect', 'site', 'warnings', 'traceback',
            'webbrowser', 'struct', 'ctypes', 'typing', 'enum', 'dataclasses',
        }

        # import名→pipパッケージ名のマッピング
        pip_name_map = {
            'bs4': 'beautifulsoup4',
            'cv2': 'opencv-python',
            'PIL': 'Pillow',
            'sklearn': 'scikit-learn',
            'yaml': 'pyyaml',
            'gi': 'pygobject',
        }

        # コードのimportで不足しているものも追加
        for lib in code_imports:
            if lib not in standard_libs:
                try:
                    __import__(lib)
                except ImportError:
                    libs_to_install.add(pip_name_map.get(lib, lib))

        # 明示的に検出されたライブラリも不足チェック
        checked_libs = set()
        for lib in list(libs_to_install):
            import_name = lib
            # pipパッケージ名→import名の逆引き
            for imp_name, pip_name in pip_name_map.items():
                if pip_name == lib:
                    import_name = imp_name
                    break
            try:
                __import__(import_name)
                checked_libs.add(lib)  # インストール済み
            except ImportError:
                pass

        libs_to_install -= checked_libs
        libs_to_install -= standard_libs

        if not libs_to_install:
            return

        # 自動インストール実行
        self.add_to_chat(f"不足ライブラリを検出: {', '.join(libs_to_install)}")
        self.add_to_chat("自動インストールを実行します...")

        python_exe = self._get_python_executable() or sys.executable or "python"
        all_success = True
        for lib in libs_to_install:
            try:
                self.add_to_chat(f"pip install {lib} を実行中...")
                result = subprocess.run(
                    [python_exe, "-m", "pip", "install", lib],
                    capture_output=True, text=True, timeout=120
                )
                if result.returncode == 0:
                    self.add_to_chat(f"✓ {lib} のインストール完了")
                else:
                    # --break-system-packages付きでリトライ
                    result2 = subprocess.run(
                        [python_exe, "-m", "pip", "install", "--break-system-packages", lib],
                        capture_output=True, text=True, timeout=120
                    )
                    if result2.returncode == 0:
                        self.add_to_chat(f"✓ {lib} のインストール完了")
                    else:
                        self.add_to_chat(f"✗ {lib} のインストール失敗: {result2.stderr[:200]}")
                        all_success = False
            except Exception as e:
                self.add_to_chat(f"✗ {lib} のインストールエラー: {str(e)}")
                all_success = False

        if all_success:
            self.add_to_chat("全ライブラリのインストールが完了しました")

    def check_and_install_missing_libraries(self, command):
        """Pythonスクリプト内のimport文を解析し、不足ライブラリを自動インストール"""
        # Pythonコードかどうかをより詳細に判定
        if not (command.strip().startswith(('python', 'py')) or self.is_python_code(command)):
            return True
        
        # importパターンを検出（行ベースで正確な検出）
        imports = set()
        lines = command.split('\n')
        
        for line in lines:
            line = line.strip()
            # 'import module' パターン
            if line.startswith('import '):
                parts = line.split()
                if len(parts) >= 2:
                    module = parts[1].split('.')[0]  # トップレベルモジュール
                    imports.add(module)
            
            # 'from module import ...' パターン  
            elif line.startswith('from ') and ' import ' in line:
                parts = line.split()
                if len(parts) >= 4 and parts[0] == 'from' and 'import' in parts:
                    module = parts[1].split('.')[0]  # トップレベルモジュール
                    imports.add(module)
        
        # 標準ライブラリを除外
        standard_libs = {
            'os', 'sys', 'json', 'time', 'datetime', 'random', 'math', 'urllib', 
            'http', 'subprocess', 'threading', 'multiprocessing', 'collections',
            'itertools', 'functools', 'operator', 're', 'string', 'io', 'pathlib',
            'tempfile', 'shutil', 'glob', 'csv', 'xml', 'html', 'email', 'base64',
            'hashlib', 'hmac', 'uuid', 'pickle', 'copy', 'pprint', 'textwrap',
            'unicodedata', 'locale', 'calendar', 'zoneinfo', 'argparse', 'logging',
            'getpass', 'curses', 'platform', 'stat', 'filecmp', 'tempfile',
            'tkinter', 'sqlite3', 'dbm', 'marshal', 'shelve', 'socket', 'ssl',
            'asyncio', 'concurrent', 'queue', 'sched', 'contextvars', 'abc',
            'types', 'weakref', 'gc', 'inspect', 'site', 'warnings', 'traceback'
        }
        
        imports = imports - standard_libs
        
        if not imports:
            return True
        
        # 不足しているライブラリをチェック
        missing_libs = []
        for lib in imports:
            try:
                __import__(lib)
            except ImportError:
                missing_libs.append(lib)
        
        if missing_libs:
            return self.install_missing_libraries(missing_libs)
        
        return True
    
    def install_missing_libraries(self, missing_libs):
        """不足ライブラリのインストール（Debian/Ubuntu対応）"""
        # Debian/Ubuntu用のパッケージマッピング
        debian_packages = {
            'requests': 'python3-requests',
            'bs4': 'python3-bs4',
            'beautifulsoup4': 'python3-bs4',
            'BeautifulSoup': 'python3-bs4',
            'PIL': 'python3-pil',
            'cv2': 'python3-opencv',
            'numpy': 'python3-numpy',
            'pandas': 'python3-pandas',
            'matplotlib': 'python3-matplotlib',
            'scipy': 'python3-scipy',
            'sklearn': 'python3-sklearn',
            'flask': 'python3-flask',
            'django': 'python3-django',
            'psutil': 'python3-psutil',
            'yaml': 'python3-yaml',
            'lxml': 'python3-lxml'
        }
        
        # ユーザーに確認
        install_methods = []
        for lib in missing_libs:
            if lib in debian_packages:
                install_methods.append(f"apt: {debian_packages[lib]}")
            else:
                install_methods.append(f"pip: {lib}")
        
        message = f"以下のライブラリがインストールされていません:\n"
        message += "\n".join([f"- {lib} ({method})" for lib, method in zip(missing_libs, install_methods)])
        message += "\n\n自動的にインストールしますか？"
        
        result = messagebox.askyesno("ライブラリのインストール", message)
        
        if not result:
            return False
        
        self.add_to_chat(f"ライブラリをインストール中: {', '.join(missing_libs)}")
        
        all_success = True
        for lib in missing_libs:
            success = False
            
            # 1. Debianパッケージを試す
            if lib in debian_packages:
                try:
                    self.add_to_chat(f"apt経由で {debian_packages[lib]} をインストール中...")
                    install_result = subprocess.run(
                        ["sudo", "apt-get", "install", "-y", debian_packages[lib]],
                        capture_output=True,
                        text=True
                    )
                    
                    if install_result.returncode == 0:
                        self.add_to_chat(f"✓ {lib} ({debian_packages[lib]}) のインストールが完了しました")
                        success = True
                    else:
                        self.add_to_chat(f"apt失敗: {install_result.stderr}")
                        
                except Exception as e:
                    self.add_to_chat(f"apt実行エラー: {str(e)}")
            
            # 2. aptが失敗した場合、pipを試す
            if not success:
                try:
                    self.add_to_chat(f"pip経由で {lib} をインストール中...")
                    # --break-system-packagesフラグを使用
                    install_result = subprocess.run(
                        [self._get_python_executable() or "python", "-m", "pip", "install", "--break-system-packages", lib],
                        capture_output=True,
                        text=True
                    )
                    
                    if install_result.returncode == 0:
                        self.add_to_chat(f"✓ {lib} のpipインストールが完了しました")
                        success = True
                    else:
                        # 仮想環境での実行を提案
                        self.add_to_chat(f"pip失敗: {install_result.stderr}")
                        self.add_to_chat(f"仮想環境の使用を推奨します: python3 -m venv venv && source venv/bin/activate")
                        
                except Exception as e:
                    self.add_to_chat(f"pip実行エラー: {str(e)}")
            
            if not success:
                self.add_to_chat(f"✗ {lib} のインストールに失敗しました")
                all_success = False
        
        if all_success:
            self.add_to_chat("全てのライブラリのインストールが完了しました")
        else:
            self.add_to_chat("一部のライブラリのインストールに失敗しました")
            # 続行するかユーザーに確認
            continue_result = messagebox.askyesno(
                "インストール失敗", 
                "一部のライブラリのインストールに失敗しましたが、スクリプトの実行を続行しますか？"
            )
            return continue_result
        
        return all_success

    def direct_execute_command(self, command):
        """修正されたコマンドを直接実行（エラー修正機能なし）"""
        try:
            # デバッグ用ログ
            logging.info(f"実行しようとしているコマンド: {command[:200]}...")
            logging.info(f"プラットフォーム: {platform.system()}")
            
            # Pythonコードの場合、不足ライブラリをチェック・インストール
            if command.strip().startswith(('python', 'py', 'import', 'from')) or self.is_python_code(command):
                if not self.check_and_install_missing_libraries(command):
                    self.add_to_chat("ライブラリのインストールがキャンセルされました")
                    return
            
            # プラットフォームに応じてコマンドを実行
            if platform.system() == "Windows":
                if command.startswith(("python", "import", "from")) or self.is_python_code(command):
                    # Pythonコードとして実行
                    if not command.startswith("python"):
                        # 一時ファイルに保存して実行
                        import tempfile
                        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                            f.write(command)
                            temp_file = f.name
                        result = subprocess.run(["python", temp_file], capture_output=True, text=True, encoding='utf-8')
                        os.unlink(temp_file)
                    else:
                        result = subprocess.run(command, shell=True, capture_output=True, text=True, encoding='utf-8')
                else:
                    result = subprocess.run(["powershell", "-Command", command], capture_output=True, text=True, encoding='utf-8')
            else:
                if command.startswith(("python", "import", "from")) or self.is_python_code(command):
                    # Pythonコードとして実行
                    if not command.startswith("python"):
                        escaped = command.replace('"', '\\"')
                        command = f'python3 -c "{escaped}"'
                    result = subprocess.run(command, shell=True, capture_output=True, text=True, encoding='utf-8')
                else:
                    # Unix系でもshellを使用してコマンドを実行
                    result = subprocess.run(command, shell=True, capture_output=True, text=True, encoding='utf-8')
            
            # 実行結果を表示
            output = f"実行結果:\n{result.stdout}"
            if result.stderr:
                output += f"\nエラー:\n{result.stderr}"
            
            self.add_to_chat(output)
            
            # 使用回数を増加
            self.usage_count[command] += 1
            self.save_history()
            self.update_history_display()
            
        except Exception as e:
            error_msg = f"コマンド実行に失敗しました: {str(e)}"
            self.add_to_chat(f"エラー: {error_msg}")
    
    def execute_generated_command(self, command):
        """生成されたコマンドを実行（自動生成フロー用）"""
        try:
            # Pythonコードの場合 → スクリプト保存 + リトライループに委譲
            if self.is_python_code(command) and not command.startswith("python"):
                user_input = getattr(self, '_current_user_input', 'コマンド実行')

                script_path = self.save_python_script(user_input, command)
                if script_path:
                    self.add_to_chat(f"スクリプトを保存しました: {os.path.basename(script_path)}")
                    self.execute_script_with_retry_loop(script_path, user_input)
                else:
                    self.add_to_chat("スクリプト保存に失敗しました。一時ファイルで実行します。")
                    import tempfile
                    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                        f.write(command)
                        temp_file = f.name
                    result = subprocess.run([self._get_python_executable() or "python", temp_file], capture_output=True, text=True, encoding='utf-8')
                    output = f"実行結果:\n{result.stdout}"
                    if result.stderr:
                        output += f"\nエラー:\n{result.stderr}"
                    self.add_to_chat(output)
                    os.unlink(temp_file)

                # 使用回数を増加
                self.usage_count[command[:200]] += 1
                self.save_history()
                self.update_history_display()
                return

            # 非Pythonコマンド（PowerShell等）: 既存ロジック維持
            if platform.system() == "Windows":
                if command.startswith("python"):
                    result = subprocess.run(command, shell=True, capture_output=True, text=True, encoding='utf-8')
                else:
                    result = subprocess.run(["powershell", "-Command", command], capture_output=True, text=True, encoding='utf-8')
            else:
                result = subprocess.run(command, shell=True, capture_output=True, text=True, encoding='utf-8')

            # 実行結果を表示
            output = f"実行結果:\n{result.stdout}"
            if result.stderr:
                output += f"\nエラー:\n{result.stderr}"
            self.add_to_chat(output)

            # 非Pythonコマンドのエラー時は1回だけ修正試行（従来動作）
            if result.returncode != 0 and result.stderr:
                self.add_to_chat("実行エラーを検出しました。自動修正を試行します...")
                try:
                    fixed_response = self.attempt_execution_error_fix(command, result.stderr, result.stderr)
                    if fixed_response:
                        fixed_command = self.extract_command(fixed_response)
                        if fixed_command:
                            self.command_display.delete("1.0", tk.END)
                            self.command_display.insert("1.0", fixed_command)
                            self.add_to_chat("修正されたコマンドを実行します...")
                            self.direct_execute_command(fixed_command)
                        else:
                            self.add_to_chat("修正後もコマンドが生成されませんでした")
                    else:
                        self.add_to_chat("自動修正に失敗しました")
                except Exception as fix_error:
                    self.add_to_chat(f"自動修正でエラーが発生しました: {str(fix_error)}")

            # 使用回数を増加
            self.usage_count[command[:200]] += 1
            self.save_history()
            self.update_history_display()

        except Exception as e:
            error_msg = f"コマンド実行に失敗しました: {str(e)}"
            self.add_to_chat(f"エラー: {error_msg}")
    
    def execute_command(self):
        """生成されたコマンドを実行"""
        command = self.command_display.get("1.0", tk.END).strip()
        if not command:
            messagebox.showwarning("警告", "実行するコマンドがありません")
            return
        
        try:
            # デバッグ用ログ
            logging.info(f"実行しようとしているコマンド: {command[:200]}...")
            logging.info(f"プラットフォーム: {platform.system()}")
            
            # Pythonコードの場合、不足ライブラリをチェック・インストール
            if command.strip().startswith(('python', 'py', 'import', 'from')) or self.is_python_code(command):
                if not self.check_and_install_missing_libraries(command):
                    self.add_to_chat("ライブラリのインストールがキャンセルされました")
                    return
            
            # プラットフォームに応じてコマンドを実行
            if platform.system() == "Windows":
                if command.startswith(("python", "import", "from")) or self.is_python_code(command):
                    # Pythonコードとして実行
                    if not command.startswith("python"):
                        # 一時ファイルに保存して実行
                        import tempfile
                        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                            f.write(command)
                            temp_file = f.name
                        result = subprocess.run(["python", temp_file], capture_output=True, text=True, encoding='utf-8')
                        os.unlink(temp_file)
                    else:
                        result = subprocess.run(command, shell=True, capture_output=True, text=True, encoding='utf-8')
                else:
                    result = subprocess.run(["powershell", "-Command", command], capture_output=True, text=True, encoding='utf-8')
            else:
                if command.startswith(("python", "import", "from")) or self.is_python_code(command):
                    # Pythonコードとして実行
                    if not command.startswith("python"):
                        escaped = command.replace('"', '\\"')
                        command = f'python3 -c "{escaped}"'
                    result = subprocess.run(command, shell=True, capture_output=True, text=True, encoding='utf-8')
                else:
                    # Unix系でもshellを使用してコマンドを実行
                    result = subprocess.run(command, shell=True, capture_output=True, text=True, encoding='utf-8')
            
            # 実行結果を表示
            output = f"実行結果:\n{result.stdout}"
            if result.stderr:
                output += f"\nエラー:\n{result.stderr}"
            
            self.add_to_chat(output)
            
            # 使用回数を増加
            self.usage_count[command] += 1
            self.save_history()
            self.update_history_display()
            
        except Exception as e:
            error_msg = f"コマンド実行に失敗しました: {str(e)}"
            self.add_to_chat(f"エラー: {error_msg}")
            
            # 実行エラーの自動修正を試行
            result = messagebox.askyesno(
                "エラー修正",
                f"{error_msg}\n\nエラーの自動修正を試行しますか？"
            )
            
            if result:
                self.add_to_chat("実行エラーの自動修正を試行します...")
                try:
                    import traceback
                    error_detail = traceback.format_exc()
                    fixed_response = self.attempt_execution_error_fix(command, str(e), error_detail)
                    
                    if fixed_response:
                        self.add_to_chat(f"修正アシスタント: {fixed_response}")
                        
                        # 修正されたコマンドを抽出
                        fixed_command = self.extract_command(fixed_response)
                        if fixed_command:
                            self.command_display.delete("1.0", tk.END)
                            self.command_display.insert("1.0", fixed_command)
                            
                            # 修正されたコマンドの実行確認
                            retry_result = messagebox.askyesno(
                                "修正されたコマンド実行確認",
                                f"修正されたコマンドを実行しますか？\n\n{fixed_command[:200]}{'...' if len(fixed_command) > 200 else ''}"
                            )
                            
                            if retry_result:
                                self.direct_execute_command(fixed_command)
                            else:
                                self.add_to_chat("修正されたコマンドの実行がキャンセルされました")
                        else:
                            self.add_to_chat("修正後もコマンドが生成されませんでした")
                    else:
                        messagebox.showerror("エラー", "自動修正に失敗しました")
                except Exception as fix_error:
                    self.add_to_chat(f"自動修正でもエラーが発生しました: {str(fix_error)}")
                    messagebox.showerror("エラー", "自動修正に失敗しました")
            else:
                messagebox.showerror("エラー", error_msg)
    
    def save_command_to_history(self, user_input, command, full_response):
        """コマンドを履歴に保存"""
        history_item = {
            'timestamp': datetime.now().isoformat(),
            'user_input': user_input,
            'command': command,
            'full_response': full_response
        }
        self.command_history.append(history_item)
        self.save_history()
        self.update_history_display()
    
    def update_history_display(self):
        """履歴表示を更新（使用頻度順）"""
        self.history_listbox.delete(0, tk.END)
        
        # 使用頻度でソート
        sorted_commands = sorted(
            [(cmd, self.usage_count[cmd['command']]) for cmd in self.command_history],
            key=lambda x: x[1],
            reverse=True
        )
        
        for cmd_data, count in sorted_commands:
            display_text = f"[{count}回] {cmd_data['user_input'][:50]}..."
            self.history_listbox.insert(tk.END, display_text)
    
    def on_history_select(self, event):
        """履歴項目をダブルクリックした時の処理"""
        selection = self.history_listbox.curselection()
        if selection:
            index = selection[0]
            # 使用頻度順でソートされたリストから対応するコマンドを取得
            sorted_commands = sorted(
                [(cmd, self.usage_count[cmd['command']]) for cmd in self.command_history],
                key=lambda x: x[1],
                reverse=True
            )
            
            if index < len(sorted_commands):
                cmd_data = sorted_commands[index][0]
                command = cmd_data['command']
                
                self.command_display.delete("1.0", tk.END)
                self.command_display.insert("1.0", command)
                self.add_to_chat(f"履歴から選択: {cmd_data['user_input']}")
                self.add_to_chat(f"アシスタント: {cmd_data['full_response']}")
                
                # 危険な操作の場合のみ実行確認ダイアログを表示
                if self.is_dangerous_operation(command):
                    result = messagebox.askyesno(
                        "危険操作の確認",
                        f"以下のコマンドはファイルの削除・移動を含む危険な操作です。実行しますか？\n\n{command[:200]}{'...' if len(command) > 200 else ''}"
                    )
                    
                    if result:
                        self.execute_generated_command(command)
                    else:
                        self.add_to_chat("危険な操作の実行がキャンセルされました")
                else:
                    # 安全な操作は自動実行
                    self.execute_generated_command(command)
    
    def add_to_chat(self, message):
        """チャット表示エリアにメッセージを追加"""
        self.chat_display.insert(tk.END, f"{message}\n\n")
        self.chat_display.see(tk.END)
    
    def clear_chat(self):
        """チャット履歴をクリア"""
        self.chat_display.delete("1.0", tk.END)
    
    def show_system_info(self):
        """システム情報を表示"""
        # システム情報ウィンドウを作成
        info_window = tk.Toplevel(self.root)
        info_window.title("システム情報")
        info_window.geometry("800x600")
        info_window.resizable(True, True)
        
        # フレーム作成
        info_frame = ttk.Frame(info_window)
        info_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # AI送信用の簡略情報
        ai_frame = ttk.LabelFrame(info_frame, text="AI送信用システム情報")
        ai_frame.pack(fill=tk.X, pady=(0, 10))
        
        ai_text = tk.Text(ai_frame, height=3, wrap=tk.WORD)
        ai_text.pack(fill=tk.X, padx=5, pady=5)
        ai_text.insert("1.0", self.system_info_formatted)
        ai_text.config(state=tk.DISABLED)
        
        # 詳細システム情報
        detail_frame = ttk.LabelFrame(info_frame, text="詳細システム情報")
        detail_frame.pack(fill=tk.BOTH, expand=True)
        
        detail_text = scrolledtext.ScrolledText(detail_frame, wrap=tk.WORD)
        detail_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 詳細情報を整形して表示
        detail_info = []
        for key, value in self.system_info.items():
            if isinstance(value, list):
                detail_info.append(f"{key}: {', '.join(value) if value else 'None'}")
            else:
                detail_info.append(f"{key}: {value}")
        
        detail_text.insert("1.0", "\n".join(detail_info))
        detail_text.config(state=tk.DISABLED)
        
        # 閉じるボタン
        ttk.Button(info_frame, text="閉じる", command=info_window.destroy).pack(pady=(10, 0))
    
    def delete_selected_history(self):
        """選択された履歴項目を削除"""
        selection = self.history_listbox.curselection()
        if not selection:
            messagebox.showwarning("警告", "削除する履歴項目を選択してください")
            return
        
        index = selection[0]
        
        # 使用頻度順でソートされたリストから対応するコマンドを取得
        sorted_commands = sorted(
            [(cmd, self.usage_count[cmd['command']]) for cmd in self.command_history],
            key=lambda x: x[1],
            reverse=True
        )
        
        if index >= len(sorted_commands):
            messagebox.showerror("エラー", "無効な選択です")
            return
        
        cmd_data = sorted_commands[index][0]
        command_text = cmd_data['command']
        user_input = cmd_data['user_input']
        
        # 削除確認
        result = messagebox.askyesno(
            "削除確認",
            f"以下の履歴項目を削除しますか？\n\n要求: {user_input[:50]}{'...' if len(user_input) > 50 else ''}\nコマンド: {command_text[:50]}{'...' if len(command_text) > 50 else ''}"
        )
        
        if result:
            # 履歴から削除
            self.command_history.remove(cmd_data)
            
            # 使用回数も削除
            if command_text in self.usage_count:
                del self.usage_count[command_text]
            
            # キャッシュからも削除
            self.remove_from_script_cache(user_input)
            
            # 履歴を保存
            self.save_history()
            
            # 表示を更新
            self.update_history_display()
            
            self.add_to_chat(f"履歴項目を削除しました: {user_input[:30]}...")
    
    def clear_all_history(self):
        """全ての履歴を削除"""
        if not self.command_history:
            messagebox.showinfo("情報", "削除する履歴がありません")
            return
        
        result = messagebox.askyesno(
            "全削除確認",
            f"全ての履歴項目（{len(self.command_history)}件）を削除しますか？\n\nこの操作は元に戻せません。"
        )
        
        if result:
            # 履歴を全削除
            self.command_history.clear()
            self.usage_count.clear()
            
            # スクリプトキャッシュも全削除
            self.clear_all_script_cache()
            
            # 履歴を保存
            self.save_history()
            
            # 表示を更新
            self.update_history_display()
            
            self.add_to_chat("全ての履歴を削除しました")
    
    def remove_from_script_cache(self, user_input):
        """指定されたユーザー入力に対応するスクリプトキャッシュを削除"""
        try:
            script_hash = self.get_script_hash(user_input)
            if script_hash in self.script_cache:
                cache_data = self.script_cache[script_hash]
                script_path = cache_data['script_path']
                
                # ファイルを削除
                if os.path.exists(script_path):
                    os.remove(script_path)
                
                # キャッシュから削除
                del self.script_cache[script_hash]
                self.save_script_cache()
                
        except Exception as e:
            logging.error(f"スクリプトキャッシュ削除エラー: {e}")
    
    def clear_all_script_cache(self):
        """全てのスクリプトキャッシュを削除"""
        try:
            # 全てのキャッシュファイルを削除
            for script_hash, cache_data in self.script_cache.items():
                script_path = cache_data['script_path']
                if os.path.exists(script_path):
                    os.remove(script_path)
            
            # キャッシュディレクトリ内の全ファイルを削除
            if os.path.exists(self.script_cache_dir):
                import shutil
                for filename in os.listdir(self.script_cache_dir):
                    file_path = os.path.join(self.script_cache_dir, filename)
                    if os.path.isfile(file_path) and filename.startswith('script_'):
                        os.remove(file_path)
            
            # キャッシュデータをクリア
            self.script_cache.clear()
            self.save_script_cache()
            
        except Exception as e:
            logging.error(f"全スクリプトキャッシュ削除エラー: {e}")

def main():
    root = tk.Tk()
    app = CommandAssistantApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()