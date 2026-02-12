#!/usr/bin/env python3
# -*- coding: utf-8 -*-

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
    print(f'Title: {title}\nLink: {link}\n')