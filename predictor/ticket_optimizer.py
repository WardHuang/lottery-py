from __future__ import annotations

import random
from typing import Dict, List, Tuple


def _weighted_choice(items: List[int], weights: Dict[int, float], rng: random.Random) -> int:
    ws = [max(1e-9, float(weights.get(i, 0.0))) for i in items]
    s = sum(ws)
    if s <= 0:
        return rng.choice(items)
    r = rng.random() * s
    acc = 0.0
    for i, w in zip(items, ws):
        acc += w
        if acc >= r:
            return i
    return items[-1]


def _bucket_front(n: int) -> int:
    # 1..35: low(1-12), mid(13-24), high(25-35)
    if n <= 12:
        return 0
    if n <= 24:
        return 1
    return 2


def generate_tickets(
    front_pool: List[int],
    back_pool: List[int],
    front_scores: Dict[int, float],
    back_scores: Dict[int, float],
    ticket_count: int,
    seed: int,
    mode: str = "GREEDY"
) -> List[dict]:
    """Generate tickets (5+2) from pools.

    mode:
      - GREEDY: maximize expected score with mild diversity
      - DIVERSE: enforce bucket coverage & odd/even balance more strongly
    """
    rng = random.Random(seed)
    tickets = []
    usage_f = {n: 0 for n in front_pool}
    usage_b = {n: 0 for n in back_pool}

    # If pool is exactly 5/2 => only 1 ticket
    if len(front_pool) == 5 and len(back_pool) == 2:
        return [{"front": sorted(front_pool), "back": sorted(back_pool)}]

    for _ in range(ticket_count):
        # dynamic weights penalize over-used numbers
        def f_weight(n):
            base = float(front_scores.get(n, 0.0))
            penal = 1.0 / (1.0 + usage_f.get(n, 0) * (2.0 if mode=="DIVERSE" else 1.0))
            return base * penal + 1e-6

        def b_weight(n):
            base = float(back_scores.get(n, 0.0))
            penal = 1.0 / (1.0 + usage_b.get(n, 0) * (2.0 if mode=="DIVERSE" else 1.0))
            return base * penal + 1e-6

        # pick front 5
        chosen_f = []
        candidates_f = list(front_pool)
        for i in range(5):
            # optional constraints
            if mode == "DIVERSE":
                # if last picks remaining, enforce bucket coverage if possible
                need_buckets = {0,1,2} - {_bucket_front(x) for x in chosen_f}
                remaining_slots = 5 - len(chosen_f)
                if need_buckets and remaining_slots <= len(need_buckets):
                    # restrict candidates to needed buckets
                    candidates_needed = [x for x in candidates_f if _bucket_front(x) in need_buckets]
                    if candidates_needed:
                        pick = _weighted_choice(candidates_needed, {x: f_weight(x) for x in candidates_needed}, rng)
                    else:
                        pick = _weighted_choice(candidates_f, {x: f_weight(x) for x in candidates_f}, rng)
                else:
                    pick = _weighted_choice(candidates_f, {x: f_weight(x) for x in candidates_f}, rng)
            else:
                pick = _weighted_choice(candidates_f, {x: f_weight(x) for x in candidates_f}, rng)

            chosen_f.append(pick)
            candidates_f.remove(pick)

        # odd/even balance (diverse): try local swap if extreme
        if mode == "DIVERSE":
            odds = sum(1 for x in chosen_f if x % 2 == 1)
            if odds in (0,1,4,5) and len(front_pool) >= 7:
                # try swap one number
                pool_left = [x for x in front_pool if x not in chosen_f]
                if pool_left:
                    out_idx = rng.randrange(0,5)
                    new = _weighted_choice(pool_left, {x: f_weight(x) for x in pool_left}, rng)
                    chosen_f[out_idx] = new

        # pick back 2
        chosen_b = []
        candidates_b = list(back_pool)
        for i in range(2):
            pick = _weighted_choice(candidates_b, {x: b_weight(x) for x in candidates_b}, rng)
            chosen_b.append(pick)
            candidates_b.remove(pick)

        chosen_f = sorted(chosen_f)
        chosen_b = sorted(chosen_b)

        # de-dup tickets
        key = (tuple(chosen_f), tuple(chosen_b))
        if any((tuple(t["front"]), tuple(t["back"])) == key for t in tickets):
            # small mutation attempt
            if len(front_pool) > 5:
                replace_from = rng.choice(chosen_f)
                available = [x for x in front_pool if x not in chosen_f]
                if available:
                    chosen_f.remove(replace_from)
                    chosen_f.append(_weighted_choice(available, front_scores, rng))
                    chosen_f = sorted(set(chosen_f))
                    # ensure size 5
                    while len(chosen_f) < 5:
                        chosen_f.append(rng.choice([x for x in front_pool if x not in chosen_f]))
                    chosen_f = sorted(chosen_f[:5])
            key = (tuple(chosen_f), tuple(chosen_b))

        tickets.append({"front": chosen_f, "back": chosen_b})
        for x in chosen_f:
            usage_f[x] = usage_f.get(x, 0) + 1
        for x in chosen_b:
            usage_b[x] = usage_b.get(x, 0) + 1

    return tickets
