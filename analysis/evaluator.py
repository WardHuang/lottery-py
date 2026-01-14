from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

def _near_hit(draw_nums: Iterable[int], pool: Iterable[int], delta: int = 1) -> int:
    pool_set = set(pool)
    cnt = 0
    for n in draw_nums:
        if (n - delta) in pool_set or (n + delta) in pool_set:
            cnt += 1
    return cnt

def _between_hit(draw_nums: Iterable[int], pool: Iterable[int]) -> int:
    pool_set = set(pool)
    cnt = 0
    for n in draw_nums:
        if (n - 1) in pool_set and (n + 1) in pool_set:
            cnt += 1
    return cnt

@dataclass
class AuthorEval:
    hit_front: int
    hit_back: int
    near_front: int
    near_back: int
    detail: dict

def eval_author_against_draw(front_draw: list[int], back_draw: list[int], front_pool: list[int], back_pool: list[int]) -> AuthorEval:
    front_set = set(front_pool)
    back_set = set(back_pool)
    hit_front = sum(1 for n in front_draw if n in front_set)
    hit_back = sum(1 for n in back_draw if n in back_set)
    near_front = _near_hit(front_draw, front_pool, 1)
    near_back = _near_hit(back_draw, back_pool, 1)
    between_front = _between_hit(front_draw, front_pool)
    between_back = _between_hit(back_draw, back_pool)

    detail = {
        "front_draw": front_draw, "back_draw": back_draw,
        "front_pool": front_pool, "back_pool": back_pool,
        "hit_front_nums": [n for n in front_draw if n in front_set],
        "hit_back_nums": [n for n in back_draw if n in back_set],
        "near_front_nums": [n for n in front_draw if (n-1) in front_set or (n+1) in front_set],
        "near_back_nums": [n for n in back_draw if (n-1) in back_set or (n+1) in back_set],
        "between_front": between_front,
        "between_back": between_back,
    }
    return AuthorEval(hit_front=hit_front, hit_back=hit_back, near_front=near_front, near_back=near_back, detail=detail)
