#!/usr/bin/env python3
"""Hermetic generator and pack tests for the enforced curation gate.

The pack fixtures use a fake ``tools/divine.sh`` and temporary repositories.
They never invoke the real Divine, install a pak, or touch the game profile.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import build_variant_stats as B  # noqa: E402


REPO_BLOCK = """new entry "TestPassive"
type "PassiveData"
data "Properties" "OwnerValue"
"""
VANILLA_BLOCK = """new entry "TestPassive"
type "PassiveData"
data "Properties" "VanillaValue"
"""
DUMMY_VANILLA_BLOCK = """new entry "VanillaReferenceOnly"
type "PassiveData"
data "Properties" "Reference"
"""


class BuildVariantStatsGateFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="bg3-build-gate-")
        self.root = Path(self.temp.name)
        (self.root / ".git").mkdir()
        self.rel = "GustavDev/Stats/Generated/Data/Passive.txt"
        source = self.root / self.rel
        source.parent.mkdir(parents=True)
        source.write_text(REPO_BLOCK, encoding="utf-8")
        self.manifest = self.root / "variant-manifest.txt"
        self.manifest.write_text("", encoding="utf-8")

        self.originals = {
            "REPO": B.REPO,
            "MANIFEST": B.MANIFEST,
            "module_folder": B.module_folder,
            "vanilla_map": B.vanilla_map,
            "baseline_map": B.baseline_map,
        }
        B.REPO = self.root
        B.MANIFEST = self.manifest
        B.module_folder = lambda: "TestMod"
        _pre, vanilla_blocks = B.split_blocks(VANILLA_BLOCK)
        vanilla_payload = {
            (block["kind"], block["name"]): block["payload"]
            for block in vanilla_blocks
        }
        B.vanilla_map = lambda rel: vanilla_payload
        B.baseline_map = lambda rel: {}

    def tearDown(self):
        for name, value in self.originals.items():
            setattr(B, name, value)
        self.temp.cleanup()

    def test_default_rejects_unlisted_and_opt_out_is_narrow(self):
        for variant in ("core", "extended", "dev"):
            with self.subTest(variant=variant):
                with self.assertRaisesRegex(SystemExit, "unlisted entry"):
                    B.build(variant, self.root / ("default-" + variant))

        module, report, _warnings, _legacy, _unlisted = B.build(
            "extended", self.root / "review-extended", allow_unlisted=True
        )
        self.assertEqual(module, "TestMod")
        self.assertEqual(report["unlisted_changed_extended"], 1)
        emitted = (
            self.root
            / "review-extended/Public/TestMod/Stats/Generated/Data/Passive.txt"
        )
        self.assertIn("OwnerValue", emitted.read_text(encoding="utf-8"))

        _module, core_report, _warnings, _legacy, _unlisted = B.build(
            "core", self.root / "review-core", allow_unlisted=True
        )
        self.assertEqual(core_report["unlisted_changed_excluded_core"], 1)

    def test_curated_extended_build_passes_default(self):
        self.manifest.write_text(
            f"{self.rel} :: entry TestPassive :: extended\n", encoding="utf-8"
        )
        _module, report, _warnings, _legacy, _unlisted = B.build(
            "extended", self.root / "curated"
        )
        self.assertEqual(report["emitted_listed:extended"], 1)
        emitted = (
            self.root / "curated/Public/TestMod/Stats/Generated/Data/Passive.txt"
        )
        self.assertIn("OwnerValue", emitted.read_text(encoding="utf-8"))

    def test_stale_manifest_fails_even_with_opt_out(self):
        other = "GustavDev/Stats/Generated/Data/Other.txt"
        self.manifest.write_text(
            f"{other} :: entry Other :: extended\n", encoding="utf-8"
        )
        with self.assertRaisesRegex(SystemExit, "stale manifest"):
            B.build(
                "extended",
                self.root / "stale",
                allow_unlisted=True,
            )


class PackGateFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="bg3-pack-gate-")
        self.root = Path(self.temp.name)
        self.tools = self.root / "tools"
        self.tools.mkdir()
        for source in TOOLS.glob("*.py"):
            shutil.copy2(source, self.tools / source.name)
        shutil.copy2(TOOLS / "pack_mod.sh", self.tools / "pack_mod.sh")
        self._install_fake_divine()

        (self.root / ".git").mkdir()
        self.workspace = self.root / "mods/chaos-reinforcements"
        meta = self.workspace / "Mods/ChaosReinforcements/meta.lsx"
        meta.parent.mkdir(parents=True)
        shutil.copy2(
            TOOLS.parent / "mods/chaos-reinforcements/Mods/ChaosReinforcements/meta.lsx",
            meta,
        )
        # v4.4: variant builds hard-require the per-variant runtime stamp target
        # (pack_mod.sh --variant overwrites it in the staged tree; an unstamped
        # pak would fail OPEN to the legacy "dev" default). The fixture workspace
        # must therefore ship Shared/ChaosVariant.lua like the real one does.
        stamp = (self.workspace / "Mods/ChaosReinforcements/ScriptExtender/Lua/Shared"
                 / "ChaosVariant.lua")
        stamp.parent.mkdir(parents=True)
        stamp.write_text('CHAOS_VARIANT = "dev"\n', encoding="utf-8")
        flags = self.root / "variant-review/v3-flags.txt"
        flags.parent.mkdir()
        flags.write_text("# deliberately empty fixture\n", encoding="utf-8")
        (self.workspace / "variant-manifest.txt").write_text("", encoding="utf-8")

        repo_stats = self.root / "GustavDev/Stats/Generated/Data/Passive.txt"
        repo_stats.parent.mkdir(parents=True)
        repo_stats.write_text(REPO_BLOCK, encoding="utf-8")
        # audit_content requires at least one real vanilla stats block.  Keep it
        # under the counterpart path but under a different entry name, so the
        # fixture's TestPassive remains an unlisted owner addition.
        vanilla = (
            self.root
            / "bg3-vanilla-data/Gustav/Public/GustavDev/Stats/Generated/Data/Passive.txt"
        )
        vanilla.parent.mkdir(parents=True)
        vanilla.write_text(DUMMY_VANILLA_BLOCK, encoding="utf-8")

        self.divine_log = self.root / "fake-divine.log"
        self.env = os.environ.copy()
        self.env["FAKE_DIVINE_LOG"] = str(self.divine_log)
        self.env.pop("ALLOW_UNLISTED", None)

    def tearDown(self):
        self.temp.cleanup()

    def _install_fake_divine(self):
        fake = self.tools / "divine.sh"
        fake.write_text(
            """#!/usr/bin/env bash
