from __future__ import annotations

import random
from dataclasses import dataclass

@dataclass
class ArmScore:
    tier_code: str
    arm_code: str
    sampled: float

def thompson_sample(alpha: float, beta: float) -> float:
    # random.betavariate uses alpha/beta
    return random.betavariate(max(1e-6, alpha), max(1e-6, beta))

def pick_recommended(stats: list[tuple[str,str,float,float]]) -> ArmScore:
    """stats: list of (tier_code, arm_code, alpha, beta)"""
    best = None
    for tier, arm, a, b in stats:
        s = thompson_sample(a, b)
        cand = ArmScore(tier_code=tier, arm_code=arm, sampled=s)
        if best is None or cand.sampled > best.sampled:
            best = cand
    assert best is not None
    return best
