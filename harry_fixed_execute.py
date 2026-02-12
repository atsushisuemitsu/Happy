#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Harry Command Assistant - 修正版
Pythonスクリプトを正しく実行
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
import webbrowser
import hashlib
from datetime import datetime

class HarryFixedExecute:
    def __init__(self, root):
        self.root = root
        self.root.title("Harry Command Assistant - 修正版")
        self.root.geometry("1000x700")
        
        # 設定とデータの初期化
        self.max_fix_attempts = 3
        self.python_executable = self.find_python_executable()
        self.load_config()
        self.init_script_cache()
        
        # UI要素の作成
        self.create_widgets()
    
    def find_python_executable(self):
        """正しいPythonインタープリターを見つける"""
        # EXE化されているかチェック
        if getattr(sys, 'frozen', False):
            # EXE化されている場合、Pythonを探す
            if platform.system() == "Windows":
                # 一般的なPythonのパスを試す
                python_paths = [
                    "python.exe",
                    "python3.exe",
                    r"C:\Python\python.exe",
                    r"C:\Python3\python.exe",
                    r"C:\Python37\python.exe",
                    r"C:\Python38\python.exe",
                    r"C:\Python39\python.exe",
                    r"C:\Python310\python.exe",
                    r"C:\Python311\python.exe",
                    r"C:\Python312\python.exe",
                    r"C:\Python313\python.exe",
                    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python", "Python*", "python.exe"),
                ]
                
                # PATHからpythonを探す
                try:
                    result = subprocess.run(["where", "python"], capture_output=True, text=True)
                    if result.returncode == 0:
                        python_path = result.stdout.strip().split('\n')[0]
                        if os.path.exists(python_path):
                            print(f"[INFO] Pythonを検出: {python_path}")
                            return python_path
                except:
                    pass
                
                # py launcherを試す
                try:
                    result = subprocess.run(["py", "--version"], capture_output=True, text=True)
                    if result.returncode == 0:
                        print("[INFO] Python Launcher (py)を使用します")
                        return "py"
                except:
                    pass
                
                # デフォルト
                return "python"
            else:
                return "python3"
        else:
            # 通常のPython環境
            return sys.executable
    
    def init_script_cache(self):
        """スクリプトキャッシュの初期化"""
        self.script_cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "script_cache")
        os.makedirs(self.script_cache_dir, exist_ok=True)
        
        # キャッシュ管理ファイル
        self.cache_file = os.path.join(self.script_cache_dir, "cache_index.json")
        if os.path.exists(self.cache_file):
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                self.cache_index = json.load(f)
        else:
            self.cache_index = {}
    
    def save_cache_index(self):
        """キャッシュインデックスを保存"""
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(self.cache_index, f, indent=2, ensure_ascii=False)
    
    def load_config(self):
        """設定ファイルを読み込み"""
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print("[OK] 設定ファイルを読み込みました")
        except FileNotFoundError:
            self.config = {
                "OPENROUTER_API_KEY": "YOUR_OPENROUTER_API_KEY_HERE",
                "OPENROUTER_API_ENDPOINT": "https://api.openrouter.ai/api/v1/chat/completions",
                "model": "openai/gpt-4o-mini",
                "max_tokens": 1000,
                "temperature": 0.7
            }
            self.save_config()
    
    def save_config(self):
        """設定ファイルを保存"""
        with open('config.json', 'w', encoding='utf-8') as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)
    
    def create_widgets(self):
        """UI要素を作成"""
        # メインフレーム
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # タイトル
        title_label = ttk.Label(main_frame, text="🐕 Harry Command Assistant - 修正版", 
                               font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 10))
        
        # Python情報表示
        python_info = ttk.Label(main_frame, text=f"Python: {self.python_executable}", 
                               font=("Arial", 9), foreground="gray")
        python_info.pack(pady=(0, 5))
        
        # 入力フレーム
        input_frame = ttk.LabelFrame(main_frame, text="コマンド要求", padding=10)
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.input_text = scrolledtext.ScrolledText(input_frame, height=3, wrap=tk.WORD)
        self.input_text.pack(fill=tk.X, pady=(0, 5))
        
        # ボタンフレーム
        button_frame = ttk.Frame(input_frame)
        button_frame.pack(fill=tk.X)
        
        generate_btn = ttk.Button(button_frame, text="生成＆実行", command=self.generate_and_execute,
                                 style="Accent.TButton")
        generate_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.auto_exec_var = tk.BooleanVar(value=True)
        auto_exec_cb = ttk.Checkbutton(button_frame, text="自動実行", variable=self.auto_exec_var)
        auto_exec_cb.pack(side=tk.LEFT, padx=(0, 5))
        
        clear_btn = ttk.Button(button_frame, text="クリア", command=self.clear_input)
        clear_btn.pack(side=tk.LEFT)
        
        # キャッシュ済みスクリプトフレーム
        cache_frame = ttk.LabelFrame(main_frame, text="保存済みスクリプト", padding=10)
        cache_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.cache_listbox = tk.Listbox(cache_frame, height=4)
        self.cache_listbox.pack(fill=tk.X, pady=(0, 5))
        self.cache_listbox.bind('<Double-Button-1>', self.execute_cached_script)
        
        cache_btn_frame = ttk.Frame(cache_frame)
        cache_btn_frame.pack(fill=tk.X)
        
        exec_cache_btn = ttk.Button(cache_btn_frame, text="選択を実行", 
                                   command=lambda: self.execute_cached_script(None))
        exec_cache_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        open_folder_btn = ttk.Button(cache_btn_frame, text="フォルダを開く", 
                                    command=self.open_script_folder)
        open_folder_btn.pack(side=tk.LEFT)
        
        # 結果表示フレーム
        result_frame = ttk.LabelFrame(main_frame, text="実行結果", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True)
        
        self.result_text = scrolledtext.ScrolledText(result_frame, height=15, wrap=tk.WORD,
                                                    font=("Consolas", 9))
        self.result_text.pack(fill=tk.BOTH, expand=True)
        
        # ステータスバー
        self.status_var = tk.StringVar()
        self.status_var.set("準備完了")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(fill=tk.X, pady=(5, 0))
        
        # キャッシュリストを更新
        self.update_cache_list()
    
    def update_cache_list(self):
        """キャッシュリストを更新"""
        self.cache_listbox.delete(0, tk.END)
        for request, info in self.cache_index.items():
            display_text = f"{info['timestamp']}: {request[:50]}..."
            self.cache_listbox.insert(tk.END, display_text)
    
    def open_script_folder(self):
        """スクリプトフォルダを開く"""
        if platform.system() == "Windows":
            os.startfile(self.script_cache_dir)
        else:
            subprocess.run(["open" if platform.system() == "Darwin" else "xdg-open", 
                           self.script_cache_dir])
    
    def execute_cached_script(self, event):
        """キャッシュされたスクリプトを実行"""
        selection = self.cache_listbox.curselection()
        if not selection:
            messagebox.showwarning("警告", "スクリプトを選択してください")
            return
        
        index = selection[0]
        request = list(self.cache_index.keys())[index]
        info = self.cache_index[request]
        script_path = info['path']
        
        if os.path.exists(script_path):
            self.result_text.delete(1.0, tk.END)
            self.add_result(f"[CACHED] キャッシュ済みスクリプトを実行: {os.path.basename(script_path)}")
            self.add_result(f"[REQUEST] {request}")
            
            with open(script_path, 'r', encoding='utf-8') as f:
                code = f.read()
            
            self.execute_script(code, script_path, is_cached=True)
        else:
            messagebox.showerror("エラー", "スクリプトファイルが見つかりません")
    
    def clear_input(self):
        """入力をクリア"""
        self.input_text.delete(1.0, tk.END)
    
    def add_result(self, text):
        """結果テキストに追加"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.result_text.insert(tk.END, f"[{timestamp}] {text}\n")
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
    
    def save_script(self, code, request):
        """スクリプトを保存"""
        # ハッシュを生成
        script_hash = hashlib.md5(request.encode()).hexdigest()[:8]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"script_{timestamp}_{script_hash}.py"
        script_path = os.path.join(self.script_cache_dir, filename)
        
        # スクリプトファイルを保存
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(f'#!/usr/bin/env python3\n')
            f.write(f'# -*- coding: utf-8 -*-\n')
            f.write(f'"""\n')
            f.write(f'Generated by Harry Command Assistant\n')
            f.write(f'Request: {request}\n')
            f.write(f'Date: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
            f.write(f'"""\n\n')
            f.write(code)
        
        # インデックスに追加
        self.cache_index[request] = {
            'path': script_path,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'filename': filename
        }
        self.save_cache_index()
        self.update_cache_list()
        
        self.add_result(f"[SAVE] スクリプトを保存しました: {filename}")
        return script_path
    
    def execute_script(self, code, script_path=None, is_cached=False):
        """スクリプトを実行（修正版）"""
        if not code:
            self.add_result("[ERROR] 実行するコードがありません")
            return False
        
        if not is_cached:
            self.add_result("[CODE] 実行コード:")
            self.add_result("-" * 50)
            self.add_result(code)
            self.add_result("-" * 50)
        
        try:
            # 実行ファイルのパス
            if script_path and os.path.exists(script_path):
                exec_file = script_path
                self.add_result(f"[EXECUTE] ファイルから実行: {os.path.basename(script_path)}")
            else:
                # 一時ファイルを作成
                with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                    f.write(code)
                    exec_file = f.name
                self.add_result("[EXECUTE] 一時ファイルから実行")
            
            # Pythonインタープリターを使って実行
            self.add_result(f"[PYTHON] 使用するPython: {self.python_executable}")
            self.status_var.set("実行中...")
            
            # 正しいPythonインタープリターで実行
            result = subprocess.run([self.python_executable, exec_file], 
                                  capture_output=True, text=True, encoding='utf-8')
            
            if result.stdout:
                self.add_result("[OUTPUT] 実行結果:")
                self.add_result(result.stdout)
            
            if result.stderr:
                self.add_result("[STDERR] エラー出力:")
                self.add_result(result.stderr)
            
            if result.returncode == 0:
                self.add_result("[SUCCESS] スクリプトが正常に実行されました")
                self.status_var.set("実行成功")
                return True
            else:
                self.add_result(f"[ERROR] 実行エラー (終了コード: {result.returncode})")
                self.status_var.set("実行失敗")
                
                # エラー時は自動修正を試みる
                if not is_cached and self.auto_exec_var.get():
                    self.auto_fix_and_retry(code, result.stderr)
                
                return False
                
        except Exception as e:
            self.add_result(f"[ERROR] スクリプト実行例外: {str(e)}")
            self.add_result(f"[DEBUG] Python実行パス: {self.python_executable}")
            self.add_result(f"[DEBUG] スクリプトパス: {exec_file if 'exec_file' in locals() else 'N/A'}")
            self.status_var.set("実行エラー")
            return False
        finally:
            # 一時ファイルを削除
            if not script_path and 'exec_file' in locals():
                try:
                    os.remove(exec_file)
                except:
                    pass
    
    def auto_fix_and_retry(self, code, error_message):
        """エラー自動修正と再試行"""
        self.add_result("[AUTO-FIX] エラー自動修正を試行中...")
        
        # 不足ライブラリのチェック
        missing_libs = self.detect_missing_libraries(error_message)
        if missing_libs:
            self.add_result(f"[DETECT] 不足ライブラリ検出: {missing_libs}")
            for lib in missing_libs:
                self.install_library(lib)
            
            # 再実行
            self.add_result("[RETRY] ライブラリインストール後に再実行...")
            self.execute_script(code)
            return
        
        # AIによる修正
        fix_prompt = f"""以下のPythonスクリプトでエラーが発生しました。修正してください：

**エラーが発生したコード:**
```python
{code}
```

**エラーメッセージ:** 
{error_message}

修正されたコードのみを```python```で囲んで回答してください。"""

        fixed_response = self.get_ai_response(fix_prompt)
        if fixed_response:
            fixed_code = self.extract_python_code(fixed_response)
            if fixed_code:
                self.add_result("[AI-FIX] 修正されたコードで再実行...")
                self.execute_script(fixed_code)
    
    def detect_missing_libraries(self, error_text):
        """エラーメッセージから不足ライブラリを検出"""
        missing_libs = []
        
        module_pattern = r"No module named '([^']+)'"
        matches = re.findall(module_pattern, error_text)
        missing_libs.extend(matches)
        
        lib_mapping = {
            'PIL': 'Pillow',
            'cv2': 'opencv-python',
            'bs4': 'beautifulsoup4'
        }
        
        mapped_libs = []
        for lib in missing_libs:
            mapped_libs.append(lib_mapping.get(lib, lib))
        
        return list(set(mapped_libs))
    
    def install_library(self, library_name):
        """ライブラリを自動インストール（修正版）"""
        try:
            self.add_result(f"[INSTALL] {library_name} をインストール中...")
            # 正しいPythonインタープリターを使用
            result = subprocess.run([self.python_executable, '-m', 'pip', 'install', library_name],
                                  capture_output=True, text=True, encoding='utf-8')
            
            if result.returncode == 0:
                self.add_result(f"[OK] {library_name} のインストール完了")
                return True
            else:
                self.add_result(f"[ERROR] {library_name} のインストール失敗")
                self.add_result(result.stderr)
                return False
        except Exception as e:
            self.add_result(f"[ERROR] インストール例外: {str(e)}")
            return False
    
    def generate_and_execute(self):
        """コード生成と実行（メイン処理）"""
        user_input = self.input_text.get("1.0", tk.END).strip()
        if not user_input:
            messagebox.showwarning("警告", "要求を入力してください")
            return
        
        self.result_text.delete(1.0, tk.END)
        self.add_result("=" * 60)
        self.add_result("Harry Command Assistant - 処理開始")
        self.add_result("=" * 60)
        
        # Pythonの存在確認
        if not self.python_executable or self.python_executable == "python":
            # Pythonの存在を再確認
            try:
                result = subprocess.run([self.python_executable, "--version"], 
                                      capture_output=True, text=True)
                if result.returncode != 0:
                    self.add_result("[WARNING] Pythonが見つかりません。Pythonのインストールが必要です。")
                    messagebox.showwarning("警告", 
                        "Pythonが見つかりません。\n"
                        "https://www.python.org/ からPythonをインストールしてください。")
                    return
            except:
                self.add_result("[WARNING] Pythonの実行に失敗しました")
        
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
            self.add_result(response)
            return
        
        # スクリプトを保存
        script_path = self.save_script(code, user_input)
        
        # 自動実行が有効な場合は実行
        if self.auto_exec_var.get():
            self.add_result("[AUTO-EXEC] 自動実行モードで実行します")
            success = self.execute_script(code, script_path)
            
            if success:
                self.add_result("\n[COMPLETE] 処理が正常に完了しました！")
            else:
                self.add_result("\n[FAILED] 処理が失敗しました")
        else:
            self.add_result("[INFO] 自動実行はオフです。手動で実行してください")
            self.add_result(f"[INFO] 保存先: {script_path}")
        
        self.add_result("=" * 60)

def main():
    """メイン実行関数"""
    root = tk.Tk()
    
    # スタイル設定
    style = ttk.Style()
    style.configure("Accent.TButton", foreground="white", background="#0078D4")
    
    app = HarryFixedExecute(root)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("\n[INFO] アプリケーションを終了します")
    except Exception as e:
        print(f"[ERROR] アプリケーションエラー: {str(e)}")
        messagebox.showerror("エラー", f"アプリケーションエラー: {str(e)}")

if __name__ == "__main__":
    main()