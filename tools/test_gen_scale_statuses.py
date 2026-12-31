#!/usr/bin/env python3
"""Tests for tools/gen_scale_statuses.py (OBS042 scaling ladder generator)."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("gen_scale_statuses", ROOT / "tools/gen_scale_statuses.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

SAMPLE = (
    'new entry "CHAOS_VIT_1"\r\n'
    'type "StatusData"\r\n'
    'data "Boosts" "IncreaseMaxHP(20%)"\r\n'
    '\r\n'
)


def test_block_contains_all_ladder_and_hp_statuses():
    block = "\n".join(gen.build_block())
    for code, full in gen.STATS:
        for t in gen.TIERS:
            assert f'new entry "CHAOS_SCALE_{code}_{t}"' in block
            assert f'data "Boosts" "Ability({full},{t})"' in block
    for floor, name, boosts, _label in gen.HP_BANDS:
        assert f'new entry "{name}"' in block
        assert f'data "Boosts" "{boosts}"' in block
    assert block.count('data "StackId"') == len(gen.STATS) * len(gen.TIERS) + len(gen.HP_BANDS)


def test_render_appends_to_file_without_markers_and_preserves_crlf():
    out = gen.render(SAMPLE)
    assert out.startswith(SAMPLE)
    assert gen.BEGIN in out and gen.END in out
    assert "\r\n" in out and "\n" not in out.replace("\r\n", "")


def test_render_is_idempotent():
    once = gen.render(SAMPLE)
    twice = gen.render(once)
    assert once == twice
    assert twice.count(gen.BEGIN) == 1 and twice.count(gen.END) == 1


def test_render_replaces_existing_block():
    stale = SAMPLE + gen.BEGIN + "\r\n// old junk\r\n" + gen.END + "\r\n"
    out = gen.render(stale)
    assert "old junk" not in out
    assert out.count(gen.BEGIN) == 1
    assert 'new entry "CHAOS_SCALE_STR_1"' in out


def test_tiers_cover_point_range_binary():
    # every total 0..20 decomposes into the tier set (1 present => all integers)
    tiers = sorted(gen.TIERS)
    assert tiers[0] == 1
    assert sum(tiers) >= 20
    for total in range(0, 21):
        rem, used = total, []
        for t in sorted(gen.TIERS, reverse=True):
            while rem >= t:
                used.append(t)
                rem -= t
        assert rem == 0 and sum(used) == total


if __name__ == "__main__":
    sys.exit(0)
