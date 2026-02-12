#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import requests
import subprocess
import tempfile
import os
import sys
import platform
import re
import time

class AutoFixHarryDemo:
    def __init__(self):
        self.load_config()
        self.max_fix_attempts = 3
        
    def load_config(self):
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print("[OK] 設定ファイルを読み込みました")
        except FileNotFoundError:
            print("[ERROR] config.jsonファイルが見つかりません")
            sys.exit(1)
    
    def get_ai_response(self, user_input, system_prompt=None):
        if 'OPENROUTER_API_KEY' not in self.config:
            print("[ERROR] OpenRouter APIキーが設定されていません")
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
            "temperature": 0.7,
            "max_tokens": 1000
        }
        
        try:
            print(f"[AI] リクエスト中...")
            response = requests.post(endpoint, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            if 'choices' in result and len(result['choices']) > 0:
                content = result['choices'][0]['message']['content']
                print("[OK] AIレスポンスを受信しました")
                return content
            else:
                print("[ERROR] AIレスポンスが無効です")
                return None
                
        except Exception as e:
            print(f"[ERROR] API呼び出しエラー: {str(e)}")
            return None
    
    def extract_python_code(self, response):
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
                # pipコマンドは除外
                if not stripped_line.startswith(('pip install', 'pip3 install')):
                    command_lines.append(line)
        
        return '\n'.join(command_lines) if command_lines else None
    
    def detect_missing_libraries(self, error_text):
        """エラーメッセージから不足ライブラリを検出"""
        missing_libs = []
        
        # ModuleNotFoundError パターン
        module_pattern = r"No module named '([^']+)'"
        matches = re.findall(module_pattern, error_text)
        missing_libs.extend(matches)
        
        # ImportError パターン  
        import_pattern = r"cannot import name '([^']+)' from '([^']+)'"
        matches = re.findall(import_pattern, error_text)
        for match in matches:
            missing_libs.append(match[1])  # モジュール名
        
        # 一般的なライブラリ名のマッピング
        lib_mapping = {
            'PIL': 'Pillow',
            'cv2': 'opencv-python',
            'bs4': 'beautifulsoup4',
            'sklearn': 'scikit-learn',
            'yaml': 'PyYAML'
        }
        
        # マッピングを適用
        mapped_libs = []
        for lib in missing_libs:
            mapped_libs.append(lib_mapping.get(lib, lib))
        
        return list(set(mapped_libs))  # 重複を除去
    
    def install_library(self, library_name):
        """ライブラリを自動インストール"""
        try:
            print(f"[INSTALL] {library_name} をインストール中...")
            result = subprocess.run([sys.executable, '-m', 'pip', 'install', library_name],
                                  capture_output=True, text=True, encoding='utf-8')
            
            if result.returncode == 0:
                print(f"[OK] {library_name} のインストールが完了しました")
                return True
            else:
                print(f"[ERROR] {library_name} のインストールに失敗: {result.stderr}")
                return False
        except Exception as e:
            print(f"[ERROR] インストール例外: {str(e)}")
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
- 修正されたコードのみを```python```で囲んで回答してください

**修正例:**
```python
# 修正されたコード
import datetime
print(datetime.datetime.now())
```"""

        system_prompt = """あなたはPythonコードエラー修正の専門家です。
エラーメッセージを分析し、動作する修正されたコードを提供してください。
標準ライブラリを最優先で使用し、シンプルで確実に動作するコードを生成してください。"""

        return self.get_ai_response(fix_prompt, system_prompt)
    
    def execute_script_with_auto_fix(self, code, original_request):
        """自動修正機能付きスクリプト実行"""
        attempt = 0
        current_code = code
        
        while attempt < self.max_fix_attempts:
            attempt += 1
            print(f"\n[ATTEMPT {attempt}] スクリプト実行試行")
            
            if not current_code:
                print("[ERROR] 実行するコードがありません")
                return False
            
            print("[CODE] 実行コード:")
            print("-" * 30)
            print(current_code)
            print("-" * 30)
            
            try:
                with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                    f.write(current_code)
                    temp_file = f.name
                
                print(f"[RUN] スクリプト実行中...")
                
                result = subprocess.run([sys.executable, temp_file], 
                                      capture_output=True, text=True, encoding='utf-8')
                
                if result.stdout:
                    print("[RESULT] 実行結果:")
                    print(result.stdout)
                
                if result.returncode == 0:
                    print("[SUCCESS] スクリプトが正常に実行されました")
                    return True
                else:
                    error_message = result.stderr
                    print(f"[ERROR] 実行エラー:")
                    print(error_message)
                    
                    # ライブラリ不足エラーの場合、自動インストール
                    missing_libs = self.detect_missing_libraries(error_message)
                    if missing_libs:
                        print(f"[DETECT] 不足ライブラリ: {missing_libs}")
                        
                        all_installed = True
                        for lib in missing_libs:
                            if not self.install_library(lib):
                                all_installed = False
                        
                        if all_installed:
                            print("[RETRY] ライブラリインストール後に再試行...")
                            continue
                    
                    # AIでエラー修正
                    if attempt < self.max_fix_attempts:
                        print("[FIX] AIによるエラー修正を試行...")
                        fixed_response = self.fix_script_with_ai(current_code, error_message)
                        
                        if fixed_response:
                            fixed_code = self.extract_python_code(fixed_response)
                            if fixed_code and fixed_code != current_code:
                                print("[AI] 修正されたコードを受信しました")
                                current_code = fixed_code
                                continue
                            else:
                                print("[WARNING] 有効な修正コードが生成されませんでした")
                        else:
                            print("[ERROR] AI修正に失敗しました")
                    
                    return False
                    
            except Exception as e:
                print(f"[ERROR] スクリプト実行例外: {str(e)}")
                return False
            finally:
                try:
                    os.remove(temp_file)
                except:
                    pass
        
        print(f"[FAILED] {self.max_fix_attempts}回の試行後も修正できませんでした")
        return False
    
    def run_demo(self):
        print("=" * 60)
        print("Harry Command Assistant - 自動修正デモ")
        print("=" * 60)
        
        demo_requests = [
            "現在の日時を表示してください",
            "1から10までの数字の合計を計算してください", 
            "Googleでプログラミング学習を検索してください",
            "ランダムな数字を5個生成して表示してください"
        ]
        
        for i, request in enumerate(demo_requests, 1):
            print(f"\n[DEMO {i}] {request}")
            print("=" * 40)
            
            # AIでコマンド生成
            response = self.get_ai_response(request)
            if not response:
                print("[ERROR] コマンド生成に失敗しました")
                continue
            
            # Pythonコードを抽出
            code = self.extract_python_code(response)
            if not code:
                print("[ERROR] Pythonコードの抽出に失敗しました")
                continue
            
            # 自動修正機能付きでスクリプトを実行
            success = self.execute_script_with_auto_fix(code, request)
            
            if success:
                print("[SUCCESS] デモ完了!")
            else:
                print("[FAILED] デモ失敗")
            
            print("\n" + "=" * 60)
            time.sleep(1)  # 少し待機

def main():
    demo = AutoFixHarryDemo()
    demo.run_demo()

if __name__ == "__main__":
    main()