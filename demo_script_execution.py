#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Harry Command Assistant のスクリプト生成・実行デモ
"""

import json
import requests
import subprocess
import tempfile
import os
import sys
import platform
import webbrowser
import urllib.parse

class HarryDemo:
    def __init__(self):
        self.load_config()
        
    def load_config(self):
        """設定ファイルを読み込み"""
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print("✓ 設定ファイルを読み込みました")
        except FileNotFoundError:
            print("❌ config.jsonファイルが見つかりません")
            sys.exit(1)
    
    def get_openrouter_response(self, user_input):
        """OpenRouter APIを使ってコマンドを生成"""
        if 'OPENROUTER_API_KEY' not in self.config:
            print("❌ OpenRouter APIキーが設定されていません")
            return None
            
        endpoint = self.config.get("OPENROUTER_API_ENDPOINT")
        api_key = self.config.get("OPENROUTER_API_KEY")
        model = self.config.get("model", "openai/gpt-4o-mini")
        
        system_prompt = """あなたは実行環境向けのコマンド生成アシスタントです。

**実行環境情報:**
OS: Windows 11 Core (Build 26100) | Architecture: 64bit | Python: CPython 3.13.5 | Package Managers: winget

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
            print(f"🤖 AIにリクエスト中: {user_input}")
            response = requests.post(endpoint, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            if 'choices' in result and len(result['choices']) > 0:
                content = result['choices'][0]['message']['content']
                print("✓ AIレスポンスを受信しました")
                return content
            else:
                print("❌ AIレスポンスが無効です")
                return None
                
        except Exception as e:
            print(f"❌ API呼び出しエラー: {str(e)}")
            return None
    
    def extract_python_code(self, response):
        """レスポンスからPythonコードを抽出"""
        if not response:
            return None
            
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
                    code_type_match = stripped_line[3:].strip().lower()
                    if code_type_match in ['python', 'py']:
                        code_type = 'python'
                    else:
                        code_type = 'unknown'
                else:
                    # コードブロック終了
                    in_code_block = False
                    code_type = None
                continue
            
            if in_code_block and code_type == 'python':
                # Bashコマンドの行をスキップ
                if stripped_line.startswith(('pip install', 'apt-get', 'sudo', '$')):
                    continue
                    
                # コメント内のBashコマンドもスキップ
                if stripped_line.startswith('#') and any(cmd in stripped_line.lower() for cmd in ['pip install', 'apt-get', 'sudo']):
                    continue
                
                command_lines.append(line)
        
        return '\n'.join(command_lines) if command_lines else None
    
    def execute_python_script(self, code):
        """Pythonスクリプトを実行"""
        if not code:
            print("❌ 実行するコードがありません")
            return False
            
        print("📝 生成されたPythonコード:")
        print("-" * 50)
        print(code)
        print("-" * 50)
        
        try:
            # 一時ファイルを作成してスクリプトを実行
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                f.write(code)
                temp_file = f.name
            
            print(f"🚀 スクリプトを実行中: {os.path.basename(temp_file)}")
            
            # Windowsの場合
            if platform.system() == "Windows":
                result = subprocess.run([sys.executable, temp_file], 
                                      capture_output=True, text=True, encoding='utf-8')
            else:
                result = subprocess.run([sys.executable, temp_file], 
                                      capture_output=True, text=True)
            
            # 実行結果を表示
            if result.stdout:
                print("✓ 実行結果:")
                print(result.stdout)
            
            if result.stderr:
                print("⚠️ エラー/警告:")
                print(result.stderr)
            
            if result.returncode == 0:
                print("✅ スクリプトが正常に実行されました")
                return True
            else:
                print(f"❌ スクリプト実行エラー (終了コード: {result.returncode})")
                return False
                
        except Exception as e:
            print(f"❌ スクリプト実行例外: {str(e)}")
            return False
        finally:
            # 一時ファイルを削除
            try:
                os.remove(temp_file)
            except:
                pass
    
    def demo_workflow(self, user_requests):
        """デモワークフローを実行"""
        print("=" * 60)
        print("🐕 Harry Command Assistant - スクリプト実行デモ")
        print("=" * 60)
        
        for i, request in enumerate(user_requests, 1):
            print(f"\n📋 デモ {i}: {request}")
            print("─" * 40)
            
            # AIでコマンド生成
            response = self.get_openrouter_response(request)
            if not response:
                print("❌ コマンド生成に失敗しました")
                continue
            
            # Pythonコードを抽出
            code = self.extract_python_code(response)
            if not code:
                print("❌ Pythonコードの抽出に失敗しました")
                print("AIレスポンス:")
                print(response[:500] + "..." if len(response) > 500 else response)
                continue
            
            # スクリプトを実行
            success = self.execute_python_script(code)
            
            if success:
                print("🎉 デモ完了!")
            else:
                print("💔 デモ失敗")
            
            print("\n" + "=" * 40)

def main():
    """メイン実行関数"""
    demo = HarryDemo()
    
    # デモ用のリクエスト
    demo_requests = [
        "現在の日時を表示してください",
        "1から10までの数字の合計を計算してください", 
        "Googleでプログラミング入門を検索してください",
        "Amazonで本を人気順で検索してください"
    ]
    
    demo.demo_workflow(demo_requests)

if __name__ == "__main__":
    main()