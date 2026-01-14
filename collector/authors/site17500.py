from __future__ import annotations

import re
from urllib.parse import urljoin
import httpx
from bs4 import BeautifulSoup

def _extract_issue(text: str, issue_regex: str) -> str | None:
    m = re.search(issue_regex, text)
    if not m:
        return None
    return m.group(1)

def _numbers_from_text(text: str, number_regex: str) -> list[int]:
    ns = re.findall(number_regex, text)
    out = []
    for s in ns:
        try:
            n = int(s)
            out.append(n)
        except Exception:
            continue
    return out

def _split_front_back_candidates(nums: list[int], front_range: tuple[int,int], back_range: tuple[int,int]) -> tuple[list[int], list[int]]:
    f1,f2 = front_range
    b1,b2 = back_range
    front = [n for n in nums if f1 <= n <= f2]
    back = [n for n in nums if b1 <= n <= b2]
    # de-dup preserve order
    def dedup(xs):
        seen=set()
        res=[]
        for x in xs:
            if x in seen: 
                continue
            seen.add(x); res.append(x)
        return res
    return dedup(front), dedup(back)

def _pick_pool(front: list[int], back: list[int], front_size_rng: tuple[int,int], back_size_rng: tuple[int,int]) -> tuple[list[int], list[int]]:
    # Heuristic: choose top unique in order; if too big, shrink.
    fmin,fmax = front_size_rng
    bmin,bmax = back_size_rng
    # clamp sizes; if not enough, keep what we have
    f = front[:min(len(front), fmax)]
    b = back[:min(len(back), bmax)]
    # if too small, still accept (some authors may provide fewer)
    return sorted(set(f)), sorted(set(b))

async def crawl_17500_list(list_url: str, link_selector: str) -> list[str]:
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        r = await client.get(list_url)
        r.raise_for_status()
        html = r.text
    soup = BeautifulSoup(html, "lxml")
    links = []
    for a in soup.select(link_selector):
        href = a.get("href")
        if not href:
            continue
        full = urljoin(list_url, href)
        if full not in links:
            links.append(full)
    return links

async def crawl_17500_detail(detail_url: str, detail_selector: str) -> tuple[str, str, str]:
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        r = await client.get(detail_url)
        r.raise_for_status()
        html = r.text
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.text.strip() if soup.title else ""
    box = soup.select_one(detail_selector)
    text = ""
    if box:
        text = box.get_text("\n", strip=True)
    else:
        text = soup.get_text("\n", strip=True)
    return title, text, html

async def extract_dlt_prediction_from_17500(
    detail_url: str,
    title: str,
    text: str,
    parser_cfg: dict,
    game_def: dict
) -> dict | None:
    issue = _extract_issue(title + "\n" + text, parser_cfg.get("issue_regex", r"(\d{5,7})期"))
    if not issue:
        # some pages may use "第xxxx期"
        m = re.search(r"第(\d{5,7})期", title + "\n" + text)
        if m:
            issue = m.group(1)
    if not issue:
        return None

    nums = _numbers_from_text(text, parser_cfg.get("number_regex", r"\b\d{1,2}\b"))
    front_range = tuple(game_def["front_range"])
    back_range = tuple(game_def["back_range"])
    front, back = _split_front_back_candidates(nums, (front_range[0], front_range[1]), (back_range[0], back_range[1]))
    front_pool, back_pool = _pick_pool(front, back, tuple(parser_cfg.get("front_pool_size_range",[10,20])), tuple(parser_cfg.get("back_pool_size_range",[2,6])))

    if len(front_pool) == 0 or len(back_pool) == 0:
        # If parsing failed, skip (better than polluting data)
        return None

    return {
        "issue": issue,
        "front_pool": front_pool,
        "back_pool": back_pool,
        "article_url": detail_url,
        "title": title,
        "raw_text": text,
    }
