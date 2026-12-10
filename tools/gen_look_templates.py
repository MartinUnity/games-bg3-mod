#!/usr/bin/env python3
"""Dressed variants for the pool entries whose body cannot compose gear (obs #010/#011, v3.96/v3.97).

The live A/B ladder (obs #011) proved that a creature spawn whose root template rides the generic
`BASE_Bipedal` body resource (`c0807a07-...`) composes NOTHING from an equipment pack - our
CHAOS_EQ_Outfit_* packs and vanilla EQP_Leather/EQP_Robe/EQP_CC_Barbarian all left the vampire
naked. Dressing such a mob works the way vanilla does it: a child root template that carries a
`CharacterVisualResourceID` (clothes baked into the body resource).

Tested donors on a child of BASE_Undead_Vampire (obs #011):
  OK   13f69fca-..  body resource of Vampire_Spawn_Human_Male (a clothed NPC) -> fully clothed.
  BAD  bafff507-..  body resource of Vampire_Spawn_A                         -> a floating head, in
                       three different shapes (inherited / cleared VisualTemplate / under the donor).
  BAD  9101c480-..  Cazador's body                                           -> a bare HEAD only.
  BAD  f70e62b1-..  our human_m melee body                                   -> a TORSO only.
"Same creature family" is not the test - the CVRID has to be a complete character resource that
vanilla dresses an NPC with. Only curated, live-verified donors go in (BAD_DONORS below).

v3.97 - the second run (`!chaos_look` pair spawn, obs #011 #3) reported "a floating head and then a
fully naked vampire", so CVRID-only was not enough either. The labelled ladder (obs #011 #4) settled
it: A (CVRID bafff507, VisualTemplate inherited), B (same body + VisualTemplate cleared) and C (same
again one level under vanilla's Vampire_Spawn_A) ALL rendered a floating head, while D - the SAME
shape (child of the pool template + `VisualTemplate=""`) but the body resource of a vampire NPC that
is clothed in the shipped game (`Vampire_Spawn_Human_Male`, `13f69fca-...`) - rendered a fully
clothed body. So the discriminator is the body resource itself: a CVRID only works if it is a complete
character resource that vanilla actually dresses an NPC with. Clearing `VisualTemplate` neither fixes
nor breaks it. The winner keeps the v3.96 MapKey (`CHAOSDRESSED_Vampire`), so saved spawns of that id
simply get the fixed body.

v3.100 - probe-only entries (no `pool` key): the 12 human stems of CHAOS_DB (the "neutral
traveller" spawns of obs #009) get a labelled ladder WITHOUT joining CHAOS_DRESSED, so an
unproven donor can never reach a live spawn. Note they do not lack a body resource: they inherit
`c0807a07-...`, which is `BASE_Humans_Male`'s OWN resource (`BASE_Bipedal` carries the same id),
which is why they showed half-composed rather than invisible. Decisive test first: run the probe
WITH a pack argument - if LOOK BARE composes the pack, the stem needs no minting at all.

Shape copied from the proven CHAOST override nodes in gen_teams.py: Name / MapKey /
ParentTemplateId / Stats / SpellSet / Type [/ VisualTemplate] / CharacterVisualResourceID - no
children. The parent is the pool entry's OWN template, so physics, race and display name all stay
the monster's; only the body resource (and v3.97 the VisualTemplate) changes.

Outputs:
  mods/.../Public/ChaosReinforcements/RootTemplates/ChaosDressed.lsx  (pack_mod converts to .lsf)
  mods/.../ScriptExtender/Lua/Server/LookTemplates.lua
      CHAOS_DRESSED  original pool id -> the chosen variant (rewrites CHAOS_DB at load, so the
                     engine spawns the dressed body without touching any spawn call site)
      CHAOS_LOOK     what !chaos_look spawns: the bare pool template + every labelled variant

Every CVRID is copied from a vanilla root template, never invented. Verify: ET.parse the .lsx,
then ./tools/pack_mod.sh mods/chaos-reinforcements and confirm the pak lists ChaosDressed.lsf.
"""
import os
import uuid
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.join(REPO, "mods", "chaos-reinforcements")
OUT_TPL = os.path.join(WS, "Public", "ChaosReinforcements", "RootTemplates", "ChaosDressed.lsx")
OUT_LUA = os.path.join(WS, "Mods", "ChaosReinforcements", "ScriptExtender", "Lua", "Server",
                       "LookTemplates.lua")

# FROZEN once spawned (a re-minted MapKey breaks saved spawns - see gen_teams.py). Do not change.
TEMPLATE_NS = uuid.uuid5(uuid.NAMESPACE_URL, "chaos-reinforcements/dressed")

