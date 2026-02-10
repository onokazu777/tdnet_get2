"""
TDnet 適時開示ブラウザ
Streamlit アプリケーション
"""

import streamlit as st
import pandas as pd
from datetime import date, timedelta

import api_client
from document_classifier import classify_items, ALL_CATEGORIES


# ── ページ設定 ────────────────────────────────────────

st.set_page_config(
    page_title="TDnet 適時開示ブラウザ",
    page_icon="📄",
    layout="wide",
)

# ── カスタムCSS ───────────────────────────────────────

st.markdown(
    """
    <style>
    /* テーブルリンクの装飾 */
    a.doc-link {
        text-decoration: none;
        color: #1a73e8;
        font-weight: 500;
    }
    a.doc-link:hover {
        text-decoration: underline;
    }
    /* カテゴリバッジ */
    .badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 10px;
        font-size: 0.8em;
        font-weight: 600;
        color: #fff;
    }
    .badge-決算短信     { background: #1976d2; }
    .badge-業績予想・修正 { background: #7b1fa2; }
    .badge-配当         { background: #2e7d32; }
    .badge-自己株式     { background: #00838f; }
    .badge-人事         { background: #ef6c00; }
    .badge-M\\&A・組織再編 { background: #c62828; }
    .badge-新株・資金調達  { background: #6a1b9a; }
    .badge-訂正         { background: #f9a825; color: #333; }
    .badge-その他       { background: #757575; }
    /* XBRL バッジ */
    .xbrl-badge {
        display: inline-block;
        padding: 2px 6px;
        border-radius: 6px;
        font-size: 0.75em;
        font-weight: 700;
        background: #00897b;
        color: #fff;
    }
    /* メトリクス */
    .metric-row {
        display: flex;
        gap: 16px;
        margin-bottom: 12px;
    }
    .metric-box {
        background: #f8f9fa;
        border-radius: 8px;
        padding: 12px 20px;
        text-align: center;
        min-width: 120px;
    }
    .metric-box .num {
        font-size: 1.6em;
        font-weight: 700;
        color: #1a73e8;
    }
    .metric-box .label {
        font-size: 0.85em;
        color: #666;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── タイトル ──────────────────────────────────────────

st.title("📄 TDnet 適時開示ブラウザ")
st.caption("東証 TDnet の適時開示情報を検索・閲覧できます（やのしん WEB-API 使用）")

# ── サイドバー：検索条件 ──────────────────────────────

with st.sidebar:
    st.header("🔍 検索条件")

    # --- 検索モード ---
    search_mode = st.radio(
        "検索方法",
        ["最新一覧", "証券コード", "日付指定", "証券コード＋日付"],
        horizontal=True,
    )

    # --- 証券コード ---
    company_code = ""
    if search_mode in ("証券コード", "証券コード＋日付"):
        company_code = st.text_input(
            "証券コード",
            placeholder="例: 7203（複数はハイフン区切り: 7203-9984）",
        )

    # --- 日付 ---
    start_date = None
    end_date = None
    if search_mode in ("日付指定", "証券コード＋日付"):
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input(
                "開始日",
                value=date.today() - timedelta(days=7),
            )
        with col2:
            end_date = st.date_input("終了日", value=date.today())

    st.divider()

    # --- フィルタ ---
    st.subheader("📋 書類種別フィルタ")
    selected_categories = st.multiselect(
        "表示する書類種別",
        options=ALL_CATEGORIES,
        default=ALL_CATEGORIES,
        help="絞り込みたい種別を選択してください",
    )

    st.divider()

    # --- 取得件数 ---
    limit = st.slider("取得件数", min_value=10, max_value=300, value=100, step=10)

    # --- 検索ボタン ---
    search_clicked = st.button("🔎 検索", use_container_width=True, type="primary")


# ── データ取得 ────────────────────────────────────────


@st.cache_data(ttl=120, show_spinner=False)
def _load_data(
    mode: str,
    code: str,
    s_date: date | None,
    e_date: date | None,
    lim: int,
) -> list[dict]:
    """キャッシュ付きデータ取得。"""
    if mode == "最新一覧":
        return api_client.fetch_recent(limit=lim)
    elif mode == "証券コード":
        return api_client.fetch_by_code(code, limit=lim)
    elif mode == "日付指定":
        if s_date and e_date and s_date != e_date:
            return api_client.fetch_by_date_range(s_date, e_date, limit=lim)
        elif s_date:
            return api_client.fetch_by_date(s_date, limit=lim)
        return []
    elif mode == "証券コード＋日付":
        return api_client.fetch_by_code_and_date_range(
            code, s_date, e_date, limit=lim
        )
    return []


# ── メイン処理 ────────────────────────────────────────

# 初回表示 or 検索ボタン押下
if search_clicked or "loaded" not in st.session_state:
    st.session_state["loaded"] = True

    # 証券コードが必要なモードでコードが空なら警告
    if search_mode in ("証券コード", "証券コード＋日付") and not company_code.strip():
        st.warning("証券コードを入力してください。")
        st.stop()

    with st.spinner("データを取得中..."):
        try:
            raw_items = _load_data(
                search_mode, company_code, start_date, end_date, limit
            )
        except Exception as e:
            st.error(f"API通信エラー: {e}")
            st.stop()

    # 分類
    items = classify_items(raw_items)

    # 種別フィルタ
    if selected_categories:
        items = [it for it in items if it["category"] in selected_categories]

    st.session_state["items"] = items

items = st.session_state.get("items", [])

if not items:
    st.info("該当する開示情報はありません。検索条件を変更してください。")
    st.stop()

# ── メトリクス表示 ────────────────────────────────────

total = len(items)
xbrl_count = sum(1 for it in items if it.get("url_xbrl"))
categories_found = len({it["category"] for it in items})

cols = st.columns(3)
with cols[0]:
    st.metric("検索結果", f"{total} 件")
with cols[1]:
    st.metric("XBRL付き", f"{xbrl_count} 件")
with cols[2]:
    st.metric("書類種別数", f"{categories_found} 種")

st.divider()

# ── 結果テーブル ──────────────────────────────────────


def _make_badge(category: str) -> str:
    safe_class = category.replace("&", "\\&")
    return f'<span class="badge badge-{safe_class}">{category}</span>'


def _make_xbrl_badge(url_xbrl) -> str:
    if url_xbrl:
        return f'<a href="{url_xbrl}" target="_blank"><span class="xbrl-badge">XBRL</span></a>'
    return ""


def _make_doc_link(url: str, title: str) -> str:
    return f'<a class="doc-link" href="{url}" target="_blank">{title}</a>'


# DataFrame 構築
rows = []
for it in items:
    rows.append(
        {
            "公開日時": it.get("pubdate", ""),
            "コード": it.get("company_code", "")[:4],
            "企業名": it.get("company_name", ""),
            "タイトル": _make_doc_link(
                it.get("document_url", "#"), it.get("title", "")
            ),
            "種別": _make_badge(it.get("category", "その他")),
            "XBRL": _make_xbrl_badge(it.get("url_xbrl")),
            "市場": it.get("markets_string", ""),
        }
    )

df = pd.DataFrame(rows)

st.markdown(
    df.to_html(escape=False, index=False),
    unsafe_allow_html=True,
)
