from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class Tier:
    code: str
    front_topn: int
    back_topn: int
    ticket_count: int
