import webbrowser
import sys
import os

print(f"Python実行環境: {sys.executable}")
print(f"OS: {os.name}")
print(f"Platform: {sys.platform}")

search_query = "平井和正全集"
url = f"https://www.google.com/search?q={search_query}"
print(f"\nGoogleで「{search_query}」を検索します...")
webbrowser.open(url)
print("ブラウザで検索結果が開きました。")