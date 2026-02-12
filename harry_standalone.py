#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Harry Command Assistant - 完全スタンドアローン版
Pythonインストール機能付き
"""

import json
import requests
import subprocess
import tempfile
import os
import sys
import platform
import re
import time
import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk
import urllib.request
import shutil
import webbrowser

class HarryStandalone:
    def __init__(self, root):
        self.root = root
        self.root.title("Harry Command Assistant - スタンドアローン版")
        self.root.geometry("1000x700")
        
        # 設定とデータの初期化
        self.max_fix_attempts = 3
        self.python_path = None
        
        # Python環境をチェック
        self.check_python_environment()
        
        # 設定ファイルを読み込み
        self.load_config()
        
        # UI要素の作成
        self.create_widgets()
    
    def check_python_environment(self):
        """Python環境をチェックし、必要に応じてインストールを提案"""
        try:
            # 現在のPython実行パスを取得
            self.python_path = sys.executable
            python_version = sys.version
            print(f"[OK] Python環境が見つかりました: {python_version}")
            return True
        except Exception as e:
            print(f"[ERROR] Python環境の確認に失敗: {str(e)}")
            # Pythonがない場合のインストール処理
            self.install_python()
            return False
    
    def install_python(self):
        """Pythonの自動インストール"""
        if platform.system() == "Windows":
            self.install_python_windows()
        else:
            self.show_python_install_instructions()
    
    def install_python_windows(self):
        """Windows用Pythonインストール"""
        response = messagebox.askyesno(
            "Python未インストール",
            "Pythonがインストールされていません。\n自動的にPython 3.11をダウンロード・インストールしますか？"
        )
        
        if response:
            try:
                print("[INSTALL] Python 3.11をダウンロード中...")
                
                # Python 3.11の公式インストーラーURL
                python_url = "https://www.python.org/ftp/python/3.11.8/python-3.11.8-amd64.exe"
                installer_path = os.path.join(os.environ['TEMP'], "python-installer.exe")
                
                # ダウンロード
                urllib.request.urlretrieve(python_url, installer_path)
                print("[OK] Pythonインストーラーをダウンロードしました")
                
                # インストール実行
                print("[INSTALL] Pythonをインストール中...")
                install_cmd = [
                    installer_path,
                    "/quiet",
                    "InstallAllUsers=1",
                    "PrependPath=1",
                    "Include_test=0"
                ]
                
                result = subprocess.run(install_cmd, capture_output=True, text=True)
                
                if result.returncode == 0:
                    print("[OK] Pythonのインストールが完了しました")
                    messagebox.showinfo("成功", "Pythonのインストールが完了しました。\nアプリケーションを再起動してください。")
                    
                    # インストーラーファイルを削除
                    try:
                        os.remove(installer_path)
                    except:
                        pass
                    
                    # アプリケーションを終了
                    self.root.quit()
                else:
                    print(f"[ERROR] Pythonインストールに失敗: {result.stderr}")
                    messagebox.showerror("エラー", "Pythonのインストールに失敗しました。")
                    
            except Exception as e:
                print(f"[ERROR] インストール例外: {str(e)}")
                messagebox.showerror("エラー", f"インストール中にエラーが発生しました：{str(e)}")
        else:
            self.show_python_install_instructions()
    
    def show_python_install_instructions(self):
        """Python手動インストール手順を表示"""
        instructions = """
Python インストール手順:

1. https://www.python.org/downloads/ にアクセス
2. 最新版のPython（3.11以降）をダウンロード
3. インストーラーを実行
4. 「Add Python to PATH」にチェックを入れる
5. インストール完了後、このアプリケーションを再起動

