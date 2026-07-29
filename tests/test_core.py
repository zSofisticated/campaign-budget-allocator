import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from allocator.core import Channel, RDDWeights, allocate_budget


def test_allocations_sum_to_budget():
    channels = [
        Channel("LinkedIn Ads", reach=4, depth=3, duration=2),
        Channel("Google Search", reach=3, depth=4, duration=4),
        Channel("Partner Co-Marketing", reach=3, depth=5, duration=5),
    ]
    results = allocate_budget(50000, channels)
    total = sum(r.budget for r in results)
    assert abs(total - 50000) < 0.01


def test_higher_score_gets_more_budget():
    channels = [
        Channel("Weak", reach=1, depth=1, duration=1),
        Channel("Strong", reach=5, depth=5, duration=5),
    ]
    results = allocate_budget(10000, channels)
    by_name = {r.channel: r.budget for r in results}
    assert by_name["Strong"] > by_name["Weak"]


def test_max_spend_cap_is_respected():
    channels = [
        Channel("Capped", reach=5, depth=5, duration=5, max_spend=1000),
        Channel("Uncapped", reach=1, depth=1, duration=1),
    ]
    results = allocate_budget(10000, channels)
    by_name = {r.channel: r.budget for r in results}
    assert by_name["Capped"] <= 1000.01
    assert abs(sum(by_name.values()) - 10000) < 0.01


def test_min_spend_floor_is_respected():
    channels = [
        Channel("MustFund", reach=1, depth=1, duration=1, min_spend=2000),
        Channel("HighScore", reach=5, depth=5, duration=5),
    ]
    results = allocate_budget(10000, channels)
    by_name = {r.channel: r.budget for r in results}
    assert by_name["MustFund"] >= 1999.99


def test_weights_shift_allocation():
    channels = [
        Channel("ReachHeavy", reach=5, depth=1, duration=1),
        Channel("DepthHeavy", reach=1, depth=5, duration=1),
    ]
    reach_favored = allocate_budget(10000, channels, RDDWeights(reach=3, depth=1, duration=1))
    depth_favored = allocate_budget(10000, channels, RDDWeights(reach=1, depth=3, duration=1))

    reach_share = {r.channel: r.budget for r in reach_favored}
    depth_share = {r.channel: r.budget for r in depth_favored}

    assert reach_share["ReachHeavy"] > depth_share["ReachHeavy"]