# pool entry id -> the ladder to mint for it. `label` is what the probe shows above the actor's
# head; `short` freezes the MapKey (uuid5 of CHAOSDRESSED_<short>), so keep names for anything a
# save may hold. `pool` names the variant dressPool() puts into CHAOS_DB; LEAVE `pool` OUT to mint
# a probe-only entry (template in the pak, listed by !chaos_look, but NOT in the live pool) - use
# that for donors nobody has eyeballed yet, so an unproven body resource cannot reach a real spawn.
DRESSED = {
    "BASE_Undead_Vampire_d9f878df-5c96-4ab1-87e4-a6c9d655dfae": {
        "nm": "Vampire",                                # label for !chaos_look
        "pool": "DRESSED",
        "variants": [
            {
                "label": "DRESSED",
                "short": "Vampire",                     # MapKey FROZEN since v3.96 (in live use)
                "stats": "Vampire",
                "cvrid": "13f69fca-ea86-3bb8-c416-079eda253230",    # Vampire_Spawn_Human_Male
                "visual": "",                           # cleared: obs #011 #4 = fully clothed
                "note": "proven live obs #011 #4: body resource of a clothed vampire NPC + "
                        "VisualTemplate cleared",
            },
        ],
    },
    # v4.00 - the human stems of the pool (the "neutral traveller" spawns of obs #009, which showed
    # half-composed: fine shirt torso, bare legs, bare feet). These do NOT lack a body resource:
    # they inherit c0807a07-..., which is BASE_Humans_Male's OWN resource (BASE_Bipedal uses the same
    # id). So the open question is whether that base body composes gear at all - run the probe WITH
    # a pack argument (`!chaos_look guard CHAOS_EQ_Outfit_Camp`): if LOOK BARE arrives dressed, the
    # stem needs no minting and only the variants below that beat it matter.
    # No same-stem male donor exists for Guard/Harper (0 templates of that stem carry a CVRID), so
    # every candidate here is a human resource from a neighbouring stem - race and gender match,
    # role matches where a vanilla crowd template for the same job exists.
    "BASE_Humans_26287685-17a9-443d-ab87-9d00f9fa7b3d": {
        "nm": "Commoner",
        "variants": [
            {
                "label": "CROWD",
                "short": "CommonerCrowd",
                "stats": "Human_Commoner",
                "cvrid": "4047c801-a7df-3040-9d96-6e2484ee8f94",    # BASE_Humans_Male_Crowd
                "visual": "",
                "note": "human male crowd body (vanilla street clothes)",
            },
            {
                "label": "RICH",
                "short": "CommonerRich",
                "stats": "Human_Commoner",
                "cvrid": "6efa6e3e-e314-5b8d-1ad1-c73fb7a2e652",    # BASE_Humans_Male_Crowd_Rich_A
                "visual": "",
                "note": "human male rich-citizen crowd body (fine clothes)",
            },
        ],
    },
    "Humans_Male_Guard_Melee_d3b7cade-c52e-47dc-816d-067c00d08f37": {
        "nm": "Guard",
        "variants": [
            {
                "label": "GUARDA",
                "short": "GuardCrowdA",
                "stats": "Human_Melee",
                "cvrid": "d1f4b7e5-4f38-478e-0416-b269639e2184",    # BASE_Humans_Male_Crowd_Guard_A
                "visual": "",
                "note": "vanilla human male GUARD crowd body - same job, same race/gender",
            },
            {
                "label": "CITIZEN",
                "short": "GuardCitizen",
                "stats": "Human_Melee",
                "cvrid": "b447444a-3bde-fcbb-1395-50e2ff889dd1",    # ..._Crowd_Citizen_A_Pattern_A
                "visual": "",
                "note": "human male citizen body (plain clothes, no armour)",
            },
        ],
    },
    "Humans_Male_Harper_Melee_1954daf0-8259-4894-882f-4262611a3a04": {
        "nm": "Harper",
        "variants": [
            {
                "label": "GUILD",
                "short": "HarperGuild",
                "stats": "Human_Melee",
                "cvrid": "2f4005b0-42d4-b4a3-741c-137af0f0fc33",    # Cine_Humans_Male_Guild_Melee_01
                "visual": "",
                "note": "the only male faction human with its own body resource (a cutscene Guild "
                        "double of the same stem family)",
            },
            {
                "label": "PATTERNED",
                "short": "HarperCitizen",
                "stats": "Human_Melee",
                "cvrid": "7b2a4fad-9af4-928c-288e-76e8d01f31c5",    # ..._Crowd_Citizen_A_Patterned
                "visual": "",
                "note": "human male citizen body, patterned variant",
            },
        ],
    },
}

# Curated dead ends (live verdicts): keep so nobody re-tries a body resource that cannot work.
BAD_DONORS = {
    "9101c480-db65-8ab3-0992-e21f8bdb9af7": "Cazador's body on a BASE vampire parent -> bare head only",
    "f70e62b1-4c33-df8a-674d-3533518224bd": "our human_m melee body on a vampire preset -> torso only",
    "bafff507-e818-d88f-5a96-ade975329de7": "Vampire_Spawn_A's body resource -> floating head in all "
                                            "three shapes (obs #011 #4: variants A/B/C)",
}

