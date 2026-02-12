#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
アプリケーションの基本機能をテストするスクリプト
"""

import json
import sys
import os

def test_config():
    """設定ファイルのテスト"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 必要なキーの確認
        required_keys = ['OPENROUTER_API_KEY', 'OPENROUTER_API_ENDPOINT', 'model']
        for key in required_keys:
            if key not in config:
                print(f"❌ 設定エラー: {key} が見つかりません")
                return False
        
        print("✅ 設定ファイルが正常です")
        return True
    except Exception as e:
        print(f"❌ 設定ファイルエラー: {e}")
        return False

def test_imports():
    """インポートのテスト"""
    try:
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
        from datetime import datetime
        from collections import defaultdict
        from openai import OpenAI
        
        print("✅ すべてのライブラリのインポートが成功しました")
        return True
    except ImportError as e:
        print(f"❌ インポートエラー: {e}")
        return False

def test_api_basic():
    """基本的なAPI機能のテスト"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        import requests
        
        endpoint = config.get("OPENROUTER_API_ENDPOINT")
        api_key = config.get("OPENROUTER_API_KEY")
        model = config.get("model", "openai/gpt-4o-mini")
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/anthropics/claude-code",
            "X-Title": "Command Assistant Test"
        }
        
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "Hello"}],
            "temperature": 0.1,
            "max_tokens": 10
        }
        
        response = requests.post(endpoint, json=payload, headers=headers, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
            print(f"✅ API接続テスト成功: レスポンス長 {len(content)} 文字")
            return True
        else:
            print(f"❌ API接続テスト失敗: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ API接続テストエラー: {e}")
        return False

def main():
    """メインテスト関数"""
    print("🔧 Command Assistant アプリケーションテスト開始")
    print("=" * 50)
    
    tests = [
        ("設定ファイル", test_config),
        ("ライブラリインポート", test_imports),
        ("API基本機能", test_api_basic),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 {test_name}をテスト中...")
        if test_func():
            passed += 1
        else:
            print(f"⚠️  {test_name}でエラーが発生しました")
    
    print(f"\n" + "=" * 50)
    print(f"📊 テスト結果: {passed}/{total} 通過")
    
    if passed == total:
        print("🎉 すべてのテストが成功しました！アプリケーションは正常に動作する準備ができています。")
        return True
    else:
        print("⚠️  一部のテストが失敗しました。上記のエラーを確認してください。")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)