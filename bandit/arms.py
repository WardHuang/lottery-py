from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List
import math

@dataclass(frozen=True)
class Arm:
    code: str
    desc: str

def apply_arm_adjustments(
    arm_code: str,
    area: str,
    num: int,
    base_prob: float,
    author_include_cnt: int,
    author_near_cnt: int,
    author_between_cnt: int,
    consensus_cnt: int
) -> float:
    """Return adjusted score used for ranking candidates."""
    score = base_prob

    if arm_code == "GREEDY":
        # small bonus for consensus; mild penalty to huge probabilities (none)
        score += 0.03 * min(consensus_cnt, 3)

    elif arm_code == "DIVERSE":
        # encourage mid probabilities (diversity), avoid always top-1
        # use sqrt transform
        score = math.sqrt(max(0.0, score)) + 0.02 * min(consensus_cnt, 3)

    elif arm_code == "CONSENSUS":
        # heavy bonus for consensus / include
        score += 0.07 * min(consensus_cnt, 3) + 0.03 * min(author_include_cnt, 3)

    elif arm_code == "NEARBOOST":
        score += 0.05 * min(author_near_cnt, 3) + 0.02 * min(author_between_cnt, 3)

    return float(score)
