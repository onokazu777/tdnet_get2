"""
書類種別分類モジュール
TDnet の適時開示タイトルをキーワードマッチングで種別に分類する。
"""

# ── 種別定義 ─────────────────────────────────────────
# (表示名, マッチキーワードリスト) の順序付きリスト。
# 先にマッチした種別が採用される（「訂正」+「決算短信」→「訂正」優先など）。

CATEGORY_RULES: list[tuple[str, list[str]]] = [
    ("訂正", ["訂正"]),
    ("決算短信", ["決算短信", "四半期決算", "決算報告"]),
    ("業績予想・修正", ["業績予想", "上方修正", "下方修正", "通期予想", "業績の修正"]),
    ("配当", ["配当", "収益分配"]),
    ("自己株式", ["自己株式", "ToSTNeT", "N-NET"]),
    ("人事", ["人事", "取締役", "代表", "役員"]),
    ("M&A・組織再編", ["合併", "子会社", "株式交換", "分割", "買収", "提携"]),
    ("新株・資金調達", ["新株", "増資", "第三者割当"]),
]

# すべての種別名（フィルタUI用）
ALL_CATEGORIES: list[str] = [name for name, _ in CATEGORY_RULES] + ["その他"]


def classify(title: str) -> str:
    """
    タイトル文字列から書類種別を判定して返す。
    どのルールにもマッチしない場合は「その他」を返す。
    """
    for category_name, keywords in CATEGORY_RULES:
        for kw in keywords:
            if kw in title:
                return category_name
    return "その他"


def classify_items(items: list[dict]) -> list[dict]:
    """
    アイテムリストの各要素に 'category' キーを追加して返す。
    元のリストは変更せず、新しいリストを返す。
    """
    result = []
    for item in items:
        enriched = dict(item)
        enriched["category"] = classify(item.get("title", ""))
        result.append(enriched)
    return result
