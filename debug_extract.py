#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re

def extract_command_debug(response):
    """レスポンスからコマンド部分を抽出（デバッグ版）"""
    print("=== デバッグ: コード抽出プロセス ===")
    lines = response.split('\n')
    command_lines = []
    in_code_block = False
    code_type = None
    
    for i, line in enumerate(lines):
        stripped_line = line.strip()
        print(f"行 {i+1}: '{line}' (stripped: '{stripped_line}')")
        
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
                print(f"  → コードブロック開始, タイプ: {code_type}")
            else:
                # コードブロック終了
                in_code_block = False
                code_type = None
                print(f"  → コードブロック終了")
            continue
        
        if in_code_block:
            print(f"  → コードブロック内: {code_type}")
            # Bashコマンドの除外
            if code_type == 'bash':
                print(f"  → SKIP: bashコードブロック")
                continue
            elif stripped_line.startswith(('pip install', 'apt-get', 'sudo', '$')):
                print(f"  → SKIP: bashコマンド検出 (prefix)")
                continue
            # 明らかにBashコマンドの行をスキップ
            elif is_bash_command(stripped_line):
                print(f"  → SKIP: bashコマンド検出 (pattern)")
                continue
            else:
                print(f"  → ADD: 追加")
                command_lines.append(line)
        else:
            print(f"  → コードブロック外: スキップ")
    
    result = '\n'.join(command_lines)
    print(f"\n=== 抽出結果 ===")
    print(f"抽出行数: {len(command_lines)}")
    print(f"結果:\n{result}")
    return result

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

# 問題のあるレスポンスを再現
problem_response = """Googleの検索結果をスクレイピングする場合、Googleの利用規約に従う必要があります。大量のリクエストを送信しないように注意してください。  
- このスクリプトを実行するには、`requests`と`beautifulsoup4`ライブラリが必要です。これらは次のコマンドでインストールできます:  
```bash
pip install requests beautifulsoup4
```  
- Googleの検索結果の構造が変更されると、スクリプトが機能しない場合があります。"""

print("問題のレスポンス:")
print(problem_response)
print("\n" + "="*60 + "\n")

extracted = extract_command_debug(problem_response)