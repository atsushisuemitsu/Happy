#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re

def extract_command_final(response):
    """レスポンスからコマンド部分を抽出（最終版）"""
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
            if stripped_line.startswith('#') and is_bash_command(stripped_line[1:].strip()):
                continue
            
            # 明らかにBashコマンドの行をスキップ
            if is_bash_command(stripped_line):
                continue
            
            # 行がBashコマンドで終わる場合はその部分を除去
            clean_line = clean_bash_from_line(line)
            if clean_line.strip():  # 空行でない場合のみ追加
                command_lines.append(clean_line)
    
    return '\n'.join(command_lines) if command_lines else ""

def is_bash_command(line):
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

def clean_bash_from_line(line):
    """行からBashコマンド部分を除去"""
    # コメント行の場合、コメント後のBashコマンドまたはBashコマンドを暗示する文言を除去
    if '#' in line:
        parts = line.split('#', 1)
        if len(parts) == 2:
            comment_part = parts[1].strip()
            # Bashコマンドまたはインストール指示を含むコメントを除去
            if (is_bash_command(comment_part) or 
                'pip install' in comment_part.lower() or
                'コマンドでインストール' in comment_part or
                'インストールできます' in comment_part):
                # コメント部分がBashコマンド関連の場合、コメント行全体を除去
                result = parts[0].rstrip()
                return result if result.strip() else ""
    
    # 直接的なBashコマンドをチェック
    stripped = line.strip()
    if is_bash_command(stripped):
        return ""
    
    return line

# 問題のあるレスポンスをテスト
problem_response = """以下が平井和正全集の価格を検索するPythonスクリプトです。

```python
import requests
from bs4 import BeautifulSoup

search_query = "平井和正全集 値段"
url = f"https://www.google.com/search?q={search_query}"

# Googleの検索結果を取得
response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
soup = BeautifulSoup(response.text, 'html.parser')

# 検索結果からタイトルとリンクを取得
for g in soup.find_all('div', class_='BVG0Nb'):
    title = g.find('h3').text if g.find('h3') else ''
    link = g.find('a')['href'] if g.find('a') else ''
    print(f'Title: {title}\\nLink: {link}\\n')

# このスクリプトを実行するには、`requests`と`beautifulsoup4`ライブラリが必要です。これらは次のコマンドでインストールできます:
pip install requests beautifulsoup4
```

注意事項:
- Googleの検索結果をスクレイピングする場合、Googleの利用規約に従う必要があります。
- Googleの検索結果の構造が変更されると、スクリプトが機能しない場合があります。"""

print("問題のレスポンス:")
print(problem_response)
print("\n" + "="*60 + "\n")

extracted = extract_command_final(problem_response)
print("最終修正版の抽出結果:")
print(repr(extracted))
print("\n抽出されたコード:")
print(extracted)

# 実行テスト
print("\n" + "="*60 + "\n")
print("実行テスト:")
try:
    exec(extracted)
    print("実行成功!")
except Exception as e:
    print(f"実行エラー: {e}")
    import traceback
    traceback.print_exc()