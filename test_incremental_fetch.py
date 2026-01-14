#!/usr/bin/env python3
"""
增量/全量爬取功能测试脚本

用于验证新增的爬取模式功能是否正常工作
"""

import asyncio
import requests
import json
from typing import Dict, Any
import sys
from datetime import datetime

# API 配置
API_BASE_URL = "http://localhost:8000"
CRAWL_ENDPOINT = f"{API_BASE_URL}/crawl/draws"

# 测试颜色输出


class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'


def log_test(test_name: str):
    print(f"\n{Colors.BLUE}{'='*60}{Colors.END}")
    print(f"{Colors.BLUE}测试: {test_name}{Colors.END}")
    print(f"{Colors.BLUE}{'='*60}{Colors.END}")


def log_success(message: str):
    print(f"{Colors.GREEN}✓ {message}{Colors.END}")


def log_error(message: str):
    print(f"{Colors.RED}✗ {message}{Colors.END}")


def log_info(message: str):
    print(f"{Colors.YELLOW}ℹ {message}{Colors.END}")


def print_response(response: Dict[str, Any]):
    """美化打印响应"""
    print(f"\n响应状态: {response.get('ok', 'N/A')}")
    print(f"新增数据: {response.get('count', 0)} 期")
    print(f"跳过数据: {response.get('skipped', 0)} 期")
    print(f"爬取模式: {response.get('mode', 'N/A')}")

    if response.get('warnings'):
        print(f"警告信息:")
        for warning in response['warnings']:
            print(f"  - {warning}")

    if response.get('error'):
        print(f"错误: {response['error']}")


