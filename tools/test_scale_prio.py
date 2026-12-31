#!/usr/bin/env python3
"""Tests for the scale_prio curation pipeline (P1 #3 stat-scaling priority):
csv_to_threat.py emitter (tools/db_scale_prio.txt) + build_creature_db.py
builder support (sp/ss/st fields).

Hermetic: every output goes to tmp_path. The builder tests run the FULL main()
against synthetic root-template/stats/dump fixtures - never the real game data,
the real CreatureDB.lua, or tools/db_*.txt.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ct = _load("csv_to_threat")
bc = _load("build_creature_db")


def _row(name, prio=None, bl=""):
    r = {"name": name, "add_to_db_blocklist.txt": bl}
    if prio is not None:
        r["scale_prio"] = prio
    return r


# ---------------------------------------------------------------- csv_to_threat

def test_valid_rows_emit_primary_secondary_tertiary():
    rows = [_row("FixtureGolem", "str>con>dex"), _row("FixtureImp", "str>con"),
            _row("AutoMob", ""), _row("MissingColumn")]
    out, warnings = ct.compute_scale_prio(rows)
    assert warnings == []
    assert out == [("FixtureGolem", ("str", "con", "dex")),
                   ("FixtureImp", ("str", "con"))]


def test_missing_column_is_noop():
    # rows with no scale_prio key at all (column absent from the CSV)
    out, warnings = ct.compute_scale_prio([_row("Golem"), _row("Imp")])
    assert out == [] and warnings == []


def test_invalid_values_warn_and_skip():
    rows = [_row("BadToken", "str>powa"),          # unknown token
            _row("BadCount", "str>con>dex>int"),   # 4 tokens
            _row("BadSep", "str con"),             # not '>'-separated
            _row("EmptyToken", "str>>con")]        # empty token
    out, warnings = ct.compute_scale_prio(rows)
    assert out == []
    assert len(warnings) == 4
    assert all("bad scale_prio" in w and "row skipped" in w for w in warnings)


def test_tokens_normalized_lowercase_and_stripped():
    out, warnings = ct.compute_scale_prio([_row("X", " STR > CON ")])
    assert warnings == []
    assert out == [("X", ("str", "con"))]


def test_blocklisted_rows_skipped():
    out, warnings = ct.compute_scale_prio([_row("B", "str>con", bl="yes")])
    assert out == [] and warnings == []


def test_write_generated_is_idempotent(tmp_path):
    src = ROOT / "curation" / "pool-evidence.csv"
    p = tmp_path / "db_scale_prio.txt"
    p.write_text("# Hand header\n", encoding="utf-8")
    ct.write_generated(p, ["Golem str>con>dex"], src, "scale-priority overrides")
    first = p.read_bytes()
    ct.write_generated(p, ["Golem str>con>dex"], src, "scale-priority overrides")
    assert p.read_bytes() == first          # markers must not accumulate
    assert p.read_text().count("# Entries below generated") == 1


CSV_FIXTURE = (
    "name,type,route,heavy,eff_cost_adjusted,cost,scale_prio,add_to_db_blocklist.txt\n"
    "FixtureGolem,Monstrosity,theme,,10,4,str>con>dex,\n"
    "FixtureImp,Fey,theme,,8,3,str>con,\n"
    "AutoMob,Undead,theme,,,,,\n"
    "BadToken,Beast,theme,,6,3,str>powa,\n"
    "BadCount,Fey,theme,,6,3,str>con>dex>int,\n"
    "Blocklisted,Monstrosity,theme,,6,3,str>con,yes\n"
)


def _patch_emitter(monkeypatch, tmp_path, argv_extra):
    csv = tmp_path / "fixture.csv"
    csv.write_text(CSV_FIXTURE, encoding="utf-8")
    monkeypatch.setattr(ct, "DEFAULT_OUT", tmp_path / "db_threat.txt")
    monkeypatch.setattr(ct, "HOSTS_OUT", tmp_path / "db_hosts.txt")
    monkeypatch.setattr(ct, "SCALE_PRIO_OUT", tmp_path / "db_scale_prio.txt")
    monkeypatch.setattr(ct, "DRY_OUT", tmp_path / "build" / "threat.txt")
    monkeypatch.setattr(ct, "DRY_HOSTS_OUT", tmp_path / "build" / "hosts.txt")
    monkeypatch.setattr(ct, "DRY_SCALE_PRIO_OUT", tmp_path / "build" / "scale_prio.txt")

    class FakeGates:                       # no first_host intent in the fixture
        def nativeFirstHost(self, name): return None
        def prodFirstHost(self, name): return None

    monkeypatch.setattr(ct, "boot_gates", lambda: FakeGates())
    monkeypatch.setattr(sys, "argv",
                        ["csv_to_threat.py", "--csv", str(csv)] + argv_extra)
    return csv


def test_main_write_emits_scale_prio_file(monkeypatch, tmp_path, capsys):
    _patch_emitter(monkeypatch, tmp_path, ["--write"])
    ct.main()
    text = (tmp_path / "db_scale_prio.txt").read_text(encoding="utf-8")
    assert "FixtureGolem str>con>dex" in text
    assert "FixtureImp str>con" in text
    assert "BadToken" not in text and "BadCount" not in text and "Blocklisted" not in text
    out = capsys.readouterr().out
    assert "WARNING" in out and "BadToken" in out and "BadCount" in out
    dry = (tmp_path / "build" / "scale_prio.txt").read_text(encoding="utf-8")
    assert dry.strip().splitlines() == ["FixtureGolem str>con>dex",
                                        "FixtureImp str>con"]


def test_main_write_is_idempotent(monkeypatch, tmp_path):
    _patch_emitter(monkeypatch, tmp_path, ["--write"])
    ct.main()
    first = (tmp_path / "db_scale_prio.txt").read_bytes()
    ct.main()
    assert (tmp_path / "db_scale_prio.txt").read_bytes() == first


def test_main_without_write_does_not_create_file(monkeypatch, tmp_path):
    _patch_emitter(monkeypatch, tmp_path, [])
    ct.main()
    assert not (tmp_path / "db_scale_prio.txt").exists()
    assert (tmp_path / "build" / "scale_prio.txt").exists()   # dry-run still written


# ------------------------------------------------------------ build_creature_db

LSX = (
    "<node>\n"
    '\t<attribute id="LevelOverride" type="int32" value="3" />\n'
    '\t<attribute id="MapKey" type="FixedString" value="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" />\n'
    '\t<attribute id="Name" type="LSString" value="FixtureGolem" />\n'
    '\t<attribute id="Stats" type="FixedString" value="CharacterFixture" />\n'
    '\t<attribute id="Type" type="FixedString" value="character" />\n'
    "</node>\n"
)

STATS = (
    'new entry "CharacterFixture"\n'
    'type "Character"\n'
    'using "_Beasts"\n'
    'data "Vitality" "40"\n'
    'data "Strength" "14"\n'
    'data "Dexterity" "12"\n'
    'data "Constitution" "13"\n'
    'data "Wisdom" "9"\n'
    'data "Charisma" "7"\n'
    'data "Armor" "14"\n'
    '\n'
    'new entry "_Beasts"\n'
    'type "Character"\n'
    'using "_Base"\n'
    'data "Vitality" "40"\n'
)


def _builder_env(monkeypatch, tmp_path):
    """Synthetic root-template/stats/dump fixture env; returns the OUT path."""
    rt = tmp_path / "rt"
    rt.mkdir()
    (rt / "merged.lsx").write_text(LSX, encoding="utf-8")
    vanilla = tmp_path / "vanilla"
    stats_dir = vanilla / "Shared" / "Mods" / "Shared" / "Stats" / "Generated" / "Data"
    stats_dir.mkdir(parents=True)
    (stats_dir / "CharacterFixture.txt").write_text(STATS, encoding="utf-8")
    dump = tmp_path / "dump.txt"
    dump.write_text("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa\tFixtureGolem\n",
                    encoding="utf-8")
    out = tmp_path / "CreatureDB.lua"
    absent = tmp_path / "absent.txt"
    monkeypatch.setattr(bc, "RT", rt)
    monkeypatch.setattr(bc, "VANILLA", vanilla)
    monkeypatch.setattr(bc, "DUMP", dump)
    monkeypatch.setattr(bc, "OUT", out)
    monkeypatch.setattr(bc, "BLOCKLIST_FILE", absent)
    monkeypatch.setattr(bc, "THREAT_FILE", absent)
    monkeypatch.setattr(bc, "HOSTS_FILE", absent)
    monkeypatch.setattr(bc, "SCALE_PRIO_FILE", tmp_path / "db_scale_prio.txt")
    return out


def test_load_scale_prio_valid_rows():
    prio = {"fixturegolem": ("str", "con", "dex"), "imp": ("str", "con")}
    assert bc.scale_prio_extra("FixtureGolem", prio) == ', sp = "str", ss = "con", st = "dex"'
    assert bc.scale_prio_extra("Imp", prio) == ', sp = "str", ss = "con"'
    assert bc.scale_prio_extra("Unknown", prio) == ""


def test_load_scale_prio_missing_file_is_noop(monkeypatch, tmp_path):
    monkeypatch.setattr(bc, "SCALE_PRIO_FILE", tmp_path / "absent.txt")
    assert bc.load_scale_prio() == {}


def test_load_scale_prio_invalid_lines_warn_and_skip(monkeypatch, tmp_path, capsys):
    f = tmp_path / "db_scale_prio.txt"
    f.write_text("# header\n\nFixtureGolem str>con>dex\nImp str>con\n"
                 "BadToken str>powa\nBadCount str>con>dex>int\nNoValueHere\n",
                 encoding="utf-8")
    monkeypatch.setattr(bc, "SCALE_PRIO_FILE", f)
    assert bc.load_scale_prio() == {"fixturegolem": ("str", "con", "dex"),
                                    "imp": ("str", "con")}
    captured = capsys.readouterr().out
    assert captured.count("bad scale_prio") == 2        # BadToken + BadCount
    assert "expected '<name> <scale_prio>'" in captured  # NoValueHere (no value)


def test_builder_noop_without_scale_prio_file(monkeypatch, tmp_path):
    out = _builder_env(monkeypatch, tmp_path)
    bc.main()
    baseline = out.read_bytes()
    assert "FixtureGolem_aaaaaaaa" in baseline.decode()
    # comments-only file = zero rows = still byte-identical output
    (tmp_path / "db_scale_prio.txt").write_text("# nothing curated yet\n",
                                                encoding="utf-8")
    bc.main()
    assert out.read_bytes() == baseline


def test_builder_emits_scale_prio_fields(monkeypatch, tmp_path):
    out = _builder_env(monkeypatch, tmp_path)
    (tmp_path / "db_scale_prio.txt").write_text(
        "# comment\n\nFixtureGolem str>con>dex\n", encoding="utf-8")
    bc.main()
    line = next(l for l in out.read_text().splitlines() if "FixtureGolem" in l)
    assert ', sp = "str", ss = "con", st = "dex"' in line


def test_builder_two_token_row_emits_sp_ss_only(monkeypatch, tmp_path):
    out = _builder_env(monkeypatch, tmp_path)
    (tmp_path / "db_scale_prio.txt").write_text("FixtureGolem str>con\n",
                                                encoding="utf-8")
    bc.main()
    line = next(l for l in out.read_text().splitlines() if "FixtureGolem" in l)
    assert ', sp = "str", ss = "con"' in line
    assert ', st = "' not in line        # no tertiary field (beware: 'cost =' contains 'st =')


def test_builder_unmatched_scale_prio_warns(monkeypatch, tmp_path, capsys):
    out = _builder_env(monkeypatch, tmp_path)
    (tmp_path / "db_scale_prio.txt").write_text("NoSuchCreature str>con\n",
                                                encoding="utf-8")
    bc.main()
    captured = capsys.readouterr().out
    assert "WARNING" in captured and "db_scale_prio.txt" in captured
    assert "nosuchcreature" in captured          # names printed lowercased (db_hosts style)