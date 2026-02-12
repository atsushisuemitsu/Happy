#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import requests
import subprocess
import tempfile
import os
import sys
import platform

class SimpleHarryDemo:
    def __init__(self):
        self.load_config()
        
    def load_config(self):
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print("[OK] 設定ファイルを読み込みました")
        except FileNotFoundError:
            print("[ERROR] config.jsonファイルが見つかりません")
            sys.exit(1)
    
    def get_ai_response(self, user_input):
        if 'OPENROUTER_API_KEY' not in self.config:
            print("[ERROR] OpenRouter APIキーが設定されていません")
            return None
            
        endpoint = self.config.get("OPENROUTER_API_ENDPOINT")
        api_key = self.config.get("OPENROUTER_API_KEY")
        model = self.config.get("model", "openai/gpt-4o-mini")
        
        system_prompt = """あなたは実行環境向けのコマンド生成アシスタントです。

**実行環境情報:**
OS: Windows 11 | Python: 3.13.5

ユーザーの要求に対して、実行できるPythonスクリプトを生成してください。

**重要な指示:**
- webbrowserモジュールを使用してウェブ検索を行ってください
- 必ずPythonコードのみを生成してください
- pipコマンドやBashコマンドを含めないでください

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
            print(f"[AI] リクエスト中: {user_input}")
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
                command_lines.append(line)
        
        return '\n'.join(command_lines) if command_lines else None
    
    def execute_script(self, code):
        if not code:
            print("[ERROR] 実行するコードがありません")
            return False
            
        print("[CODE] 生成されたPythonコード:")
        print("-" * 50)
        print(code)
        print("-" * 50)
        
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                f.write(code)
                temp_file = f.name
            
            print(f"[RUN] スクリプトを実行中: {os.path.basename(temp_file)}")
            
            result = subprocess.run([sys.executable, temp_file], 
                                  capture_output=True, text=True, encoding='utf-8')
            
            if result.stdout:
                print("[RESULT] 実行結果:")
                print(result.stdout)
            
            if result.stderr:
                print("[WARNING] エラー/警告:")
                print(result.stderr)
            
            if result.returncode == 0:
                print("[SUCCESS] スクリプトが正常に実行されました")
                return True
            else:
                print(f"[ERROR] スクリプト実行エラー (終了コード: {result.returncode})")
                return False
                
        except Exception as e:
            print(f"[ERROR] スクリプト実行例外: {str(e)}")
            return False
        finally:
            try:
                os.remove(temp_file)
            except:
                pass
    
    def run_demo(self):
        print("=" * 60)
        print("Harry Command Assistant - スクリプト実行デモ")
        print("=" * 60)
        
        demo_requests = [
            "現在の日時を表示してください",
            "1から10までの数字の合計を計算してください",
            "Googleでプログラミング入門を検索してください"
        ]
        
        for i, request in enumerate(demo_requests, 1):
            print(f"\n[DEMO {i}] {request}")
            print("-" * 40)
            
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
            
            # スクリプトを実行
            success = self.execute_script(code)
            
            if success:
                print("[SUCCESS] デモ完了!")
            else:
                print("[FAILED] デモ失敗")
            
            print("\n" + "=" * 40)

def main():
    demo = SimpleHarryDemo()
    demo.run_demo()

if __name__ == "__main__":
    main()