async def test_incremental_first_time():
    """测试1：首次增量爬取"""
    log_test("首次增量爬取（数据库可能为空）")

    try:
        response = requests.post(
            f"{CRAWL_ENDPOINT}/dlt",
            params={
                "mode": "incremental",
                "limit": 30
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        print_response(result)

        if result.get('ok'):
            log_success(f"首次增量爬取成功，新增 {result.get('count', 0)} 期数据")
            return True
        else:
            log_error(f"爬取失败: {result.get('error')}")
            return False

    except Exception as e:
        log_error(f"请求失败: {str(e)}")
        return False


async def test_incremental_second_time():
    """测试2：第二次增量爬取（应该跳过已有数据）"""
    log_test("第二次增量爬取（应该产生相同的跳过数据）")

    try:
        response = requests.post(
            f"{CRAWL_ENDPOINT}/dlt",
            params={
                "mode": "incremental",
                "limit": 30
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        print_response(result)

        if result.get('ok'):
            skipped = result.get('skipped', 0)
            if skipped > 0:
                log_success(f"增量爬取幂等性验证成功，跳过 {skipped} 期数据")
                return True
            else:
                log_info("未跳过任何数据（可能有新开奖）")
                return True
        else:
            log_error(f"爬取失败: {result.get('error')}")
            return False

    except Exception as e:
        log_error(f"请求失败: {str(e)}")
        return False


async def test_full_crawl():
    """测试3：全量爬取"""
    log_test("全量爬取最新50期数据")

    try:
        response = requests.post(
            f"{CRAWL_ENDPOINT}/dlt",
            params={
                "mode": "full",
                "limit": 50
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        print_response(result)

        if result.get('ok'):
            count = result.get('count', 0)
            if count > 0:
                log_success(f"全量爬取成功，保存 {count} 期数据")
                return True
            else:
                log_error("全量爬取返回0条数据")
                return False
        else:
            log_error(f"爬取失败: {result.get('error')}")
            return False

    except Exception as e:
        log_error(f"请求失败: {str(e)}")
        return False


async def test_ssq_incremental():
    """测试4：双色球增量爬取"""
    log_test("双色球增量爬取")

    try:
        response = requests.post(
            f"{CRAWL_ENDPOINT}/ssq",
            params={
                "mode": "incremental",
                "limit": 20
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        print_response(result)

        if result.get('ok'):
            log_success(f"双色球增量爬取成功")
            return True
        else:
            log_error(f"爬取失败: {result.get('error')}")
            return False

    except Exception as e:
        log_error(f"请求失败: {str(e)}")
        return False


async def test_invalid_mode():
    """测试5：无效模式处理"""
    log_test("测试无效的爬取模式")

    try:
        response = requests.post(
            f"{CRAWL_ENDPOINT}/dlt",
            params={
                "mode": "invalid_mode",
                "limit": 30
            },
            timeout=60
        )
        result = response.json()
        print_response(result)

        if not result.get('ok') and 'error' in result:
            log_success(f"正确处理无效模式，错误信息: {result.get('error')}")
            return True
        else:
            log_error("应该返回错误但没有")
            return False

    except Exception as e:
        log_error(f"请求失败: {str(e)}")
        return False


async def test_edge_cases():
    """测试6：边界情况"""
    log_test("测试边界情况（limit=1, limit=100）")

    test_cases = [
        ("limit=1", {"mode": "full", "limit": 1}),
        ("limit=100", {"mode": "full", "limit": 100}),
    ]

    all_passed = True
    for case_name, params in test_cases:
        try:
            response = requests.post(
                f"{CRAWL_ENDPOINT}/dlt",
                params=params,
                timeout=60
            )
            result = response.json()

            if result.get('ok'):
                log_success(
                    f"边界情况 {case_name}: 成功，获取 {result.get('count', 0)} 期")
            else:
                log_error(f"边界情况 {case_name}: 失败 - {result.get('error')}")
                all_passed = False

        except Exception as e:
            log_error(f"边界情况 {case_name}: 请求失败 - {str(e)}")
            all_passed = False

    return all_passed


async def test_curl_examples():
    """显示可用的 curl 测试命令"""
    log_test("可用的 curl 测试命令")

    examples = [
        ("增量爬取（默认）",
         "curl -X POST 'http://localhost:8000/crawl/draws/dlt'"),

        ("增量爬取最多30期",
         "curl -X POST 'http://localhost:8000/crawl/draws/dlt?mode=incremental&limit=30'"),

        ("全量爬取最新100期",
         "curl -X POST 'http://localhost:8000/crawl/draws/dlt?mode=full&limit=100'"),

        ("双色球全量爬取",
         "curl -X POST 'http://localhost:8000/crawl/draws/ssq?mode=full&limit=50'"),
    ]

    for desc, cmd in examples:
        print(f"\n{desc}:")
        print(f"  {Colors.BLUE}{cmd}{Colors.END}")

    return True


async def main():
    """运行所有测试"""
    print(f"\n{Colors.YELLOW}{'='*60}{Colors.END}")
    print(f"{Colors.YELLOW}  彩票AI - 增量/全量爬取功能测试{Colors.END}")
    print(f"{Colors.YELLOW}  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.END}")
    print(f"{Colors.YELLOW}{'='*60}{Colors.END}")

    # 验证 API 可用性
    print(f"\n{Colors.BLUE}检查 API 可用性...{Colors.END}")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            log_success(f"API 服务可用 ({API_BASE_URL})")
        else:
            log_error(f"API 返回错误状态: {response.status_code}")
            print(f"\n{Colors.RED}请确保服务已启动: python -m app.main{Colors.END}")
            return
    except Exception as e:
        log_error(f"无法连接到 API: {str(e)}")
        print(f"\n{Colors.RED}请确保服务已启动: python -m app.main{Colors.END}")
        return

    # 运行测试
    results = []

    results.append(("首次增量爬取", await test_incremental_first_time()))
    results.append(("第二次增量爬取", await test_incremental_second_time()))
    results.append(("全量爬取", await test_full_crawl()))
    results.append(("双色球增量爬取", await test_ssq_incremental()))
    results.append(("无效模式处理", await test_invalid_mode()))
    results.append(("边界情况测试", await test_edge_cases()))
    results.append(("curl 命令示例", await test_curl_examples()))

    # 测试摘要
    print(f"\n{Colors.YELLOW}{'='*60}{Colors.END}")
    print(f"{Colors.YELLOW}  测试摘要{Colors.END}")
    print(f"{Colors.YELLOW}{'='*60}{Colors.END}")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = f"{Colors.GREEN}✓ PASS{Colors.END}" if result else f"{Colors.RED}✗ FAIL{Colors.END}"
        print(f"{test_name:<30} {status}")

    print(f"\n总体: {Colors.GREEN}{passed}/{total} 测试通过{Colors.END}\n")

    if passed == total:
        print(f"{Colors.GREEN}所有测试都通过了！{Colors.END}\n")
    else:
        print(f"{Colors.YELLOW}部分测试失败，请查看上面的详细信息{Colors.END}\n")

if __name__ == "__main__":
    asyncio.run(main())