または、Microsoft Storeから「Python 3.11」をインストールすることもできます。
        """
        messagebox.showinfo("Python インストール手順", instructions)
    
    def load_config(self):
        """設定ファイルを読み込み"""
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print("[OK] 設定ファイルを読み込みました")
        except FileNotFoundError:
            # デフォルト設定を作成
            self.config = {
                "OPENROUTER_API_KEY": "YOUR_OPENROUTER_API_KEY_HERE",
                "OPENROUTER_API_ENDPOINT": "https://api.openrouter.ai/api/v1/chat/completions",
                "model": "openai/gpt-4o-mini",
                "max_tokens": 1000,
                "temperature": 0.7,
                "history_file": "command_history.json",
                "max_history": 100
            }
            self.save_config()
            print("[OK] デフォルト設定ファイルを作成しました")
    
    def save_config(self):
        """設定ファイルを保存"""
        try:
            with open('config.json', 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[ERROR] 設定保存エラー: {str(e)}")
    
    def create_widgets(self):
        """UI要素を作成"""
        # メインフレーム
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # タイトル
        title_label = ttk.Label(main_frame, text="🐕 Harry Command Assistant", 
                               font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 10))
        
        # API設定フレーム
        config_frame = ttk.LabelFrame(main_frame, text="API設定", padding=10)
        config_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(config_frame, text="OpenRouter API Key:").pack(anchor=tk.W)
        self.api_key_entry = ttk.Entry(config_frame, width=60, show="*")
        self.api_key_entry.pack(fill=tk.X, pady=(0, 5))
        self.api_key_entry.insert(0, self.config.get("OPENROUTER_API_KEY", ""))
        
        save_config_btn = ttk.Button(config_frame, text="設定を保存", command=self.save_api_config)
        save_config_btn.pack(anchor=tk.E)
        
        # 入力フレーム
        input_frame = ttk.LabelFrame(main_frame, text="コマンド要求", padding=10)
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.input_text = scrolledtext.ScrolledText(input_frame, height=3, wrap=tk.WORD)
        self.input_text.pack(fill=tk.X, pady=(0, 5))
        
        button_frame = ttk.Frame(input_frame)
        button_frame.pack(fill=tk.X)
        
        generate_btn = ttk.Button(button_frame, text="コード生成", command=self.generate_and_execute)
        generate_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        clear_btn = ttk.Button(button_frame, text="クリア", command=self.clear_input)
        clear_btn.pack(side=tk.LEFT)
        
        # 結果表示フレーム
        result_frame = ttk.LabelFrame(main_frame, text="実行結果", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True)
        
        self.result_text = scrolledtext.ScrolledText(result_frame, height=20, wrap=tk.WORD,
                                                    font=("Consolas", 9))
        self.result_text.pack(fill=tk.BOTH, expand=True)
        
        # ステータスバー
        self.status_var = tk.StringVar()
        self.status_var.set("準備完了")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(fill=tk.X, pady=(5, 0))
    
    def save_api_config(self):
        """API設定を保存"""
        api_key = self.api_key_entry.get().strip()
        if api_key and api_key != "YOUR_OPENROUTER_API_KEY_HERE":
            self.config["OPENROUTER_API_KEY"] = api_key
            self.save_config()
            messagebox.showinfo("成功", "API設定を保存しました")
        else:
            messagebox.showwarning("警告", "有効なAPIキーを入力してください")
    
    def clear_input(self):
        """入力をクリア"""
        self.input_text.delete(1.0, tk.END)
    
    def add_result(self, text):
        """結果テキストに追加"""
        self.result_text.insert(tk.END, f"{text}\n")
        self.result_text.see(tk.END)
        self.root.update()
    
    def get_ai_response(self, user_input, system_prompt=None):
        """AIレスポンスを取得"""
        if not self.config.get("OPENROUTER_API_KEY") or self.config["OPENROUTER_API_KEY"] == "YOUR_OPENROUTER_API_KEY_HERE":
            self.add_result("[ERROR] OpenRouter APIキーが設定されていません")
            return None
            
        endpoint = self.config.get("OPENROUTER_API_ENDPOINT")
        api_key = self.config.get("OPENROUTER_API_KEY")
        model = self.config.get("model", "openai/gpt-4o-mini")
        
        if not system_prompt:
            system_prompt = """あなたは実行環境向けのコマンド生成アシスタントです。

**実行環境情報:**
OS: Windows 11 | Python: 3.13.5

ユーザーの要求に対して、実行できるPythonスクリプトを生成してください。

**重要な指示:**
- webbrowserモジュールを使用してウェブ検索を行ってください
- Google検索: https://www.google.com/search?q=検索キーワード
- Amazon検索: https://www.amazon.co.jp/s?k=検索キーワード
- 必ずPythonコードのみを生成してください
- pipコマンドやBashコマンドを含めないでください
- 標準ライブラリを優先的に使用してください

