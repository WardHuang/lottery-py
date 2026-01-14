from __future__ import annotations

import httpx
import datetime as dt
from typing import Any
import asyncio
import logging

logger = logging.getLogger(__name__)


def _parse_nums(s: str) -> list[int]:
    """解析各种格式的号码字符串 (01 02 03 | 01,02,03 等)"""
    s = s.replace("|", "+").replace(" ",
                                    ",").replace("  ", " ").replace(";", ",")
    s = s.replace("+", ",")
    parts = [p.strip() for p in s.split(",") if p.strip()]
    nums = []
    for p in parts:
        if p.isdigit():
            nums.append(int(p))
    return nums


async def fetch_sporttery_history(
    endpoint_url: str,
    mapping: dict,
    page_size: int = 30,
    page_no: int = 1,
    term_limits: int = 30,
    max_retries: int = 3,
    timeout: int = 30
) -> list[dict[str, Any]]:
    """
    从体彩网站抓取开奖历史数据，支持多页爬取和重试机制

    Args:
        endpoint_url: API地址
        mapping: 游戏参数映射
        page_size: 分页大小（每页条数）
        page_no: 起始页号
        term_limits: 期数限制（总共要爬取的期数）
        max_retries: 最大重试次数
        timeout: 超时时间（秒）

    Returns:
        开奖数据列表
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": "https://www.sporttery.cn/",
        "Origin": "https://www.sporttery.cn",
    }

    all_items = []
    current_page = page_no
    collected = 0
    target = term_limits

    logger.info(f"[Sporttery] 开始多页爬取，目标 {target} 期，每页 {page_size} 条")

    while collected < target:
        # 计算本页应该获取的数量
        remaining = target - collected
        current_page_size = min(page_size, remaining)

        params = {
            "gameNo": mapping.get("gameNo"),
            "provinceId": mapping.get("provinceId", 0),
            "pageSize": page_size,  # 请求的大小保持为 page_size
            "isVerify": mapping.get("isVerify", 1),
            "pageNo": current_page,
            "termLimits": target,  # termLimits 表示总期数
        }

        last_error = None
        page_success = False

        for attempt in range(max_retries):
            try:
                logger.debug(
                    f"[Sporttery] 第 {current_page} 页 - 尝试第 {attempt + 1}/{max_retries} 次")

                async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                    r = await client.get(endpoint_url, params=params, headers=headers)

                    # 处理不同的HTTP状态码
                    if r.status_code == 200:
                        try:
                            data = r.json()
                            value = data.get("value") or {}
                            items = value.get("list") or []

                            if not items:
                                logger.info(
                                    f"[Sporttery] 第 {current_page} 页返回空数据，停止分页")
                                page_success = True
                                break

                            logger.info(
                                f"[Sporttery] 第 {current_page} 页获取 {len(items)} 条数据")
                            all_items.extend(items)
                            collected += len(items)
                            page_success = True
                            break

                        except Exception as e:
                            logger.warning(f"[Sporttery] JSON解析失败: {str(e)}")
                            last_error = e

                    elif r.status_code in [429, 500, 502, 503, 504, 567]:
                        logger.warning(
                            f"[Sporttery] 第 {current_page} 页返回服务端错误 {r.status_code}，准备重试...")
                        last_error = f"HTTP {r.status_code}"

                        if attempt < max_retries - 1:
                            wait_time = 2 ** attempt
                            logger.debug(f"[Sporttery] 等待 {wait_time} 秒后重试...")
                            await asyncio.sleep(wait_time)
                    else:
                        logger.error(
                            f"[Sporttery] 第 {current_page} 页返回客户端错误 {r.status_code}")
                        raise ValueError(f"HTTP {r.status_code}")

            except asyncio.TimeoutError:
                logger.warning(
                    f"[Sporttery] 第 {current_page} 页请求超时（{timeout}秒）")
                last_error = "Timeout"
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)

            except Exception as e:
                logger.warning(f"[Sporttery] 第 {current_page} 页请求异常: {str(e)}")
                last_error = str(e)
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)

        # 如果该页失败，退出循环
        if not page_success:
            error_msg = f"Failed to fetch page {current_page}: {last_error}"
            logger.error(f"[Sporttery] {error_msg}")
            if collected == 0:
                raise ValueError(error_msg)
            else:
                logger.warning(
                    f"[Sporttery] 已获取 {collected}/{target} 期，因网络原因停止")
                break

        current_page += 1

    logger.info(f"[Sporttery] 分页爬取完成，共获取 {len(all_items)} 条数据")
    return all_items


def normalize_item(game_code: str, item: dict) -> tuple[str, dt.date | None, list[int], list[int], dict]:
    """
    标准化开奖数据项，从原始JSON转换为标准格式

    Args:
        game_code: 游戏代码 (如 'dlt')
        item: 原始数据项

    Returns:
        (期号, 开奖日期, 前区号码, 后区号码, 原始数据)
    """
    # 尝试多种字段名来获取期号（API可能变更字段名）
    issue = str(item.get("lotteryDrawNum") or item.get("drawNum")
                or item.get("term") or item.get("issue") or "")

    if not issue:
        logger.warning(f"[Sporttery] 无法解析期号，跳过此条数据: {item}")
        return "", None, [], [], item

    # 解析开奖日期
    date_s = item.get("lotteryDrawTime") or item.get(
        "drawTime") or item.get("drawDate") or item.get("time") or None
    draw_date = None
    if isinstance(date_s, str) and len(date_s) >= 10:
        try:
            draw_date = dt.date.fromisoformat(date_s[:10])
        except Exception as e:
            logger.warning(f"[Sporttery] 期号 {issue} 日期解析失败: {date_s}")
            draw_date = None

    # 解析号码 - 尝试多个字段名
    num_s = item.get("lotteryDrawResult") or item.get(
        "drawResult") or item.get("result") or ""
    nums = _parse_nums(str(num_s))

    if not nums:
        logger.warning(f"[Sporttery] 期号 {issue} 无法解析号码: {num_s}")
        return issue, draw_date, [], [], item

    # 根据游戏代码分割前后区
    front, back = [], []

    if game_code == "dlt":
        # 大乐透: 前5后2 (总共7个号码)
        if len(nums) >= 7:
            front = sorted(nums[:5])
            back = sorted(nums[5:7])
        elif len(nums) == 7:
            front = sorted(nums[:5])
            back = sorted(nums[5:])
        else:
            logger.warning(
                f"[Sporttery] 期号 {issue} 号码数量不符(期望7个，实际{len(nums)}): {nums}")
            # 尝试分割: 前5后2
            if len(nums) >= 5:
                front = sorted(nums[:5])
                back = sorted(nums[5:])
            else:
                front = sorted(nums)

    elif game_code == "ssq":
        # 双色球: 前6后1 (总共7个号码)
        if len(nums) >= 7:
            front = sorted(nums[:6])
            back = sorted(nums[6:7])
        else:
            logger.warning(
                f"[Sporttery] 期号 {issue} 号码数量不符(期望7个，实际{len(nums)})")
            if len(nums) >= 6:
                front = sorted(nums[:6])
                back = sorted(nums[6:])
            else:
                front = sorted(nums)

    else:
        # 其他游戏: 假设最后2个是后区
        if len(nums) > 2:
            front = sorted(nums[:-2])
            back = sorted(nums[-2:])
        else:
            front = sorted(nums)

    logger.debug(f"[Sporttery] 期号 {issue} 已解析: 前区{front} 后区{back}")
    return issue, draw_date, front, back, item
