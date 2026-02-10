"""
TDnet WEB-API 通信クライアント
やのしん提供の非公式APIを利用して適時開示情報を取得する。
https://webapi.yanoshin.jp/edinet/
"""

import requests
from typing import Optional
from datetime import date


BASE_URL = "https://webapi.yanoshin.jp/webapi/tdnet/list/"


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


# ── 公開API ──────────────────────────────────────────


def fetch_recent(limit: int = 300, has_xbrl: bool = False) -> list[dict]:
    """最新の適時開示情報を取得する。"""
    url = _build_url("recent", limit=limit, has_xbrl=has_xbrl)
    return _extract_items(_fetch(url))


def fetch_by_code(
    code: str,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
    """証券コードで絞り込んで取得する。複数コードはハイフン区切り。"""
    # 入力サニタイズ: 空白除去
    code = code.strip()
    if not code:
        return []
    url = _build_url(code, limit=limit, has_xbrl=has_xbrl)
    return _extract_items(_fetch(url))


def fetch_by_date(
    target_date: date,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
    """指定日の適時開示情報を取得する。"""
    condition = target_date.strftime("%Y%m%d")
    url = _build_url(condition, limit=limit, has_xbrl=has_xbrl)
    return _extract_items(_fetch(url))


def fetch_by_date_range(
    start_date: date,
    end_date: date,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
    """日付範囲で適時開示情報を取得する。"""
    condition = f"{start_date.strftime('%Y%m%d')}-{end_date.strftime('%Y%m%d')}"
    url = _build_url(condition, limit=limit, has_xbrl=has_xbrl)
    return _extract_items(_fetch(url))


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
            # "2026-02-09 18:40:00" → date部分を抽出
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