set -euo pipefail
action=""; source=""; dest=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    -a) action="$2"; shift 2 ;;
    -s) source="$2"; shift 2 ;;
    -d) dest="$2"; shift 2 ;;
    -g) shift 2 ;;
    *) shift ;;
  esac
done
printf '%s | %s | %s\n' "$action" "$source" "$dest" >> "$FAKE_DIVINE_LOG"
case "$action" in
  create-package)
    count=$(find "$source" -type f | wc -l)
    printf '%s\n' "$count" > "$dest.count"
    printf 'fake pak\n' > "$dest"
    ;;
  list-package)
    count=$(cat "$source.count")
    for ((index = 0; index < count; index++)); do
      printf 'fixture-entry-%s\n' "$index"
    done
    ;;
  convert-resource)
    # OBS036: RootTemplates AND Tags masters convert lsx -> lsf at pack time
    printf 'fake lsf\n' > "$dest"
    ;;
  convert-loca)
    printf 'fake loca\n' > "$dest"
    ;;
  *) printf 'unexpected fake Divine action: %s\n' "$action" >&2; exit 2 ;;
esac
""",
            encoding="utf-8",
        )
        fake.chmod(0o755)

    def run_pack(self, *args):
        return subprocess.run(
            [
                "bash",
                str(self.tools / "pack_mod.sh"),
                str(self.workspace),
                *args,
            ],
            cwd=self.root,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=60,
        )

    def test_default_variant_pack_fails_before_divine(self):
        out = self.root / "out-default"
        result = self.run_pack("--variant", "extended", "--out", str(out))
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("curation gate failed", result.stderr)
        self.assertIn("missing required flag row", result.stdout)
        self.assertFalse(self.divine_log.exists(), "fake Divine must not be called")
        self.assertFalse((out / "ChaosReinforcements-Extended.pak").exists())

    def test_allow_unlisted_pack_reaches_fake_divine(self):
        out = self.root / "out-allow"
        result = self.run_pack(
            "--variant",
            "extended",
            "--allow-unlisted",
            "--out",
            str(out),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("create-package", self.divine_log.read_text(encoding="utf-8"))
        self.assertTrue((out / "ChaosReinforcements-Extended.pak").is_file())
        self.assertIn("ALLOW-UNLISTED", result.stdout)
        # v4.4: the variant build must stamp CHAOS_VARIANT into the staged tree
        self.assertIn("variant stamp: CHAOS_VARIANT=extended", result.stdout)

    def test_workspace_only_pack_skips_curation_gate(self):
        out = self.root / "out-workspace"
        result = self.run_pack("--out", str(out))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("create-package", self.divine_log.read_text(encoding="utf-8"))
        self.assertTrue((out / "ChaosReinforcements.pak").is_file())
        self.assertNotIn("curation gate failed", result.stdout + result.stderr)

    def test_workspace_pack_converts_roottemplates_and_tags_lsx(self):
        # OBS036 tag minting: the lsx->lsf conversion glob must cover Tags masters
        # too, or a staged Tags/*.lsx would load as ZERO tag names and runtime
        # SetTag/IsTagged would keep refusing the minted name (binary-.lsf-only).
        rt = self.workspace / "Public/ChaosReinforcements/RootTemplates"
        rt.mkdir(parents=True)
        (rt / "Fixture.lsx").write_text("<save/><!-- fixture -->\n", encoding="utf-8")
        tg = self.workspace / "Public/ChaosReinforcements/Tags"
        tg.mkdir(parents=True)
        tag_file = "7dbec34c-6623-5560-9064-d31f69aeb3e3.lsx"
        (tg / tag_file).write_text("<save/><!-- fixture -->\n", encoding="utf-8")
        out = self.root / "out-tags"
        result = self.run_pack("--out", str(out))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        log = self.divine_log.read_text(encoding="utf-8")
        self.assertIn("convert-resource", log)
        self.assertIn("RootTemplates/Fixture.lsx", log)
        self.assertIn(f"Tags/{tag_file}", log,
                      "Tags/*.lsx masters must be converted to .lsf at pack time")


if __name__ == "__main__":
    unittest.main()
