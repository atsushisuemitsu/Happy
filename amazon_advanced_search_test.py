import webbrowser
import urllib.parse

def amazon_search(query, options=None):
    """
    Amazon検索を実行
    
    Args:
        query (str): 検索キーワード
        options (dict): 検索オプション
            - amazon_only: Amazon直販のみ (True/False)
            - in_stock: 在庫ありのみ (True/False)
            - discount_min: 最小割引率 (20, 30, etc.)
            - discount_range: 割引率範囲 (例: "20-50")
            - price_min: 最低価格
            - price_max: 最高価格
            - sort: 並び順 ("popularity", "price-asc", "price-desc", "review", "release-new")
    """
    
    # 基本URL
    base_url = "https://www.amazon.co.jp/s"
    params = {"k": query}
    
    if options:
        # Amazon直販のみ
        if options.get("amazon_only"):
            params["emi"] = "AN1VRQENFRJNS"
        
        # 在庫ありのみ
        if options.get("in_stock"):
            params["sort"] = "-salesrank"
        
        # 割引率
        if "discount_min" in options:
            params["pct-off"] = f"{options['discount_min']}-"
        elif "discount_range" in options:
            params["pct-off"] = options["discount_range"]
        
        # 価格範囲
        if "price_min" in options:
            params["low-price"] = options["price_min"]
        if "price_max" in options:
            params["high-price"] = options["price_max"]
        
        # 並び順
        sort_mapping = {
            "popularity": "popularity-rank",
            "price-asc": "price-asc-rank", 
            "price-desc": "price-desc-rank",
            "review": "review-rank",
            "release-new": "-releasedate"
        }
        if "sort" in options and options["sort"] in sort_mapping:
            params["s"] = sort_mapping[options["sort"]]
    
    # URLを構築
    url_params = urllib.parse.urlencode(params)
    full_url = f"{base_url}?{url_params}"
    
    print(f"Amazon検索: {query}")
    if options:
        print(f"オプション: {options}")
    print(f"URL: {full_url}")
    
    # ブラウザで開く
    webbrowser.open(full_url)
    return full_url

# テストケース
print("=== Amazon検索テスト ===\n")

# 1. 基本検索
print("1. 基本検索:")
amazon_search("Python プログラミング")
print()

# 2. Amazon直販のみ、在庫あり
print("2. Amazon直販 + 在庫あり:")
amazon_search("ワイヤレスイヤホン", {
    "amazon_only": True,
    "in_stock": True
})
print()

# 3. 20%以上割引、3000-10000円、人気順
print("3. 20%以上割引 + 価格帯 + 人気順:")
amazon_search("本", {
    "discount_min": 20,
    "price_min": 1000,
    "price_max": 5000,
    "sort": "popularity"
})
print()

# 4. レビュー高評価順
print("4. レビュー高評価順:")
amazon_search("スマートウォッチ", {
    "sort": "review"
})
print()

print("すべてのテストが完了しました。")