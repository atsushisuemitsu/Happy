#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
from bs4 import BeautifulSoup

# 簡単なHTMLパースのテスト
html = """
<html>
<head><title>Test Page</title></head>
<body>
    <h1>Hello World</h1>
    <p>This is a test paragraph.</p>
    <div class="content">Test content</div>
</body>
</html>
"""

# BeautifulSoupでパース
soup = BeautifulSoup(html, 'html.parser')

# タイトルを取得
title = soup.find('title').text
print(f"Title: {title}")

# h1タグを取得
h1 = soup.find('h1').text
print(f"H1: {h1}")

# pタグを取得
p = soup.find('p').text
print(f"Paragraph: {p}")

# クラス指定で要素を取得
content = soup.find('div', class_='content').text
print(f"Content: {content}")

print("BeautifulSoup test completed successfully!")