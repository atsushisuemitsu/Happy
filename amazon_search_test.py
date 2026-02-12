import webbrowser
import urllib.parse

# Amazon検索のテスト
search_query = "Python プログラミング 本"

# URLエンコードして特殊文字を適切に処理
encoded_query = urllib.parse.quote(search_query)

# Amazon検索URL
amazon_url = f"https://www.amazon.co.jp/s?k={encoded_query}"

print(f"Amazonで「{search_query}」を検索します...")
print(f"URL: {amazon_url}")

# ブラウザで開く
webbrowser.open(amazon_url)
print("ブラウザでAmazon検索結果が開きました。")