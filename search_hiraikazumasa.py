import webbrowser

# 検索クエリ
search_query = "平井和正全集"

# Googleで検索
google_url = f"https://www.google.com/search?q={search_query}"
print(f"Googleで「{search_query}」を検索します...")
webbrowser.open(google_url)
print("ブラウザで検索結果が開きました。")