ATTR = '\t\t\t\t\t\t<attribute id="{}" type="{}" value="{}" />\r\n'
NODE_OPEN = '\t\t\t\t\t<node id="GameObjects">\r\n'
NODE_CLOSE = '\t\t\t\t\t</node>'


def mint(name, parent, spec):
    """One override node: the CHAOST shape proven in gen_teams.py, plus optional VisualTemplate."""
    mapkey = str(uuid.uuid5(TEMPLATE_NS, name))
    attrs = [("Name", "LSString", name),
             ("MapKey", "FixedString", mapkey),
             ("ParentTemplateId", "FixedString", parent),
             ("Stats", "FixedString", spec["stats"]),
             ("SpellSet", "FixedString", "CommonNPCActions"),
             ("Type", "FixedString", "character")]
    if "visual" in spec:            # "" = clear the inherited VisualTemplate (vanilla NPC shape)
        attrs.append(("VisualTemplate", "FixedString", spec["visual"]))
    attrs.append(("CharacterVisualResourceID", "FixedString", spec["cvrid"]))
    node = NODE_OPEN + "".join(ATTR.format(*a) for a in attrs) + NODE_CLOSE
    return node, f"{name}_{mapkey}", mapkey


def main() -> int:
    for entry in DRESSED.values():
        labels = [v["label"] for v in entry["variants"]]
        if entry.get("pool") and entry["pool"] not in labels:
            print(f"FAIL: pool variant '{entry['pool']}' is not in the ladder {labels}")
            return 1
        for var in entry["variants"]:
            if var["cvrid"] in BAD_DONORS:
                print(f"FAIL: variant {var['label']} uses a known-bad donor: "
                      f"{BAD_DONORS[var['cvrid']]}")
                return 1

    nodes, lua = [], ["-- Auto-generated by tools/gen_look_templates.py - dressed variants for the",
                      "-- pool entries whose body cannot compose gear (obs #010/#011).",
                      "-- CHAOS_DRESSED rewrites CHAOS_DB ids at load; CHAOS_LOOK feeds !chaos_look.",
                      "CHAOS_DRESSED = {"]
    pairs = []
    for pool_id, entry in sorted(DRESSED.items()):
        pool_parent = pool_id.split("_")[-1]            # the MapKey tail of the pool id
        chosen, variants = None, []
        for var in entry["variants"]:
            name = f"CHAOSDRESSED_{var['short']}"
            node, dressed_id, _ = mint(name, var.get("parent", pool_parent), var)
            nodes.append(node)
            if var["label"] == entry.get("pool"):
                chosen = dressed_id
                lua.append(f'  ["{pool_id}"] = "{dressed_id}",')
            variants.append((var["label"], dressed_id, var["cvrid"],
                             'cleared' if "visual" in var else "inherited", var["note"]))
        pairs.append((entry["nm"], pool_id, chosen, variants))

    lua.append("}")
    lua.append("CHAOS_LOOK = {")
    for i, (short, base_id, chosen, variants) in enumerate(pairs, 1):
        lua.append(f'  {{ idx = {i}, nm = "{short}", base = "{base_id}", '
                   f'dressed = "{chosen or ""}",')
        lua.append("    variants = {")
        for label, dressed_id, cvrid, vis, note in variants:
            lua.append(f'      {{ label = "{label}", id = "{dressed_id}", cvrid = "{cvrid}", '
                       f'visual = "{vis}", note = "{note}" }},')
        lua.append("    } },")
    lua.append("}")

    os.makedirs(os.path.dirname(OUT_TPL), exist_ok=True)
    lsx = ('<?xml version="1.0" encoding="UTF-8"?>\r\n<save>\r\n\t<version major="4" minor="0" '
           'revision="9" build="0" />\r\n\t<region id="Templates">\r\n\t\t<node id="Templates">\r\n'
           '\t\t\t<children>\r\n' + "\r\n".join(nodes) +
           '\r\n\t\t\t</children>\r\n\t\t</node>\r\n\t</region>\r\n</save>\r\n')
    open(OUT_TPL, "w", encoding="utf-8", newline="").write(lsx)
    ET.parse(OUT_TPL)   # a malformed .lsx ships as ZERO templates - fail here instead

    os.makedirs(os.path.dirname(OUT_LUA), exist_ok=True)
    open(OUT_LUA, "w", encoding="utf-8").write("\n".join(lua) + "\n")

    print(f"{sum(len(e['variants']) for e in DRESSED.values())} dressed template(s) "
          f"for {len(DRESSED)} pool entry(ies) -> {os.path.relpath(OUT_TPL, REPO)}")
    for pool_id, entry in sorted(DRESSED.items()):
        print(f"  {pool_id}")
        for var in entry["variants"]:
            mark = "  <- in the pool" if var["label"] == entry.get("pool") else ""
            if not mark and not entry.get("pool"):
                mark = "  (probe only)"
            print(f"      {var['label']} CHAOSDRESSED_{var['short']}"
                  f"_{uuid.uuid5(TEMPLATE_NS, 'CHAOSDRESSED_' + var['short'])}{mark}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
