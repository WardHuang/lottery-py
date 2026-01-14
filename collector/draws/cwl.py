from __future__ import annotations

import httpx
import datetime as dt
from typing import Any

def _parse_nums(s: str) -> list[int]:
    # cwl uses formats like "01,02,03,04,05,06+07" or similar
    s = s.replace("|", "+").replace(" ", ",").replace(";", ",")
    s = s.replace("+", ",")
    parts = [p.strip() for p in s.split(",") if p.strip()]
    nums = []
    for p in parts:
        if p.isdigit():
            nums.append(int(p))
    return nums

async def fetch_cwl_history(endpoint_url: str, name: str, page_no: int = 1, page_size: int = 30, issue_count: int = 30) -> dict[str, Any]:
    params = {
        "name": name,
        "issueCount": issue_count,
        "issueStart": "",
        "issueEnd": "",
        "dayStart": "",
        "dayEnd": "",
        "pageNo": page_no,
        "pageSize": page_size,
        "systemType": "PC",
    }
    # follow_redirects=True to handle 302/token/cookie
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        r = await client.get(endpoint_url, params=params)
        r.raise_for_status()
        return r.json()

def normalize_item_ssq(item: dict) -> tuple[str, dt.date | None, list[int], list[int], dict]:
    issue = str(item.get("code") or item.get("issue") or "")
    date_s = item.get("date") or item.get("drawDate") or None
    draw_date = None
    if isinstance(date_s, str) and len(date_s) >= 10:
        try:
            draw_date = dt.date.fromisoformat(date_s[:10])
        except Exception:
            draw_date = None
    red_s = item.get("red") or item.get("reds") or item.get("number") or ""
    blue_s = item.get("blue") or item.get("blues") or ""
    red = _parse_nums(str(red_s))
    blue = _parse_nums(str(blue_s))
    return issue, draw_date, sorted(red), sorted(blue), item
