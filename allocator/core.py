"""
Campaign Budget Allocator
--------------------------
A Reach / Depth / Duration (RDD) model for splitting a fixed marketing
budget across channels.

- Reach:    how many of your ICP this channel can realistically expose you to
- Depth:    how well this channel converts / how strong the engagement is
- Duration: how long the value of the spend compounds (evergreen SEO vs.
            a one-day webinar, for example)

Each channel is scored 1-5 on each dimension. Weighted scores determine
each channel's proportional share of the total budget, with optional
min/max spend guardrails per channel.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Channel:
    name: str
    reach: float                    # 1-5
    depth: float                    # 1-5
    duration: float                 # 1-5
    min_spend: float = 0.0          # optional floor, in currency units
    max_spend: Optional[float] = None  # optional cap, in currency units

    def score(self, weights: "RDDWeights") -> float:
        return (
            self.reach * weights.reach
            + self.depth * weights.depth
            + self.duration * weights.duration
        )


@dataclass
class RDDWeights:
    reach: float = 1.0
    depth: float = 1.0
    duration: float = 1.0

    def normalized(self) -> "RDDWeights":
        total = self.reach + self.depth + self.duration
        if total == 0:
            raise ValueError("Weights cannot all be zero.")
        return RDDWeights(self.reach / total, self.depth / total, self.duration / total)


@dataclass
class Allocation:
    channel: str
    score: float
    share: float     # fraction of total budget, 0-1
    budget: float


def allocate_budget(
    total_budget: float,
    channels: List[Channel],
    weights: Optional[RDDWeights] = None,
    iterations: int = 5,
) -> List[Allocation]:
    """
    Allocate a total budget across channels proportional to their RDD score.

    Uses iterative water-filling: channels are allocated proportional to
    score, then any channel that breaches its min/max is locked at that
    boundary and the remaining budget is re-split among the still-free
    channels. Repeats until stable (or `iterations` is reached), so totals
    always sum back to `total_budget`.
    """
    if not channels:
        raise ValueError("At least one channel is required.")
    if total_budget <= 0:
        raise ValueError("total_budget must be positive.")

    weights = (weights or RDDWeights()).normalized()
    scores = {c.name: c.score(weights) for c in channels}
    total_score = sum(scores.values())
    if total_score <= 0:
        raise ValueError("Channel scores must sum to a positive number.")

    remaining_budget = total_budget
    free_channels = list(channels)
    locked: Dict[str, float] = {}

    for _ in range(iterations):
        if not free_channels:
            break
        free_score_total = sum(scores[c.name] for c in free_channels)
        if free_score_total <= 0:
            break

        proposed = {
            c.name: remaining_budget * (scores[c.name] / free_score_total)
            for c in free_channels
        }

        newly_locked = []
        for c in free_channels:
            amt = proposed[c.name]
            if amt < c.min_spend:
                locked[c.name] = c.min_spend
                remaining_budget -= c.min_spend
                newly_locked.append(c)
            elif c.max_spend is not None and amt > c.max_spend:
                locked[c.name] = c.max_spend
                remaining_budget -= c.max_spend
                newly_locked.append(c)

        if not newly_locked:
            for c in free_channels:
                locked[c.name] = proposed[c.name]
            free_channels = []
            break

        free_channels = [c for c in free_channels if c not in newly_locked]

    # Safety net: split whatever's left equally if constraints never stabilized
    if free_channels:
        share = remaining_budget / len(free_channels)
        for c in free_channels:
            locked[c.name] = share

    results = []
    for c in channels:
        budget = round(locked.get(c.name, 0.0), 2)
        results.append(
            Allocation(
                channel=c.name,
                score=round(scores[c.name], 3),
                share=round(budget / total_budget, 4) if total_budget else 0.0,
                budget=budget,
            )
        )
    return results
