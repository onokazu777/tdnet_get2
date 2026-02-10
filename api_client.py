"""
TDnet WEB-API 通信クライアント
やのしん提供の非公式APIを利用して適時開示情報を取得する。
https://webapi.yanoshin.jp/edinet/

※ APIは1リクエストあたり最大300件の制限あり。
   日付範囲指定時は1日ずつ取得して結合することで全件取得する。
"""

import requests
import time
from typing import Optional
from datetime import date, timedelta


BASE_URL = "https://webapi.yanoshin.jp/webapi/tdnet/list/"

# API上限
API_MAX_LIMIT = 300


def _build_url(
    condition: str,
    limit: int = 300,
    has_xbrl: bool = False,
) -> str:
    """APIリクエストURLを組み立てる。"""
    url = f"{BASE_URL}{condition}.json"
    params = []
    if limit != 300:
        params.append(f"limit={limit}")
    if has_xbrl:
        params.append("hasXBRL=1")
    if params:
        url += "?" + "&".join(params)
    return url


def _fetch(url: str) -> dict:
    """URLからJSONを取得して辞書として返す。"""
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _extract_items(data: dict) -> list[dict]:
    """APIレスポンスからアイテムのリストを抽出する。"""
    items = []
    for entry in data.get("items", []):
        tdnet = entry.get("Tdnet", {})
        items.append(tdnet)
    return items


def _iter_dates(start: date, end: date):
    """日付範囲をイテレートする（両端含む）。"""
    cur = start
    while cur <= end:
        yield cur
        cur += timedelta(days=1)


# ── 公開API ──────────────────────────────────────────


def fetch_recent(limit: int = 300, has_xbrl: bool = False) -> list[dict]:
    """最新の適時開示情報を取得する。"""
    url = _build_url("recent", limit=min(limit, API_MAX_LIMIT), has_xbrl=has_xbrl)
    return _extract_items(_fetch(url))


def fetch_by_code(
    code: str,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
    """証券コードで絞り込んで取得する。複数コードはハイフン区切り。"""
    code = code.strip()
    if not code:
        return []
    url = _build_url(code, limit=min(limit, API_MAX_LIMIT), has_xbrl=has_xbrl)
    return _extract_items(_fetch(url))


def fetch_by_date(
    target_date: date,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
    """指定日の適時開示情報を取得する。"""
    condition = target_date.strftime("%Y%m%d")
    url = _build_url(condition, limit=min(limit, API_MAX_LIMIT), has_xbrl=has_xbrl)
    return _extract_items(_fetch(url))


def fetch_by_date_range(
    start_date: date,
    end_date: date,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
    """
    日付範囲で適時開示情報を取得する。
    APIの300件上限を回避するため、1日ずつ取得して結合する。
    """
    if start_date == end_date:
        return fetch_by_date(start_date, limit=limit, has_xbrl=has_xbrl)

    all_items = []
    for d in _iter_dates(start_date, end_date):
        items = fetch_by_date(d, limit=API_MAX_LIMIT, has_xbrl=has_xbrl)
        all_items.extend(items)
        # API負荷軽減
        if d != end_date:
            time.sleep(0.3)

    # 新しい順にソート
    all_items.sort(key=lambda x: x.get("pubdate", ""), reverse=True)
    return all_items


def fetch_by_code_and_date_range(
    code: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
    """
    証券コードと日付範囲を組み合わせて検索する。
    APIは証券コードと日付範囲の同時指定に対応していないため、
    証券コードで取得した後にローカルで日付フィルタを適用する。
    """
    items = fetch_by_code(code, limit=limit, has_xbrl=has_xbrl)
    if start_date or end_date:
        filtered = []
        for item in items:
            pub = item.get("pubdate", "")
            if not pub:
                continue
            pub_date_str = pub.split(" ")[0]
            try:
                pub_date = date.fromisoformat(pub_date_str)
            except ValueError:
                continue
            if start_date and pub_date < start_date:
                continue
            if end_date and pub_date > end_date:
                continue
            filtered.append(item)
        return filtered
    return items