以下の形式で応答してください：
1. 簡潔な説明
2. 実行可能なPythonコード（```pythonで囲む）

**例:**
```python
import webbrowser
search_query = "検索キーワード"
url = f"https://www.google.com/search?q={search_query}"
webbrowser.open(url)
```"""

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ],
            "temperature": self.config.get("temperature", 0.7),
            "max_tokens": self.config.get("max_tokens", 1000)
        }
        
        try:
            self.status_var.set("AI処理中...")
            self.add_result(f"[AI] リクエスト: {user_input}")
            
            response = requests.post(endpoint, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            if 'choices' in result and len(result['choices']) > 0:
                content = result['choices'][0]['message']['content']
                self.add_result("[OK] AIレスポンスを受信しました")
                return content
            else:
                self.add_result("[ERROR] AIレスポンスが無効です")
                return None
                
        except Exception as e:
            self.add_result(f"[ERROR] API呼び出しエラー: {str(e)}")
            return None
        finally:
            self.status_var.set("準備完了")
    
    def extract_python_code(self, response):
        """レスポンスからPythonコードを抽出"""
        if not response:
            return None
            
        lines = response.split('\n')
        command_lines = []
        in_code_block = False
        
        for line in lines:
            stripped_line = line.strip()
            
            if stripped_line.startswith('```python'):
                in_code_block = True
                continue
            elif stripped_line.startswith('```') and in_code_block:
                in_code_block = False
                continue
            
            if in_code_block:
                if not stripped_line.startswith(('pip install', 'pip3 install')):
                    command_lines.append(line)
        
        return '\n'.join(command_lines) if command_lines else None
    
    def detect_missing_libraries(self, error_text):
        """エラーメッセージから不足ライブラリを検出"""
        missing_libs = []
        
        module_pattern = r"No module named '([^']+)'"
        matches = re.findall(module_pattern, error_text)
        missing_libs.extend(matches)
        
        import_pattern = r"cannot import name '([^']+)' from '([^']+)'"
        matches = re.findall(import_pattern, error_text)
        for match in matches:
            missing_libs.append(match[1])
        
        lib_mapping = {
            'PIL': 'Pillow',
            'cv2': 'opencv-python',
            'bs4': 'beautifulsoup4',
            'sklearn': 'scikit-learn',
            'yaml': 'PyYAML'
        }
        
        mapped_libs = []
        for lib in missing_libs:
            mapped_libs.append(lib_mapping.get(lib, lib))
        
        return list(set(mapped_libs))
    
    def install_library(self, library_name):
        """ライブラリを自動インストール"""
        try:
            self.add_result(f"[INSTALL] {library_name} をインストール中...")
            self.status_var.set(f"インストール中: {library_name}")
            
            if self.python_path:
                result = subprocess.run([self.python_path, '-m', 'pip', 'install', library_name],
                                      capture_output=True, text=True, encoding='utf-8')
            else:
                result = subprocess.run([sys.executable, '-m', 'pip', 'install', library_name],
                                      capture_output=True, text=True, encoding='utf-8')
            
            if result.returncode == 0:
                self.add_result(f"[OK] {library_name} のインストールが完了しました")
                return True
            else:
                self.add_result(f"[ERROR] {library_name} のインストールに失敗: {result.stderr}")
                return False
        except Exception as e:
            self.add_result(f"[ERROR] インストール例外: {str(e)}")
            return False
        finally:
            self.status_var.set("準備完了")
    
    def execute_script_with_auto_fix(self, code, original_request):
        """自動修正機能付きスクリプト実行"""
        attempt = 0
        current_code = code
        
        while attempt < self.max_fix_attempts:
            attempt += 1
            self.add_result(f"\n[ATTEMPT {attempt}] スクリプト実行試行")
            self.status_var.set(f"実行中 (試行 {attempt})")
            
            if not current_code:
                self.add_result("[ERROR] 実行するコードがありません")
                return False
            
            self.add_result("[CODE] 実行コード:")
            self.add_result("-" * 30)
            self.add_result(current_code)
            self.add_result("-" * 30)
            
            try:
                with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                    f.write(current_code)
                    temp_file = f.name
                
                self.add_result("[RUN] スクリプト実行中...")
                
                if self.python_path:
                    result = subprocess.run([self.python_path, temp_file], 
                                          capture_output=True, text=True, encoding='utf-8')
                else:
                    result = subprocess.run([sys.executable, temp_file], 
                                          capture_output=True, text=True, encoding='utf-8')
                
                if result.stdout:
                    self.add_result("[RESULT] 実行結果:")
                    self.add_result(result.stdout)
                
                if result.returncode == 0:
                    self.add_result("[SUCCESS] スクリプトが正常に実行されました")
                    self.status_var.set("実行成功")
                    return True
                else:
                    error_message = result.stderr
                    self.add_result(f"[ERROR] 実行エラー:")
                    self.add_result(error_message)
                    
                    # ライブラリ不足エラーの場合、自動インストール
                    missing_libs = self.detect_missing_libraries(error_message)
                    if missing_libs:
                        self.add_result(f"[DETECT] 不足ライブラリ: {missing_libs}")
                        
                        all_installed = True
                        for lib in missing_libs:
                            if not self.install_library(lib):
                                all_installed = False
                        
                        if all_installed:
                            self.add_result("[RETRY] ライブラリインストール後に再試行...")
                            continue
                    
                    # AIでエラー修正
                    if attempt < self.max_fix_attempts:
                        self.add_result("[FIX] AIによるエラー修正を試行...")
                        fixed_response = self.fix_script_with_ai(current_code, error_message)
                        
                        if fixed_response:
                            fixed_code = self.extract_python_code(fixed_response)
                            if fixed_code and fixed_code != current_code:
                                self.add_result("[AI] 修正されたコードを受信しました")
                                current_code = fixed_code
                                continue
                            else:
                                self.add_result("[WARNING] 有効な修正コードが生成されませんでした")
                        else:
                            self.add_result("[ERROR] AI修正に失敗しました")
                    
                    self.status_var.set("実行失敗")
                    return False
                    
            except Exception as e:
                self.add_result(f"[ERROR] スクリプト実行例外: {str(e)}")
                self.status_var.set("実行エラー")
                return False
            finally:
                try:
                    os.remove(temp_file)
                except:
                    pass
        
        self.add_result(f"[FAILED] {self.max_fix_attempts}回の試行後も修正できませんでした")
        self.status_var.set("修正失敗")
        return False
    
    def fix_script_with_ai(self, code, error_message):
        """AIを使ってスクリプトを修正"""
        fix_prompt = f"""以下のPythonスクリプトでエラーが発生しました。修正してください：

**エラーが発生したコード:**
```python
{code}
```

**エラーメッセージ:** 
{error_message}

**修正要求:**
- エラーを修正した実行可能なPythonコードを生成してください
- 標準ライブラリを優先的に使用してください
- 外部ライブラリが必要な場合は、一般的で軽量なものを選択してください
- 修正されたコードのみを```python```で囲んで回答してください"""

        system_prompt = """あなたはPythonコードエラー修正の専門家です。
エラーメッセージを分析し、動作する修正されたコードを提供してください。
標準ライブラリを最優先で使用し、シンプルで確実に動作するコードを生成してください。"""

        return self.get_ai_response(fix_prompt, system_prompt)
    
    def generate_and_execute(self):
        """コード生成と実行"""
        user_input = self.input_text.get("1.0", tk.END).strip()
        if not user_input:
            messagebox.showwarning("警告", "要求を入力してください")
            return
        
        self.result_text.delete(1.0, tk.END)
        self.add_result("=" * 60)
        self.add_result("Harry Command Assistant - 実行開始")
        self.add_result("=" * 60)
        
        # AIでコマンド生成
        response = self.get_ai_response(user_input)
        if not response:
            self.add_result("[ERROR] コマンド生成に失敗しました")
            return
        
        # Pythonコードを抽出
        code = self.extract_python_code(response)
        if not code:
            self.add_result("[ERROR] Pythonコードの抽出に失敗しました")
            self.add_result("AIレスポンス:")
            self.add_result(response[:500] + "..." if len(response) > 500 else response)
            return
        
        # 自動修正機能付きでスクリプトを実行
        success = self.execute_script_with_auto_fix(code, user_input)
        
        if success:
            self.add_result("\n[SUCCESS] 処理完了!")
        else:
            self.add_result("\n[FAILED] 処理失敗")
        
        self.add_result("=" * 60)

def main():
    """メイン実行関数"""
    root = tk.Tk()
    app = HarryStandalone(root)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("\n[INFO] アプリケーションを終了します")
    except Exception as e:
        print(f"[ERROR] アプリケーションエラー: {str(e)}")

if __name__ == "__main__":
    main()