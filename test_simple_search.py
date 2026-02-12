#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
from bs4 import BeautifulSoup

try:
    search_query = "平井和正全集 値段"
    url = f"https://www.google.com/search?q={search_query}"
    
    print(f"検索URL: {url}")
    
    # Googleの検索結果を取得
    response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
    print(f"HTTPステータス: {response.status_code}")
    
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # より一般的な検索結果要素を探す
        search_results = soup.find_all(['h3', 'h2'], limit=5)
        print(f"見つかった見出し数: {len(search_results)}")
        
        for i, result in enumerate(search_results, 1):
            print(f"{i}. {result.get_text()}")
            
        if not search_results:
            print("検索結果が見つかりませんでした")
            print("HTML の最初の200文字:")
            print(response.text[:200])
    else:
        print(f"リクエスト失敗: {response.status_code}")

except Exception as e:
    print(f"エラーが発生しました: {e}")