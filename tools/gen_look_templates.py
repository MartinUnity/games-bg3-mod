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
which is why they showed half-composed rather than invisible.

v3.101 - obs #012 verdicts: on these human stems `BARE + pack` stayed NAKED too, so garment packs
compose nothing here either and minting is required; and EVERY minted body arrived clothed -
CROWD (street clothes), RICH (finer clothes), GUARDA (clothes + armour), CITIZEN/PATTERNED (clothes),
GUILD (clothes + armour). Six CVRIDs are now PROVEN on a human-male parent, which is what makes the
remaining 9 human stems promotable without a probe each (same race, same gender, same body).
v3.102 promoted the last one (`!chaos_look stonecursed` -> GUARDA armoured / CROWD civilian; armour
for an Oathbound), so all 12 human stems plus the vampire are live = 13 CHAOS_DRESSED rewrites.
Promotion changes only the template id the
pool path spawns: each dressed node carries the pool entry's OWN vanilla stats
(`Human_Commoner`/`Human_Melee`/`Human_Ranger`), and the CHAOST class templates are keyed off their
own names, not off these ids, so no stats or behaviour shift. Dressed spawns keep the default
face-in-shadow portrait because none of these vanilla donors carries a `Portrait` attribute either -
there is nothing to copy.

Shape copied from the proven CHAOST override nodes in gen_teams.py: Name / MapKey /
ParentTemplateId / Stats / SpellSet / Type [/ VisualTemplate] [/ Equipment] /
CharacterVisualResourceID - no children. The parent is the pool entry's OWN template, so physics,
race and display name all stay the monster's; only the body resource, VisualTemplate and (for the
obs028 probe) spawn-time Equipment change. Probe-only entries have no `pool` key and never join a
live spawn table.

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

# OBS036 Option A: dressed spawn templates carry the minted CHAOS_Spawn tag too
# (single source of truth: tools/gen_spawn_tag.py; script-dir import).
from gen_spawn_tag import tag_block_lines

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
    # obs028 (2026-12-29) - ONE CHAOST template, probe-only. Post-spawn pack gives equipped
    # slots but did not recompose this body, so test the two template-side routes instead:
    # spawn-time Equipment on the SAME body, and the refugee parent's candidate CVRID. No
    # `pool` key: nothing here rewrites CHAOS_DB, CHAOS_TEAMS, EquipMob timing or AC behavior.
    "CHAOST_fighter_dual_L8_halfling_m_7c8aaae0-2ebd-5096-9029-8010a34b7522": {
        "nm": "Halfling Team",
        "variants": [
            {
                "label": "EQ-UNDERWEAR",
                "short": "HalflingTeamEqUnderwear",
                "stats": "CHAOST_fighter_dual_L8",
                "cvrid": "e682cca7-3c57-475a-66a2-e7e4d1726afe",  # frozen pre-obs056 Guard body control
                "equipment": "EQ_Underwear_Halflings",
                "note": "obs028 probe only: same CHAOST body/stats + spawn-time underwear Equipment",
            },
            {
                "label": "PARENT-BODY",
                "short": "HalflingTeamParentBody",
                "stats": "CHAOST_fighter_dual_L8",
                "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",  # BASE_Halflings_Male_Crowd_Refugee_A
                "note": "obs028 probe only: refugee parent CVRID candidate from the historical unpack; eye test required",
            },
        ],
    },
    # obs029 follow-up (owner selected more probes before promotion): eight filtered ladders,
    # seventeen probe-only variants. Role reach, armor composition on the PROVEN complete body,
    # and appearance/gender candidates. No `pool` keys: production CHAOS_DB/CHAOS_TEAMS and
    # RACE_VISUALS stay untouched. Candidate parents/CVRIDs were read from the current vanilla
    # Shared/SharedDev/Gustav root templates on 2026-12-29; every unproven donor needs an eye test.
    "CHAOST_fighter_brute_L8_halfling_m_c83435e8-a800-56ee-838c-6eb096413ad6": {
        "nm": "H2Brute",
        "variants": [
            {"label": "REFUGEE", "short": "H2BruteRefugee", "stats": "CHAOST_fighter_brute_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs029 H2: heavy/melee role control on the proven complete refugee body"},
            {"label": "ROBE", "short": "H2BruteRobe", "stats": "CHAOST_fighter_brute_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e", "equipment": "EQP_Robe",
             "note": "obs029 H2: can spawn-time robe compose on the proven complete body?"},
            {"label": "LIGHT", "short": "H2BruteLight", "stats": "CHAOST_fighter_brute_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e", "equipment": "EQP_Leather",
             "note": "obs029 H2: can spawn-time light armor compose on the proven complete body?"},
            {"label": "MEDIUM", "short": "H2BruteMedium", "stats": "CHAOST_fighter_brute_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e", "equipment": "EQP_ScaleMail",
             "note": "obs029 H2: can spawn-time medium armor compose on the proven complete body?"},
            {"label": "HEAVY", "short": "H2BruteHeavy", "stats": "CHAOST_fighter_brute_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e", "equipment": "EQP_Splint",
             "note": "obs029 H2: can spawn-time heavy armor compose on the proven complete body?"},
        ],
    },
    "CHAOST_barb_brute_L8_halfling_m_9e07c02a-adb4-5c72-ac8f-3621465f59bb": {
        "nm": "H2Barb",
        "variants": [
            {"label": "REFUGEE", "short": "H2BarbRefugee", "stats": "CHAOST_barb_brute_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs029 H2: medium/melee role reach on the proven complete body"},
        ],
    },
    "CHAOST_rogue_L8_halfling_m_0ce98f0b-7ee4-539c-b048-579b6f298e86": {
        "nm": "H2Rogue",
        "variants": [
            {"label": "REFUGEE", "short": "H2RogueRefugee", "stats": "CHAOST_rogue_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs029 H2: light/melee role reach on the proven complete body"},
        ],
    },
    "CHAOST_monk_L8_halfling_m_f1f89f37-83b0-5f65-89ce-60f80d26cde9": {
        "nm": "H2Monk",
        "variants": [
            {"label": "REFUGEE", "short": "H2MonkRefugee", "stats": "CHAOST_monk_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs029 H2: unarmored/melee role reach on the proven complete body"},
        ],
    },
    "CHAOST_ranger_L8_halfling_m_0fab5e35-6135-5734-b468-c369860a3ff2": {
        "nm": "H2Ranger",
        "variants": [
            {"label": "REFUGEE", "short": "H2RangerRefugee", "stats": "CHAOST_ranger_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs029 H2: ranged/medium role reach on the proven complete body"},
        ],
    },
    "CHAOST_wizard_L8_halfling_m_fe3af2e1-a72b-529d-8749-ccf7888379b3": {
        "nm": "H2Wizard",
        "variants": [
            {"label": "REFUGEE", "short": "H2WizardRefugee", "stats": "CHAOST_wizard_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs029 H2: cloth/caster role reach on the proven complete body"},
        ],
    },
    "CHAOST_bard_L8_halfling_m_21d55332-d161-5e0f-a9a1-1aa2ca942f34": {
        "nm": "H2Male",
        "variants": [
            {"label": "REFUGEE", "short": "H2MaleRefugee", "stats": "CHAOST_bard_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs029 H2: same-base control with the proven complete male refugee body"},
            {"label": "M-CIVILIAN", "short": "H2MaleCivilian", "stats": "CHAOST_bard_L8",
             "cvrid": "c202056e-b640-2de7-7a0d-208fa6ff7512",
             "note": "obs029 H2: current vanilla Halflings_Male_Civilian CVRID; appearance unproven"},
            {"label": "M-HARPER", "short": "H2MaleHarper", "stats": "CHAOST_bard_L8",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565",
             "note": "obs029 H2: current vanilla Halflings_Male_Harper_Melee CVRID; outfit/hair unproven"},
            {"label": "M-PATTERN-A", "short": "H2MalePatternA", "stats": "CHAOST_bard_L8",
             "cvrid": "809d492d-a13e-4841-da73-47890fbdcf4c",
             "note": "obs029 H2: current male crowd citizen pattern A CVRID; appearance unproven"},
            {"label": "M-PATTERN-D", "short": "H2MalePatternD", "stats": "CHAOST_bard_L8",
             "cvrid": "2f70975f-7e69-0dab-e6ad-ba056e513de7",
             "note": "obs029 H2: current male crowd citizen pattern D CVRID; appearance unproven"},
        ],
    },
    "CHAOST_cleric_L8_halfling_m_5cf6b0ec-c576-5a29-8885-eb4f5a9a8834": {
        "nm": "H2Female",
        "variants": [
            {"label": "F-REFUGEE", "short": "H2FemaleRefugee", "stats": "CHAOST_cleric_L8",
             "parent": "770d7241-6cd1-47c2-940f-d2066aef4d49",
             "cvrid": "e9363efc-422b-0db2-ef1c-ba9aa20e448a",
             "note": "obs029 H2: female refugee parent + CVRID from current vanilla; eye test required"},
            {"label": "F-CIVILIAN", "short": "H2FemaleCivilian", "stats": "CHAOST_cleric_L8",
             "parent": "0b7e7718-c1f4-4df8-8685-a770fe6e3de1",
             "cvrid": "8d56822f-32da-9857-548d-fa4ffa8054ba",
             "note": "obs029 H2: female civilian parent + CVRID from current vanilla; eye test required"},
            {"label": "F-REFUGEE-CVRID", "short": "H2FemaleCvridRefugee", "stats": "CHAOST_cleric_L8",
             "cvrid": "e9363efc-422b-0db2-ef1c-ba9aa20e448a",
             "note": "obs029 H2 follow-up: CVRID only on the original CHAOST L8 parent; no parent override"},
            {"label": "F-CIVILIAN-CVRID", "short": "H2FemaleCvridCivilian", "stats": "CHAOST_cleric_L8",
             "cvrid": "8d56822f-32da-9857-548d-fa4ffa8054ba",
             "note": "obs029 H2 follow-up: CVRID only on the original CHAOST L8 parent; no parent override"},
            {"label": "F-REFUGEE-ICON", "short": "H2IconFemaleRefugee", "stats": "CHAOST_cleric_L8",
             "look": "H2IconFemale",
             "cvrid": "e9363efc-422b-0db2-ef1c-ba9aa20e448a",
             "icon": "91dc8f67-13fe-10da-6bd4-597675e63cf0-_(Icon_Halfling_Female)",
             "generate_portrait": "Icon_Halfling_Female",
             "note": "obs030-1 Icon-only probe: original CHAOST parent + generic BASE_Halflings_Female portrait donor; eye test required"},
            {"label": "F-CIVILIAN-ICON", "short": "H2IconFemaleCivilian", "stats": "CHAOST_cleric_L8",
             "look": "H2IconFemale",
             "cvrid": "8d56822f-32da-9857-548d-fa4ffa8054ba",
             "icon": "8d56822f-32da-9857-548d-fa4ffa8054ba-_(Icon_Halfling_Female)",
             "generate_portrait": "Icon_Halfling_Female",
             "note": "obs030-1 Icon-only probe: original CHAOST parent + exact Halflings_Female_Civilian portrait donor; eye test required"},
        ],
    },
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
    # v3.100/v3.101 - the human stems of the pool (the "neutral traveller" spawns of obs #009, which
    # showed half-composed: fine shirt torso, bare legs, bare feet). These do NOT lack a body
    # resource: they inherit c0807a07-..., which is BASE_Humans_Male's OWN resource (BASE_Bipedal
    # uses the same id). obs #012 settled the rest: `BARE + pack` stayed NAKED (packs compose
    # nothing here either) and every minted body arrived clothed, so the six CVRIDs below are PROVEN
    # on a human-male parent and every human stem now carries one - no same-stem male donor exists
    # for Guard/Harper/Guild/Zhentarim/Aggressive/StoneCursed (0 templates of that stem carry a
    # CVRID), so each body is a human resource from a neighbouring stem: same race, same gender,
    # and the same job where vanilla happens to have a crowd template for it.
    "BASE_Humans_26287685-17a9-443d-ab87-9d00f9fa7b3d": {
        "nm": "Commoner",
        "pool": "CROWD",                                # proven live obs #012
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
        "pool": "GUARDA",                               # proven live obs #012 (clothes + armour)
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
        "pool": "PATTERNED",                            # proven live obs #012 (clothes)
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
    # The other nine human stems: one PROVEN body each (no probe needed - same race/gender/parent
    # family as the three above), role-appropriate. Pick a different donor only if the owner asks
    # for more street variety.
    "BASE_Humans_Male_Aggressive_e0eaf4bd-1c00-4947-aaa1-b1801fbfadfe": {
        "nm": "Aggressive",
        "pool": "CITIZEN",
        "variants": [
            {
                "label": "CITIZEN",
                "short": "AggressiveCitizen",
                "stats": "Human_Commoner",
                "cvrid": "b447444a-3bde-fcbb-1395-50e2ff889dd1",
                "visual": "",
                "note": "citizen body (plain clothes) - differs from the calm commoner's crowd body",
            },
        ],
    },
    "Humans_Male_Guard_Ranger_d69a8013-83f5-43fc-a2d9-6946016b0d4c": {
        "nm": "Guard Ranger",
        "pool": "GUARDA",
        "variants": [
            {
                "label": "GUARDA",
                "short": "GuardRangerGuardA",
                "stats": "Human_Ranger",
                "cvrid": "d1f4b7e5-4f38-478e-0416-b269639e2184",
                "visual": "",
                "note": "same guard crowd body as Guard Melee (proven obs #012)",
            },
        ],
    },
    "Humans_Male_Guild_Melee_20ad8b35-d285-436b-b0ad-a12cb095270e": {
        "nm": "Guild",
        "pool": "GUILD",
        "variants": [
            {
                "label": "GUILD",
                "short": "GuildMeleeGuild",
                "stats": "Human_Melee",
                "cvrid": "2f4005b0-42d4-b4a3-741c-137af0f0fc33",
                "visual": "",
                "note": "vanilla's own cutscene Guild body - exact faction match (clothes + armour)",
            },
        ],
    },
    "Humans_Male_Harper_Ranger_a196cb6b-eb71-43de-91de-a0181d544ccb": {
        "nm": "Harper Ranger",
        "pool": "PATTERNED",
        "variants": [
            {
                "label": "PATTERNED",
                "short": "HarperRangerCitizen",
                "stats": "Human_Ranger",
                "cvrid": "7b2a4fad-9af4-928c-288e-76e8d01f31c5",
                "visual": "",
                "note": "same citizen body as Harper Melee (proven obs #012)",
            },
        ],
    },
    "Humans_Male_Zhentarim_Melee_58876bb3-f26d-452f-911e-9cc01ebb36df": {
        "nm": "Zhentarim Melee",
        "pool": "CITIZEN",
        "variants": [
            {
                "label": "CITIZEN",
                "short": "ZhentarimMeleeCitizen",
                "stats": "Human_Melee",
                "cvrid": "b447444a-3bde-fcbb-1395-50e2ff889dd1",
                "visual": "",
                "note": "plain clothes: the Zhentarim pose as merchants",
            },
        ],
    },
    "Humans_Male_Zhentarim_Ranger_5c6e3640-6a45-4807-b46e-4f8999c78c8c": {
        "nm": "Zhentarim Ranger",
        "pool": "CROWD",
        "variants": [
            {
                "label": "CROWD",
                "short": "ZhentarimRangerCrowd",
                "stats": "Human_Ranger",
                "cvrid": "4047c801-a7df-3040-9d96-6e2484ee8f94",
                "visual": "",
                "note": "street-clothes crowd body",
            },
        ],
    },
    "Humans_Male_FlamingFist_Melee_e135793f-301a-47a6-9880-c9d766e17df7": {
        "nm": "FlamingFist Melee",
        "pool": "GUARDA",
        "variants": [
            {
                "label": "GUARDA",
                "short": "FlamingFistMeleeGuardA",
                "stats": "Human_Melee",
                "cvrid": "d1f4b7e5-4f38-478e-0416-b269639e2184",
                "visual": "",
                "note": "armour suits the zealots. Untried same-stem donors exist "
                        "(Attacker 9328ba05-.., Defender e4fa651c-..) if the owner wants the "
                        "real FlamingFist livery instead",
            },
        ],
    },
    "Humans_Male_FlamingFist_Ranger_f4d79969-2e36-43b3-a9d4-2b93b47c3a77": {
        "nm": "FlamingFist Ranger",
        "pool": "CITIZEN",
        "variants": [
            {
                "label": "CITIZEN",
                "short": "FlamingFistRangerCitizen",
                "stats": "Human_Ranger",
                "cvrid": "b447444a-3bde-fcbb-1395-50e2ff889dd1",
                "visual": "",
                "note": "plain clothes for the bow variant",
            },
        ],
    },
    # v3.102: promoted on the owner's run (`!chaos_look stonecursed` - GUARDA reads armoured, CROWD
    # reads civilian). Armour wins: an Oathbound statue-curse warrior should not walk around in a
    # shirt. CROWD stays in the ladder as the contrast case.
    "UND_StoneCursed_99e81cea-befa-4e76-865d-31f4e0afc058": {
        "nm": "StoneCursed",
        "pool": "GUARDA",
        "variants": [
            {
                "label": "GUARDA",
                "short": "StoneCursedGuardA",
                "stats": "Human_Melee",
                "cvrid": "d1f4b7e5-4f38-478e-0416-b269639e2184",
                "visual": "",
                "note": "armoured body - fits the Oathbound flavour",
            },
            {
                "label": "CROWD",
                "short": "StoneCursedCrowd",
                "stats": "Human_Melee",
                "cvrid": "4047c801-a7df-3040-9d96-6e2484ee8f94",
                "visual": "",
                "note": "civilian body, for contrast",
            },
        ],
    },
    # obs043 (2026-12-31) - SYSTEMIC clothing probe ladders, owner scope "all 39+".
    # Beta-tester screenshots (docs/disposable-text/screenshots/043-1/) showed pool-mode spawns
    # naked / underwear-only / torso-only; the offline visual-chain audit
    # (build/obs043-visual-audit/) showed the same defect on ~80 pool roots: generic
    # BASE_<Race> equipment-race visuals with Head-only slots + ShowEquipmentVisuals=False
    # (nothing baked, nothing composes), or single-Body-part torso-only bank bodies with no leg
    # art (our CHAOS_EQ_* packs carry no leg entries either). None of these roots has a
    # CHAOS_DRESSED mapping, so they spawn as the raw vanilla root.
    # Round-3 eye test DONE (2026-12-31) and the owner confirmed the winners: every ladder
    # host below now carries a `pool` key (live) and the PROMOTION block at the bottom of
    # DRESSED adds one live entry per remaining affected root (75 more, 89 roots total).
    # The ladders themselves stay as !chaos_look probes (BARE control + every donor candidate,
    # CVRID-only donor swaps + VisualTemplate cleared - the proven obs011/012 shape; no parent
    # override - obs029 level/race confound). Second cycle (owner-decided, NOT yet built):
    # DwarfF (11 roots) + BASE_Dragonborn + BASE_Kobolds ladders.
    # Donor CVRIDs resolved offline from the current-vanilla index (docs/disposable-text/
    # 043-donor-scan*.txt, 043-fullguids.txt); every donor still needs the in-game eye test.
    # Queue-gap families (same defect shape, missed by the audit's equipment-race-visual class
    # filter): HalflingMGuild, HalfElfMDrow, TieflingF (proven live-naked obs031), HumanF host,
    # Gnome/Goblin commoners - included per the systemic scope; drop any family before the dev
    # pak if the owner wants them out.
    "Githyanki_Male_Guard_Ranger_4feb6c99-2f09-4f80-bff1-0833a2fb58ea": {
        "nm": "GithM",
        "pool": "WARRIOR",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "GUARDMELEE", "short": "GithMGuardMelee", "stats": "Githyanki_Ranger",
             "cvrid": "c217f7f3-ea9c-8a64-a658-c840cf351768", "visual": "",
             "note": "obs043: own body of Githyanki_Male_Guard_Melee (8 slots, native EQP_Shortsword_Gith; the gith_m team melee stamp) - armoured guard body"},
            {"label": "WARRIOR", "short": "GithMWarrior", "stats": "Githyanki_Ranger",
             "cvrid": "b1e09345-43ff-f39e-aa5c-47a8500abca6", "visual": "",
             "note": "obs043: Githyanki_Male_Warrior body (8 slots, native EQP_Greatsword_HalfPlate; the gith_m team ranged stamp)"},
            {"label": "GISH", "short": "GithMGish", "stats": "Githyanki_Ranger",
             "cvrid": "24c94e47-503d-577f-9f08-17119ddb9831", "visual": "",
             "note": "obs043: Githyanki_Male_Gish body (cloak, native EQP_Longsword)"},
            {"label": "SPAWNEQP", "short": "GithMSpawnEqp", "stats": "Githyanki_Ranger",
             "cvrid": "f0656351-448d-1421-fde6-ba2e9ade0a7f", "equipment": "EQP_Leather",
             "note": "obs043 diagnostic: same naked BASE_Githyanki_Male body + spawn-time EQP_Leather - can spawn-time composition clothe a naked base body at all? (no-EquipMob control; !chaos_look bypasses EquipMob)"},
        ],
    },
    "Githyanki_Female_Guard_Ranger_dc2edbd2-e404-43bf-8279-6d42ecc727e0": {
        "nm": "GithF",
        "pool": "GISH",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "GUARDMELEE", "short": "GithFGuardMelee", "stats": "Githyanki_Ranger",
             "cvrid": "bd657508-6f0c-a48a-7619-4f50ac086a28", "visual": "",
             "note": "obs043: own body of Githyanki_Female_Guard_Melee (8 slots, native EQP_Shortsword_Gith)"},
            {"label": "WARRIOR", "short": "GithFWarrior", "stats": "Githyanki_Ranger",
             "cvrid": "3b0c8b0a-8f5f-47de-a4fd-f61bef9e39c3", "visual": "",
             "note": "obs043: Githyanki_Female_Warrior body (7 slots, native EQP_Greatsword_HalfPlate)"},
            {"label": "GISH", "short": "GithFGish", "stats": "Githyanki_Ranger",
             "cvrid": "56a1a028-ee25-136d-be76-2687fe5a3e46", "visual": "",
             "note": "obs043: Githyanki_Female_Gish body (cloak, native EQP_Longsword)"},
        ],
    },
    "Halflings_Female_Guard_Melee_1884c536-0594-4747-90be-ba16a20cbc9b": {
        "nm": "HalflingF",
        "pool": "FEMCIV",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "CIVILIAN", "short": "HalflingFCivilian", "stats": "Halfling_Melee",
             "cvrid": "8d56822f-32da-9857-548d-fa4ffa8054ba", "visual": "",
             "note": "proven live obs030: female civilian outfit with trousers/boots on the CHAOST parent"},
            {"label": "REFUGEE", "short": "HalflingFRefugee", "stats": "Halfling_Melee",
             "cvrid": "e9363efc-422b-0db2-ef1c-ba9aa20e448a", "visual": "",
             "note": "proven live obs030 hooded outfit; the one bare thigh/knee is vanilla donor art fidelity (obs030-3)"},
            {"label": "FEMCIV", "short": "HalflingFFemCiv", "stats": "Halfling_Melee",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 new candidate: BASE_Halflings_Female_Civilian body (6 slots incl Hair+Underwear)"},
        ],
    },
    "Halflings_Male_Guild_Melee_00eb30d7-79cd-46fc-bcf7-265347630efc": {
        "nm": "HalflingMGuild",
        "pool": "HARPER",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "REFUGEE", "short": "HalflingMGuildRefugee", "stats": "Halfling_Melee",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e", "visual": "",
             "note": "proven live obs029: fully-clothed male refugee body"},
            {"label": "CIVILIAN", "short": "HalflingMGuildCivilian", "stats": "Halfling_Melee",
             "cvrid": "c202056e-b640-2de7-7a0d-208fa6ff7512", "visual": "",
             "note": "proven live obs029-4: one of the four complete distinct male outfits"},
            {"label": "HARPER", "short": "HalflingMGuildHarper", "stats": "Halfling_Melee",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "proven live obs029-4: male harper body"},
        ],
    },
    "HalfElves_Male_High_Guard_Melee_a5f66d31-82d5-4bb2-910b-f197a4a612e0": {
        "nm": "HalfElfM",
        "pool": "CITYWATCH",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "HIGHCIV", "short": "HalfElfMHighCiv", "stats": "HalfElf_Melee",
             "cvrid": "5d094902-ff41-cbb8-6811-007b715719a7", "visual": "",
             "note": "obs043: HalfElves_Male_High_Civilian body (5 slots, 2 Body parts)"},
            {"label": "WOODCIV", "short": "HalfElfMWoodCiv", "stats": "HalfElf_Melee",
             "cvrid": "cc9f4cfa-2a0c-2c0f-14fc-c9d156a42c47", "visual": "",
             "note": "obs043: HalfElves_Male_Wood_Civilian body (5 slots, 2 Body parts)"},
            {"label": "CITYWATCH", "short": "HalfElfMCityWatch", "stats": "HalfElf_Melee",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043: QUEST_END_HalfElves_Male_CityWatch_Melee body (7 slots incl Headwear+Gloves, native EQP_END_CityWatch_Melee; story root like the vampire donors)"},
            {"label": "SPAWNEQP", "short": "HalfElfMSpawnEqp", "stats": "HalfElf_Melee",
             "cvrid": "eaf54c93-b352-2b0d-4826-a8612b89b277", "equipment": "EQP_Leather",
             "note": "obs043 diagnostic: the root's OWN torso-only body + spawn-time EQP_Leather - can spawn-time composition add the missing legs on a bank body? (no-EquipMob control, obs031-4)"},
        ],
    },
    "HalfElves_Male_Drow_Guard_Melee_88e00187-94ae-45aa-9ced-8cdfa3a8bb8a": {
        "nm": "HalfElfMDrow",
        "pool": "CITYWATCH",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "HIGHCIV", "short": "HalfElfMDrowHighCiv", "stats": "HalfElf_Melee",
             "cvrid": "5d094902-ff41-cbb8-6811-007b715719a7", "visual": "",
             "note": "obs043: NO same-subrace male drow donor exists offline (all HalfElves_Male_Drow* share the thin e5b5fa7e body) - high-elf civilian body on a drow root, subrace mismatch; owner verdict needed"},
            {"label": "CITYWATCH", "short": "HalfElfMDrowCityWatch", "stats": "HalfElf_Melee",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043: city-watch body on a drow root - subrace mismatch candidate"},
        ],
    },
    "Dwarves_Male_Hill_Guard_Melee_056c36f8-eaa6-4d85-926a-41ca66dde1b8": {
        "nm": "DwarfM",
        "pool": "DEFENDER",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "DEFENDER", "short": "DwarfMDefender", "stats": "Dwarf_Melee",
             "cvrid": "7fa5eaf2-f2cf-8ab2-0ab1-4fa73d8fb67f", "visual": "",
             "note": "obs043: Dwarves_Male_Hill_FlamingFist_Melee_Defender body (8 slots, native EQP_Spear_Chainmail_Shield; in-pool sibling with a complete own body)"},
            {"label": "RANGERB", "short": "DwarfMRangerB", "stats": "Dwarf_Melee",
             "cvrid": "fb4ef2bf-0900-14be-3043-71939d113723", "visual": "",
             "note": "obs043: Dwarves_Male_Hill_FlamingFist_Ranger_B body (9 slots, native EQP_HeavyCrossbow_Leather; in-pool sibling)"},
            {"label": "CIVILIAN", "short": "DwarfMCivilian", "stats": "Dwarf_Melee",
             "cvrid": "fa819f8b-5e46-e292-c1cb-4acabc5353b2", "visual": "",
             "note": "obs043: BASE_Dwarves_Male_Hill_Civilian body (6 slots)"},
        ],
    },
    # obs043 cycle 2 (2026-12-31, owner: do the 3 parked groups as well). Eye test DONE
    # (screenshots/043-4/, log 043-2-investigate-clothing-round-3.log): all 11 donors render
    # complete clothed/geared bodies, portraits on everyone incl. BARE. Owner-confirmed winners
    # 2026-12-31: DwarfF Melee->DEFENDER / Ranger->RANGERB / Caster->CASTERB; Dragonborn ->
    # CHAINMAIL-M; Kobold -> MELEE. Donors CVRID-verified complete (Body slot present) against
    # the vanilla index (scan: docs/disposable-text/043-cycle2-donor-scan.txt). All three target
    # chains carry REAL portrait icons (BASE_Dwarves_Female Icon_Dwarf_Female, BASE_Dragonborn
    # Icon_Dragonborn_Male, BASE_Kobolds Icon_Kobold), so no Portrait_Unknown follow-up.
    "Dwarves_Female_Hill_Guard_Melee_5a03ee6c-fc5e-46b9-90c4-63021fce1420": {
        "nm": "DwarfF",
        "pool": "DEFENDER",  # obs043 cycle2 promoted (owner-confirmed, eye test 2026-12-31)
        "variants": [
            {"label": "DEFENDER", "short": "DwarfFDefender", "stats": "Dwarf_Melee",
             "cvrid": "5470ebb9-b1ab-1b6d-bbef-e0f2951f124c", "visual": "",
             "note": "obs043 cycle2: Dwarves_Female_Hill_FlamingFist_Melee_Defender body (female analog of the proven DwarfM DEFENDER winner; in-pool sibling, native EQP_Spear_Chainmail_Shield_HelmetMetal_Fist)"},
            {"label": "RANGERB", "short": "DwarfFRangerB", "stats": "Dwarf_Melee",
             "cvrid": "f29cc99a-458b-a862-21b8-9d46b095d185", "visual": "",
             "note": "obs043 cycle2: Dwarves_Female_Hill_FlamingFist_Ranger_B body (female analog of the proven DwarfM RANGERB winner; in-pool sibling, native EQP_HeavyCrossbow_Leather)"},
            {"label": "CIVILIAN", "short": "DwarfFCivilian", "stats": "Dwarf_Melee",
             "cvrid": "8cc9e7d9-781e-e573-5813-97b44828f8e1", "visual": "",
             "note": "obs043 cycle2: BASE_Dwarves_Female_Hill_Civilian body (female analog of the proven DwarfM CIVILIAN winner)"},
            {"label": "CASTERB", "short": "DwarfFCasterB", "stats": "Dwarf_Melee",
             "cvrid": "cc8c1fda-ba55-a65e-bdea-7252e6f66661", "visual": "",
             "note": "obs043 cycle2: Dwarves_Female_Hill_FlamingFist_Caster_B robe body (native EQP_Staff_Robe) - caster-role option beyond CIVILIAN"},
        ],
    },
    # obs043 cycle2 promotion - the 10 remaining DwarfF roots (host = Guard_Melee above).
    # Owner-confirmed role mapping 2026-12-31: Melee->DEFENDER, Ranger->RANGERB, Caster->CASTERB.
    # Each entry carries the root's OWN stats; one minted winner variant per root.
    "Dwarves_Female_Hill_FlamingFist_Melee_26102b03-9e5c-400d-8174-1af60192ad31": {
        "nm": "DwarfFFlamingFistMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "DwarfFFlamingFistMeleeDefender", "stats": "Dwarf_Melee",
             "cvrid": "5470ebb9-b1ab-1b6d-bbef-e0f2951f124c", "visual": "",
             "note": "obs043 cycle2 promotion (owner-confirmed DwarfF melee winner): FlamingFist_Melee_Defender body (eye-tested cycle 2, clean)"},
        ],
    },
    "Dwarves_Female_Hill_Guard_Caster_23638530-bd4d-4b3a-b8ff-8094c4ad4f9b": {
        "nm": "DwarfFGuardCaster",
        "pool": "CASTERB",
        "variants": [
            {"label": "CASTERB", "short": "DwarfFGuardCasterCasterB", "stats": "Dwarf_Caster",
             "cvrid": "cc8c1fda-ba55-a65e-bdea-7252e6f66661", "visual": "",
             "note": "obs043 cycle2 promotion (owner-confirmed DwarfF caster winner): FlamingFist_Caster_B robe body (eye-tested cycle 2, clean)"},
        ],
    },
    "Dwarves_Female_Hill_Guard_Ranger_d7c250e0-95d1-456b-94a5-b641b719fd09": {
        "nm": "DwarfFGuardRanger",
        "pool": "RANGERB",
        "variants": [
            {"label": "RANGERB", "short": "DwarfFGuardRangerRangerB", "stats": "Dwarf_Ranger",
             "cvrid": "f29cc99a-458b-a862-21b8-9d46b095d185", "visual": "",
             "note": "obs043 cycle2 promotion (owner-confirmed DwarfF ranger winner): FlamingFist_Ranger_B body (eye-tested cycle 2, clean)"},
        ],
    },
    "Dwarves_Female_Hill_Guild_Melee_aeae5751-315a-492c-af02-f89e91479978": {
        "nm": "DwarfFGuildMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "DwarfFGuildMeleeDefender", "stats": "Dwarf_Melee",
             "cvrid": "5470ebb9-b1ab-1b6d-bbef-e0f2951f124c", "visual": "",
             "note": "obs043 cycle2 promotion (owner-confirmed DwarfF melee winner): FlamingFist_Melee_Defender body (eye-tested cycle 2, clean)"},
        ],
    },
    "Dwarves_Female_Hill_Harper_Caster_423a17fc-75e9-4a50-8967-cad670f6d6e8": {
        "nm": "DwarfFHarperCaster",
        "pool": "CASTERB",
        "variants": [
            {"label": "CASTERB", "short": "DwarfFHarperCasterCasterB", "stats": "Dwarf_Caster",
             "cvrid": "cc8c1fda-ba55-a65e-bdea-7252e6f66661", "visual": "",
             "note": "obs043 cycle2 promotion (owner-confirmed DwarfF caster winner): FlamingFist_Caster_B robe body (eye-tested cycle 2, clean)"},
        ],
    },
    "Dwarves_Female_Hill_Harper_Melee_2e5a928b-e6a6-43be-aecc-c59dc1202d2f": {
        "nm": "DwarfFHarperMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "DwarfFHarperMeleeDefender", "stats": "Dwarf_Melee",
             "cvrid": "5470ebb9-b1ab-1b6d-bbef-e0f2951f124c", "visual": "",
             "note": "obs043 cycle2 promotion (owner-confirmed DwarfF melee winner): FlamingFist_Melee_Defender body (eye-tested cycle 2, clean)"},
        ],
    },
    "Dwarves_Female_Hill_Harper_Ranger_dc2909fb-1335-4b89-9042-b3a4aa5aa05a": {
        "nm": "DwarfFHarperRanger",
        "pool": "RANGERB",
        "variants": [
            {"label": "RANGERB", "short": "DwarfFHarperRangerRangerB", "stats": "Dwarf_Ranger",
             "cvrid": "f29cc99a-458b-a862-21b8-9d46b095d185", "visual": "",
             "note": "obs043 cycle2 promotion (owner-confirmed DwarfF ranger winner): FlamingFist_Ranger_B body (eye-tested cycle 2, clean)"},
        ],
    },
    "Dwarves_Female_Hill_Zhentarim_Caster_ae65a281-41f2-4111-bf06-aef2afa4f8e6": {
        "nm": "DwarfFZhentarimCaster",
        "pool": "CASTERB",
        "variants": [
            {"label": "CASTERB", "short": "DwarfFZhentarimCasterCasterB", "stats": "Dwarf_Caster",
             "cvrid": "cc8c1fda-ba55-a65e-bdea-7252e6f66661", "visual": "",
             "note": "obs043 cycle2 promotion (owner-confirmed DwarfF caster winner): FlamingFist_Caster_B robe body (eye-tested cycle 2, clean)"},
        ],
    },
    "Dwarves_Female_Hill_Zhentarim_Melee_4d6586ad-7bf3-4170-add4-2025044ffd8f": {
        "nm": "DwarfFZhentarimMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "DwarfFZhentarimMeleeDefender", "stats": "Dwarf_Melee",
             "cvrid": "5470ebb9-b1ab-1b6d-bbef-e0f2951f124c", "visual": "",
             "note": "obs043 cycle2 promotion (owner-confirmed DwarfF melee winner): FlamingFist_Melee_Defender body (eye-tested cycle 2, clean)"},
        ],
    },
    "Dwarves_Female_Hill_Zhentarim_Ranger_467c88c9-d38a-4781-be2c-d4e69e405546": {
        "nm": "DwarfFZhentarimRanger",
        "pool": "RANGERB",
        "variants": [
            {"label": "RANGERB", "short": "DwarfFZhentarimRangerRangerB", "stats": "Dwarf_Ranger",
             "cvrid": "f29cc99a-458b-a862-21b8-9d46b095d185", "visual": "",
             "note": "obs043 cycle2 promotion (owner-confirmed DwarfF ranger winner): FlamingFist_Ranger_B body (eye-tested cycle 2, clean)"},
        ],
    },
    "BASE_Dragonborn_58e12bc7-bdbd-4734-b47d-0ebd01b1f6cf": {
        "nm": "Dragonborn",
        "pool": "CHAINMAIL-M",  # obs043 cycle2 promoted (owner-confirmed, eye test 2026-12-31)
        "variants": [
            {"label": "CIVILIAN-M", "short": "DragonbornCivilianM", "stats": "Dragonborn_Melee",
             "cvrid": "14c28eb2-aa97-bdfe-fdc1-305182f68d53", "visual": "",
             "note": "obs043 cycle2: Dragonborn_Male_Civilian body (complete resource, DragonbornTop clothing baked in)"},
            {"label": "CHAINMAIL-M", "short": "DragonbornChainmailM", "stats": "Dragonborn_Melee",
             "cvrid": "69ef2157-e33c-98da-5794-a3db2bc745e9", "visual": "",
             "note": "obs043 cycle2: Cine_Test_Dragonborn_Male_Chainmail body (armored melee look)"},
            {"label": "PLATE-M", "short": "DragonbornPlateM", "stats": "Dragonborn_Melee",
             "cvrid": "33c9f76c-247f-0b29-e6f2-afaab217fb1a", "visual": "",
             "note": "obs043 cycle2: Cine_Test_Dragonborn_Male_Plate body (heavy armor look; donor root native EQP_Club_Plate)"},
            {"label": "CIVILIAN-F", "short": "DragonbornCivilianF", "stats": "Dragonborn_Melee",
             "cvrid": "8dfdaea0-b7a8-2d48-f687-09c2eb5ac8e7", "visual": "",
             "note": "obs043 cycle2: Dragonborn_Brass_Female_Civilian body (female option; brass scales)"},
        ],
    },
    "BASE_Kobolds_cfd89ae1-16dc-4bb9-b9cf-451fb224084d": {
        "nm": "Kobold",
        "pool": "MELEE",  # obs043 cycle2 promoted (owner-confirmed, eye test 2026-12-31)
        "variants": [
            {"label": "MELEE", "short": "KoboldMelee", "stats": "Kobold",
             "cvrid": "ee9ba200-9d3d-890a-ae00-e62bb9e80974", "visual": "",
             "note": "obs043 cycle2: Kobolds_Melee body (vanilla direct child of BASE_Kobolds, native EQP_Dagger)"},
            {"label": "RANGER", "short": "KoboldRanger", "stats": "Kobold",
             "cvrid": "56f87258-6053-6818-d4f5-64cf701eded3", "visual": "",
             "note": "obs043 cycle2: Kobolds_Ranger body (vanilla direct child of BASE_Kobolds)"},
            {"label": "INVENTOR", "short": "KoboldInventor", "stats": "Kobold",
             "cvrid": "00c4641c-574f-3514-226d-ff47b2eb422e", "visual": "",
             "note": "obs043 cycle2: Kobolds_Inventor body (vanilla direct child of BASE_Kobolds, native EQP_Dagger)"},
        ],
    },
    "Humans_Female_Zhentarim_Ranger_7201328a-c191-4347-a00e-b909ca32e270": {
        "nm": "HumanF",
        "pool": "RANGERB",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "DEFENDER", "short": "HumanFDefender", "stats": "Human_Ranger",
             "cvrid": "3d78a458-34aa-9815-7dc5-9b792aff2bd0", "visual": "",
             "note": "obs043: Humans_Female_FlamingFist_Melee_Defender body (7 slots, native EQP_Spear_Chainmail_Shield; in-pool sibling)"},
            {"label": "RANGERB", "short": "HumanFRangerB", "stats": "Human_Ranger",
             "cvrid": "3d114dfe-a60b-131d-15fc-702da2ad7cfe", "visual": "",
             "note": "obs043: Humans_Female_FlamingFist_Ranger_B body (7 slots, native EQP_HeavyCrossbow_Leather; in-pool sibling)"},
            {"label": "GUILD", "short": "HumanFGuild", "stats": "Human_Ranger",
             "cvrid": "19b3b125-b450-15e6-20f0-11830c150741", "visual": "",
             "note": "obs043: Cine_Humans_Female_Guild_Melee_01 body - female analog of the proven male GUILD donor 2f4005b0"},
            {"label": "CIVILIAN", "short": "HumanFCivilian", "stats": "Human_Ranger",
             "cvrid": "9bc5bfe0-9df4-f629-54b1-60136772c70b", "visual": "",
             "note": "obs043: Humans_Female_Civilian body (5 slots)"},
        ],
    },
    "Tieflings_Male_Asmodeus_Guard_Melee_80fa035d-5248-45c3-a9c2-1c74749833dc": {
        "nm": "TieflingM",
        "pool": "CIVILIAN",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMCivilian", "stats": "Tiefling_Melee",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "note": "obs043: Tieflings_Male_Asmodeus_Civilian body (7 slots) - same sex + subrace"},
            {"label": "GUARD_F", "short": "TieflingMGuardF", "stats": "Tiefling_Melee",
             "cvrid": "d358b064-1cbe-0dad-c25c-41dad491d782", "visual": "",
             "note": "proven live obs015: the female Asmodeus Guard_Ranger body already stamped on male tiefling TEAMS (owner-accepted female silhouette)"},
            {"label": "CINEGEN", "short": "TieflingMCineGen", "stats": "Tiefling_Melee",
             "cvrid": "b8888288-bf11-fafe-26dd-9e1fdc81a740", "visual": "",
             "note": "obs043: CINE_Tieflings_Male_Generic_01 body (7 slots)"},
        ],
    },
    "Tieflings_Female_Asmodeus_Zhentarim_Ranger_2032e492-461b-43c0-843f-af46edb3b76b": {
        "nm": "TieflingF",
        "pool": "CIVILIAN",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "GUARD_RANGER", "short": "TieflingFGuardRanger", "stats": "Tiefling_Ranger",
             "cvrid": "d358b064-1cbe-0dad-c25c-41dad491d782", "visual": "",
             "note": "proven live obs015: Tieflings_Female_Asmodeus_Guard_Ranger own body (in-pool sibling, native EQP_Longbow_Leather); host root is the obs031-proven naked 0d301a8e body"},
            {"label": "CIVILIAN", "short": "TieflingFCivilian", "stats": "Tiefling_Ranger",
             "cvrid": "c6077438-66ea-0737-36f6-b9f3e1f39382", "visual": "",
             "note": "obs043: Tieflings_Female_Asmodeus_Civilian body (8 slots)"},
            {"label": "CINEGEN", "short": "TieflingFCineGen", "stats": "Tiefling_Ranger",
             "cvrid": "aabe0a8c-22cf-ebcf-0f58-0d680ee946c1", "visual": "",
             "note": "obs043: CINE_Tieflings_Female_Generic_02 body (7 slots)"},
        ],
    },
    "BASE_Elves_0bbd332f-747c-406c-b397-d2f607a49900": {
        "nm": "ElfMCommoner",
        "pool": "CINEGEN",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "CITYWATCH", "short": "ElfMCityWatch", "stats": "Elf_Commoner",
             "cvrid": "b4ef121e-94f2-7e6f-4b4b-b840dff92082", "visual": "",
             "note": "obs043: QUEST_END_Elves_Male_CityWatch_Melee body (7 slots, native EQP_END_CityWatch_Melee)"},
            {"label": "PRIEST", "short": "ElfMPriest", "stats": "Elf_Commoner",
             "cvrid": "8ab33c48-832e-8a14-382b-3b152354526c", "visual": "",
             "note": "obs043: CINE_EPI_BrainBattle_Priest_Elves_Male_High_02 body (7 slots, robes)"},
            {"label": "CINEGEN", "short": "ElfMCineGen", "stats": "Elf_Commoner",
             "cvrid": "29287e7e-9e11-ccef-57af-dd9b189cb6f0", "visual": "",
             "icon": "7d4dc54b-d531-312b-fbb2-0ff3efadad95-_(Icon_Elf_Male)",
             "generate_portrait": "Icon_Elf_Male",
             "note": "obs043: CINE_Elves_Male_Generic_01 body (6 slots); portrait Icon+GeneratePortrait added (obs043 follow-up 2026-12-31: root chain inherits Portrait_Unknown = shadowed face; key from CINE_Elf_Male_Generic_Civilian_A (winner body carrier has Portrait_Unknown))"},
        ],
    },
    "BASE_HalfOrcs_18d1c8fb-dafe-47b6-8001-246a067451f4": {
        "nm": "HalfOrcCommoner",
        "pool": "MELEE_M",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "MELEE_M", "short": "HalfOrcMeleeM", "stats": "HalfOrc_Melee",
             "cvrid": "815f28c9-17ff-5e92-b14b-9c28ca7ad13e", "visual": "",
             "icon": "9ec94019-3f5c-3717-dc7d-92612431de15-_(Icon_HalfOrcs_Male)",
             "generate_portrait": "Icon_HalfOrcs_Male",
             "note": "obs043: HalfOrcs_Male_Melee body (7 slots, native EQP_Warhammer; the halforc_m team stamp, in-pool sibling); portrait Icon+GeneratePortrait added (obs043 follow-up 2026-12-31: root chain inherits Portrait_Unknown = shadowed face; key from HalfOrcs_Male_Guard_Melee)"},
            {"label": "MELEE_F", "short": "HalfOrcMeleeF", "stats": "HalfOrc_Melee",
             "cvrid": "2572d868-df2e-47ae-12d3-f7c159bf0339", "visual": "",
             "note": "obs043: HalfOrcs_Female_Melee body (6 slots) - female-on-male contrast candidate (obs015 precedent)"},
        ],
    },
    "BASE_Gnomes_3906a481-1ea0-40ea-9d7c-404b8ff28218": {
        "nm": "GnomeCommoner",
        "pool": "CIVILIAN",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "CIVILIAN", "short": "GnomeCivilian", "stats": "Gnome_Commoner",
             "cvrid": "edd389a4-24b7-4658-78d3-b3609d3b85a9", "visual": "",
             "icon": "edd389a4-24b7-4658-78d3-b3609d3b85a9-_(Icon_Gnomes_Male)",
             "generate_portrait": "Icon_Gnomes_Male",
             "note": "obs043: Gnomes_Male_Civilian body (4 slots, 2 Body parts); portrait Icon+GeneratePortrait added (obs043 follow-up 2026-12-31: root chain inherits Portrait_Unknown = shadowed face; key from Gnomes_Male_Civilian (winner body))"},
            {"label": "REGCIV", "short": "GnomeRegCiv", "stats": "Gnome_Commoner",
             "cvrid": "01e3feb3-050e-18fe-9d35-ceaf0ef54da7", "visual": "",
             "note": "obs043: BASE_Gnomes_Male_Regular_Civilian body (5 slots)"},
            {"label": "DEEPCIV", "short": "GnomeDeepCiv", "stats": "Gnome_Commoner",
             "cvrid": "d27cb61a-0812-e5bf-1529-65bf4c385f47", "visual": "",
             "note": "obs043: BASE_Gnomes_Male_Deep_Civilian body (5 slots)"},
        ],
    },
    "BASE_Goblins_1a1415cd-0e96-4e9f-961e-480dc29bc008": {
        "nm": "GoblinCommoner",
        "pool": "TIER2",  # obs043 promoted (round-3 eye test)
        "variants": [
            {"label": "GUARD", "short": "GoblinGuard", "stats": "Goblin",
             "cvrid": "fd51396f-20ee-e253-0b8e-9392b4ad5dd3", "visual": "",
             "note": "obs043: Goblins_Male_Guard body (6 slots, native EQP_Goblin_Scimitar; the goblin_m team melee stamp, in-pool sibling)"},
            {"label": "TIER2", "short": "GoblinTier2", "stats": "Goblin",
             "cvrid": "fb5c6d24-df28-3719-abda-c7c3b46c1795", "visual": "",
             "icon": "fb5c6d24-df28-3719-abda-c7c3b46c1795-EQP_Goblin_Greataxe_(Icon_Goblin_Male)",
             "generate_portrait": "Icon_Goblin_Male",
             "note": "obs043: Goblins_Male_Guard_Melee_Tier2 body (7 slots, native EQP_Goblin_Greataxe; in-pool sibling); portrait Icon+GeneratePortrait added (obs043 follow-up 2026-12-31: root chain inherits Portrait_Unknown = shadowed face; key from Goblins_Male_Guard_Melee_Tier2 (winner body))"},
            {"label": "CIVILIAN", "short": "GoblinCivilian", "stats": "Goblin",
             "cvrid": "274b7ebe-4283-d824-7733-b800990abf25", "visual": "",
             "note": "obs043: Goblins_Male_Civilian body (5 slots, native EQP_Goblin_Scimitar)"},
        ],
    },
    # obs043 PROMOTION (2026-12-31, owner-confirmed after the round-3 eye test): one
    # live entry per affected pool root of each eye-tested family (89 roots total; the 14
    # ladder hosts above only gained a `pool` key). Winner per family as eye-tested;
    # DwarfM/HumanF role-matched (Melee->DEFENDER, Ranger->RANGERB, Caster->CIVILIAN,
    # HumanF Guild_*->GUILD). Each minted child carries the root's OWN stats entry
    # (audit CSV stats column, aligns with the CreatureDB inline stats), the winning
    # donor CVRID + VisualTemplate cleared (proven obs011/012 shape), CVRID-only (no
    # parent override - obs029 confound). Native Equipment is inherited and composes on
    # the donor body (HumanF bows, round 3). NOT promoted (owner decisions): DwarfF 11
    # roots + BASE_Dragonborn + BASE_Kobolds (second-cycle ladders), Meazel (L5 story
    # root), Sahuagin/Kuotoa (intended fish-folk anatomy). Root lists:
    # docs/disposable-text/043-promotion-plan-roots.txt.
    "BASE_Githyanki_9ab35976-3555-4ed7-9343-7e52d8facad5": {
        "nm": "GithMCommoner",
        "pool": "WARRIOR",
        "variants": [
            {"label": "WARRIOR", "short": "GithMCommonerWarrior", "stats": "Githyanki_Commoner",
             "cvrid": "b1e09345-43ff-f39e-aa5c-47a8500abca6", "visual": "",
             "icon": "f0656351-448d-1421-fde6-ba2e9ade0a7f-_(Icon_Githyanki_Male)",
             "generate_portrait": "Icon_Githyanki_Male",
             "note": "obs043 promotion (owner-confirmed GithM winner): Githyanki_Male_Warrior plate body (eye-tested round 3, clean front+back); portrait Icon+GeneratePortrait added (obs043 follow-up 2026-12-31: root chain inherits Portrait_Unknown = shadowed face; key from Githyanki_Male_Guard_Ranger)"},
        ],
    },
    "Githyanki_Male_Guard_Caster_49567bbf-6d5c-4685-80ce-cde321572841": {
        "nm": "GithMGuardCaster",
        "pool": "WARRIOR",
        "variants": [
            {"label": "WARRIOR", "short": "GithMGuardCasterWarrior", "stats": "Githyanki_Caster",
             "cvrid": "b1e09345-43ff-f39e-aa5c-47a8500abca6", "visual": "",
             "note": "obs043 promotion (owner-confirmed GithM winner): Githyanki_Male_Warrior plate body (eye-tested round 3, clean front+back)"},
        ],
    },
    "Githyanki_Female_Guard_Caster_1d6890c3-6973-43fe-92ad-4641921c3964": {
        "nm": "GithFGuardCaster",
        "pool": "GISH",
        "variants": [
            {"label": "GISH", "short": "GithFGuardCasterGish", "stats": "Githyanki_Caster",
             "cvrid": "56a1a028-ee25-136d-be76-2687fe5a3e46", "visual": "",
             "note": "obs043 promotion (owner-confirmed GithF winner): Githyanki_Female_Gish armor+coat body (eye-tested round 3, clean)"},
        ],
    },
    "Halflings_Female_FlamingFist_Melee_6414c50c-8f42-4923-9b2f-bf408846b200": {
        "nm": "HalflingFFlamingFistMelee",
        "pool": "FEMCIV",
        "variants": [
            {"label": "FEMCIV", "short": "HalflingFFlamingFistMeleeFemCiv", "stats": "Halfling_Melee",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingF winner): BASE_Halflings_Female_Civilian body (eye-tested round 3, best-looking)"},
        ],
    },
    "Halflings_Female_FlamingFist_Ranger_f4a6f0cb-bafb-4e62-bfc3-15ad328631cd": {
        "nm": "HalflingFFlamingFistRanger",
        "pool": "FEMCIV",
        "variants": [
            {"label": "FEMCIV", "short": "HalflingFFlamingFistRangerFemCiv", "stats": "Halfling_Ranger",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingF winner): BASE_Halflings_Female_Civilian body (eye-tested round 3, best-looking)"},
        ],
    },
    "Halflings_Female_Guard_Caster_c151fed8-8992-424d-b76b-6ba0e2d5bb5d": {
        "nm": "HalflingFGuardCaster",
        "pool": "FEMCIV",
        "variants": [
            {"label": "FEMCIV", "short": "HalflingFGuardCasterFemCiv", "stats": "Halfling_Caster",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingF winner): BASE_Halflings_Female_Civilian body (eye-tested round 3, best-looking)"},
        ],
    },
    "Halflings_Female_Guard_Ranger_8ef7d8bf-fa69-4359-b1b6-502159d6e316": {
        "nm": "HalflingFGuardRanger",
        "pool": "FEMCIV",
        "variants": [
            {"label": "FEMCIV", "short": "HalflingFGuardRangerFemCiv", "stats": "Halfling_Ranger",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingF winner): BASE_Halflings_Female_Civilian body (eye-tested round 3, best-looking)"},
        ],
    },
    "Halflings_Female_Harper_Caster_fad724b7-f51b-4bf4-9c64-4213c965b96b": {
        "nm": "HalflingFHarperCaster",
        "pool": "FEMCIV",
        "variants": [
            {"label": "FEMCIV", "short": "HalflingFHarperCasterFemCiv", "stats": "Halfling_Caster",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingF winner): BASE_Halflings_Female_Civilian body (eye-tested round 3, best-looking)"},
        ],
    },
    "Halflings_Female_Harper_Melee_47f1d80d-8012-49ab-b547-4a453c09aa6c": {
        "nm": "HalflingFHarperMelee",
        "pool": "FEMCIV",
        "variants": [
            {"label": "FEMCIV", "short": "HalflingFHarperMeleeFemCiv", "stats": "Halfling_Melee",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingF winner): BASE_Halflings_Female_Civilian body (eye-tested round 3, best-looking)"},
        ],
    },
    "Halflings_Female_Harper_Ranger_875c0e77-816d-4e1d-b850-d3f1112703ef": {
        "nm": "HalflingFHarperRanger",
        "pool": "FEMCIV",
        "variants": [
            {"label": "FEMCIV", "short": "HalflingFHarperRangerFemCiv", "stats": "Halfling_Ranger",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingF winner): BASE_Halflings_Female_Civilian body (eye-tested round 3, best-looking)"},
        ],
    },
    "Halflings_Female_Zhentarim_Caster_5ad2752b-538c-4cf7-8cd9-45edc6e4cb20": {
        "nm": "HalflingFZhentarimCaster",
        "pool": "FEMCIV",
        "variants": [
            {"label": "FEMCIV", "short": "HalflingFZhentarimCasterFemCiv", "stats": "Halfling_Caster",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingF winner): BASE_Halflings_Female_Civilian body (eye-tested round 3, best-looking)"},
        ],
    },
    "Halflings_Female_Zhentarim_Melee_41efbf4e-d249-4ae0-84ca-986694804d6a": {
        "nm": "HalflingFZhentarimMelee",
        "pool": "FEMCIV",
        "variants": [
            {"label": "FEMCIV", "short": "HalflingFZhentarimMeleeFemCiv", "stats": "Halfling_Melee",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingF winner): BASE_Halflings_Female_Civilian body (eye-tested round 3, best-looking)"},
        ],
    },
    "Halflings_Female_Zhentarim_Ranger_aecefe2c-ee84-49fc-88d0-d77e72359959": {
        "nm": "HalflingFZhentarimRanger",
        "pool": "FEMCIV",
        "variants": [
            {"label": "FEMCIV", "short": "HalflingFZhentarimRangerFemCiv", "stats": "Halfling_Ranger",
             "cvrid": "09b051a1-1a5e-78ca-2131-2aa9883960b5", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingF winner): BASE_Halflings_Female_Civilian body (eye-tested round 3, best-looking)"},
        ],
    },
    "Halflings_Male_FlamingFist_Melee_6b65c27b-7e73-401b-af63-87f9edc28f71": {
        "nm": "HalflingMFlamingFistMelee",
        "pool": "HARPER",
        "variants": [
            {"label": "HARPER", "short": "HalflingMFlamingFistMeleeHarper", "stats": "Halfling_Melee",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingM winner): male harper body, proven live obs029 + eye-tested round 3 (ornate coat)"},
        ],
    },
    "Halflings_Male_Guard_Caster_a693fefc-49e7-42f0-b661-064bb0974527": {
        "nm": "HalflingMGuardCaster",
        "pool": "HARPER",
        "variants": [
            {"label": "HARPER", "short": "HalflingMGuardCasterHarper", "stats": "Halfling_Caster",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingM winner): male harper body, proven live obs029 + eye-tested round 3 (ornate coat)"},
        ],
    },
    "Halflings_Male_Guard_Melee_91a91eee-e4be-49de-aec4-8cf41931b1af": {
        "nm": "HalflingMGuardMelee",
        "pool": "HARPER",
        "variants": [
            {"label": "HARPER", "short": "HalflingMGuardMeleeHarper", "stats": "Halfling_Melee",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingM winner): male harper body, proven live obs029 + eye-tested round 3 (ornate coat)"},
        ],
    },
    "Halflings_Male_Guard_Ranger_3ada6edf-260a-4164-b05c-570d37addc59": {
        "nm": "HalflingMGuardRanger",
        "pool": "HARPER",
        "variants": [
            {"label": "HARPER", "short": "HalflingMGuardRangerHarper", "stats": "Halfling_Ranger",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingM winner): male harper body, proven live obs029 + eye-tested round 3 (ornate coat)"},
        ],
    },
    "Halflings_Male_Guild_Ranger_97ef1168-55a9-473e-a3b5-edc973be0df0": {
        "nm": "HalflingMGuildRanger",
        "pool": "HARPER",
        "variants": [
            {"label": "HARPER", "short": "HalflingMGuildRangerHarper", "stats": "Halfling_Ranger",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingM winner): male harper body, proven live obs029 + eye-tested round 3 (ornate coat)"},
        ],
    },
    "Halflings_Male_Harper_Caster_93d7e3e9-cee1-4314-8403-0f8259ea29ec": {
        "nm": "HalflingMHarperCaster",
        "pool": "HARPER",
        "variants": [
            {"label": "HARPER", "short": "HalflingMHarperCasterHarper", "stats": "Halfling_Caster",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingM winner): male harper body, proven live obs029 + eye-tested round 3 (ornate coat)"},
        ],
    },
    "Halflings_Male_Harper_Ranger_cd569210-c351-4b3b-98d6-a502a8f72047": {
        "nm": "HalflingMHarperRanger",
        "pool": "HARPER",
        "variants": [
            {"label": "HARPER", "short": "HalflingMHarperRangerHarper", "stats": "Halfling_Ranger",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingM winner): male harper body, proven live obs029 + eye-tested round 3 (ornate coat)"},
        ],
    },
    "Halflings_Male_Zhentarim_Caster_cc99709f-fdf5-42cc-9876-c6b33b34e8a4": {
        "nm": "HalflingMZhentarimCaster",
        "pool": "HARPER",
        "variants": [
            {"label": "HARPER", "short": "HalflingMZhentarimCasterHarper", "stats": "Halfling_Caster",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingM winner): male harper body, proven live obs029 + eye-tested round 3 (ornate coat)"},
        ],
    },
    "Halflings_Male_Zhentarim_Melee_94738700-7ec7-40ff-ba45-fc97adc60144": {
        "nm": "HalflingMZhentarimMelee",
        "pool": "HARPER",
        "variants": [
            {"label": "HARPER", "short": "HalflingMZhentarimMeleeHarper", "stats": "Halfling_Melee",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingM winner): male harper body, proven live obs029 + eye-tested round 3 (ornate coat)"},
        ],
    },
    "Halflings_Male_Zhentarim_Ranger_b9bdf7b6-5539-42a0-ba97-a9c870e01252": {
        "nm": "HalflingMZhentarimRanger",
        "pool": "HARPER",
        "variants": [
            {"label": "HARPER", "short": "HalflingMZhentarimRangerHarper", "stats": "Halfling_Ranger",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalflingM winner): male harper body, proven live obs029 + eye-tested round 3 (ornate coat)"},
        ],
    },
    "BASE_HalfElves_2fbd8b06-7c21-4be8-8de7-78d8819a05ba": {
        "nm": "HalfElfMCommoner",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMCommonerCityWatch", "stats": "HalfElf_Commoner",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "icon": "c352110b-1462-c45e-5697-dc244e948a91-EQP_END_CityWatch_Melee_(Icon_HalfElf_Male)",
             "generate_portrait": "Icon_HalfElf_Male",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3); portrait Icon+GeneratePortrait added (obs043 follow-up 2026-12-31: root chain inherits Portrait_Unknown = shadowed face; key from QUEST_END_HalfElves_Male_CityWatch_Melee (winner body))"},
        ],
    },
    "HalfElves_Male_High_FlamingFist_Caster_81631c30-85d5-43d5-9b90-81644e97242a": {
        "nm": "HalfElfMFlamingFistCaster",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMFlamingFistCasterCityWatch", "stats": "HalfElf_Caster",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_High_FlamingFist_Melee_3176fc0a-ef22-45fc-927e-a3a21c536bca": {
        "nm": "HalfElfMFlamingFistMelee",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMFlamingFistMeleeCityWatch", "stats": "HalfElf_Melee",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_High_FlamingFist_Ranger_ca0da44d-c732-42da-b24b-a73a684ec53d": {
        "nm": "HalfElfMFlamingFistRanger",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMFlamingFistRangerCityWatch", "stats": "HalfElf_Ranger",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_High_Guard_Caster_78350414-6ebd-4bd8-bd16-b7954051337f": {
        "nm": "HalfElfMGuardCaster",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMGuardCasterCityWatch", "stats": "HalfElf_Caster",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_High_Guard_Ranger_0d051913-6466-408c-ba25-39d3286b71f7": {
        "nm": "HalfElfMGuardRanger",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMGuardRangerCityWatch", "stats": "HalfElf_Ranger",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_High_Harper_Caster_c83c977a-a785-4b59-92df-0f9bf45e4c50": {
        "nm": "HalfElfMHarperCaster",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMHarperCasterCityWatch", "stats": "HalfElf_Caster",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_High_Harper_Melee_d6a4cce1-2ee5-45f6-b45c-53badbe3dc60": {
        "nm": "HalfElfMHarperMelee",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMHarperMeleeCityWatch", "stats": "HalfElf_Melee",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_High_Harper_Ranger_76dd9a1f-ee43-45b1-b147-1957f231ac5d": {
        "nm": "HalfElfMHarperRanger",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMHarperRangerCityWatch", "stats": "HalfElf_Ranger",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_High_Zhentarim_Caster_0e31d88e-2017-415f-81df-260f48cfe308": {
        "nm": "HalfElfMZhentarimCaster",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMZhentarimCasterCityWatch", "stats": "HalfElf_Caster",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_High_Zhentarim_Melee_c429b71c-4fc8-493e-95bf-8e0cc946e214": {
        "nm": "HalfElfMZhentarimMelee",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMZhentarimMeleeCityWatch", "stats": "HalfElf_Melee",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_High_Zhentarim_Ranger_191a895a-06e5-4c8c-a465-6506ed54d99a": {
        "nm": "HalfElfMZhentarimRanger",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMZhentarimRangerCityWatch", "stats": "HalfElf_Ranger",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfM winner): QUEST_END_HalfElves_Male_CityWatch_Melee plate body (eye-tested round 3)"},
        ],
    },
    "BASE_HalfElves_Male_Drow_9335e9a8-ad69-4180-b286-6e86c8e444a9": {
        "nm": "HalfElfMDrowCommoner",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMDrowCommonerCityWatch", "stats": "HalfDrow_Commoner",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfMDrow winner): city-watch plate on drow root - subrace mismatch OWNER-ACCEPTED (helmet hides it, eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_Drow_Guard_Caster_a552fa57-53da-474a-9849-2e7967e9f6f2": {
        "nm": "HalfElfMDrowGuardCaster",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMDrowGuardCasterCityWatch", "stats": "HalfElf_Caster",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfMDrow winner): city-watch plate on drow root - subrace mismatch OWNER-ACCEPTED (helmet hides it, eye-tested round 3)"},
        ],
    },
    "HalfElves_Male_Drow_Guard_Ranger_1070dc5a-7e1f-4385-97ab-4d16e3830b98": {
        "nm": "HalfElfMDrowGuardRanger",
        "pool": "CITYWATCH",
        "variants": [
            {"label": "CITYWATCH", "short": "HalfElfMDrowGuardRangerCityWatch", "stats": "HalfElf_Ranger",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs043 promotion (owner-confirmed HalfElfMDrow winner): city-watch plate on drow root - subrace mismatch OWNER-ACCEPTED (helmet hides it, eye-tested round 3)"},
        ],
    },
    "Dwarves_Male_Hill_FlamingFist_Melee_fd0a956a-7522-4ee0-9f67-ae2ff33d5fb6": {
        "nm": "DwarfMFlamingFistMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "DwarfMFlamingFistMeleeDefender", "stats": "Dwarf_Melee",
             "cvrid": "7fa5eaf2-f2cf-8ab2-0ab1-4fa73d8fb67f", "visual": "",
             "note": "obs043 promotion (owner-confirmed DwarfM winner): FlamingFist_Melee_Defender body (eye-tested round 3, clean)"},
        ],
    },
    "Dwarves_Male_Hill_FlamingFist_Ranger_9d69a887-606c-4d33-b510-cc0dbeed425f": {
        "nm": "DwarfMFlamingFistRanger",
        "pool": "RANGERB",
        "variants": [
            {"label": "RANGERB", "short": "DwarfMFlamingFistRangerRangerB", "stats": "Dwarf_Ranger",
             "cvrid": "fb4ef2bf-0900-14be-3043-71939d113723", "visual": "",
             "note": "obs043 promotion (owner-confirmed DwarfM winner): FlamingFist_Ranger_B body (eye-tested round 3, clean)"},
        ],
    },
    "Dwarves_Male_Hill_Guard_Caster_e7ee1868-f82b-4a7e-9607-81c2d398c881": {
        "nm": "DwarfMGuardCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "DwarfMGuardCasterCivilian", "stats": "Dwarf_Caster",
             "cvrid": "fa819f8b-5e46-e292-c1cb-4acabc5353b2", "visual": "",
             "note": "obs043 promotion (owner-confirmed DwarfM winner): BASE_Dwarves_Male_Hill_Civilian body (eye-tested round 3, clean)"},
        ],
    },
    "Dwarves_Male_Hill_Guard_Ranger_39880c24-9d0d-4c70-8ca0-571807fdff84": {
        "nm": "DwarfMGuardRanger",
        "pool": "RANGERB",
        "variants": [
            {"label": "RANGERB", "short": "DwarfMGuardRangerRangerB", "stats": "Dwarf_Ranger",
             "cvrid": "fb4ef2bf-0900-14be-3043-71939d113723", "visual": "",
             "note": "obs043 promotion (owner-confirmed DwarfM winner): FlamingFist_Ranger_B body (eye-tested round 3, clean)"},
        ],
    },
    "Dwarves_Male_Hill_Harper_Caster_12c8155f-41ba-4b49-84f0-0e24c7c3b25e": {
        "nm": "DwarfMHarperCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "DwarfMHarperCasterCivilian", "stats": "Dwarf_Caster",
             "cvrid": "fa819f8b-5e46-e292-c1cb-4acabc5353b2", "visual": "",
             "note": "obs043 promotion (owner-confirmed DwarfM winner): BASE_Dwarves_Male_Hill_Civilian body (eye-tested round 3, clean)"},
        ],
    },
    "Dwarves_Male_Hill_Harper_Melee_8b063e91-aecd-47f4-b08c-36584da2fab4": {
        "nm": "DwarfMHarperMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "DwarfMHarperMeleeDefender", "stats": "Dwarf_Melee",
             "cvrid": "7fa5eaf2-f2cf-8ab2-0ab1-4fa73d8fb67f", "visual": "",
             "note": "obs043 promotion (owner-confirmed DwarfM winner): FlamingFist_Melee_Defender body (eye-tested round 3, clean)"},
        ],
    },
    "Dwarves_Male_Hill_Harper_Ranger_ef6fbfe3-5f99-4d18-b8fb-9f65345056b3": {
        "nm": "DwarfMHarperRanger",
        "pool": "RANGERB",
        "variants": [
            {"label": "RANGERB", "short": "DwarfMHarperRangerRangerB", "stats": "Dwarf_Ranger",
             "cvrid": "fb4ef2bf-0900-14be-3043-71939d113723", "visual": "",
             "note": "obs043 promotion (owner-confirmed DwarfM winner): FlamingFist_Ranger_B body (eye-tested round 3, clean)"},
        ],
    },
    "Dwarves_Male_Hill_Zhentarim_Caster_ef5bbd02-b7c6-45c4-8019-2eddee753cdd": {
        "nm": "DwarfMZhentarimCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "DwarfMZhentarimCasterCivilian", "stats": "Dwarf_Caster",
             "cvrid": "fa819f8b-5e46-e292-c1cb-4acabc5353b2", "visual": "",
             "note": "obs043 promotion (owner-confirmed DwarfM winner): BASE_Dwarves_Male_Hill_Civilian body (eye-tested round 3, clean)"},
        ],
    },
    "Dwarves_Male_Hill_Zhentarim_Melee_9488fd37-bc2b-4e26-9d42-4ceb33b2c452": {
        "nm": "DwarfMZhentarimMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "DwarfMZhentarimMeleeDefender", "stats": "Dwarf_Melee",
             "cvrid": "7fa5eaf2-f2cf-8ab2-0ab1-4fa73d8fb67f", "visual": "",
             "note": "obs043 promotion (owner-confirmed DwarfM winner): FlamingFist_Melee_Defender body (eye-tested round 3, clean)"},
        ],
    },
    "Dwarves_Male_Hill_Zhentarim_Ranger_c8b6b9a0-4924-45f6-96e6-e6fcb37a8d50": {
        "nm": "DwarfMZhentarimRanger",
        "pool": "RANGERB",
        "variants": [
            {"label": "RANGERB", "short": "DwarfMZhentarimRangerRangerB", "stats": "Dwarf_Ranger",
             "cvrid": "fb4ef2bf-0900-14be-3043-71939d113723", "visual": "",
             "note": "obs043 promotion (owner-confirmed DwarfM winner): FlamingFist_Ranger_B body (eye-tested round 3, clean)"},
        ],
    },
    "Humans_Female_FlamingFist_Melee_23390aab-1411-42de-80b9-14043cc50bc5": {
        "nm": "HumanFFlamingFistMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "HumanFFlamingFistMeleeDefender", "stats": "Human_Melee",
             "cvrid": "3d78a458-34aa-9815-7dc5-9b792aff2bd0", "visual": "",
             "note": "obs043 promotion (owner-confirmed HumanF winner): FlamingFist_Melee_Defender body (eye-tested round 3, clean)"},
        ],
    },
    "Humans_Female_FlamingFist_Ranger_7b67816a-34e7-403d-b39d-508575c46aee": {
        "nm": "HumanFFlamingFistRanger",
        "pool": "RANGERB",
        "variants": [
            {"label": "RANGERB", "short": "HumanFFlamingFistRangerRangerB", "stats": "Human_Ranger",
             "cvrid": "3d114dfe-a60b-131d-15fc-702da2ad7cfe", "visual": "",
             "note": "obs043 promotion (owner-confirmed HumanF winner): FlamingFist_Ranger_B body (eye-tested round 3, clean)"},
        ],
    },
    "Humans_Female_Guard_Melee_07323556-2afa-432a-872c-546277124106": {
        "nm": "HumanFGuardMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "HumanFGuardMeleeDefender", "stats": "Human_Melee",
             "cvrid": "3d78a458-34aa-9815-7dc5-9b792aff2bd0", "visual": "",
             "note": "obs043 promotion (owner-confirmed HumanF winner): FlamingFist_Melee_Defender body (eye-tested round 3, clean)"},
        ],
    },
    "Humans_Female_Guard_Ranger_fd9a7b67-8f7d-40e3-a38d-3698e2c7d317": {
        "nm": "HumanFGuardRanger",
        "pool": "RANGERB",
        "variants": [
            {"label": "RANGERB", "short": "HumanFGuardRangerRangerB", "stats": "Human_Ranger",
             "cvrid": "3d114dfe-a60b-131d-15fc-702da2ad7cfe", "visual": "",
             "note": "obs043 promotion (owner-confirmed HumanF winner): FlamingFist_Ranger_B body (eye-tested round 3, clean)"},
        ],
    },
    "Humans_Female_Guild_Melee_827aae38-7cb2-437d-9390-88297f3811aa": {
        "nm": "HumanFGuildMelee",
        "pool": "GUILD",
        "variants": [
            {"label": "GUILD", "short": "HumanFGuildMeleeGuild", "stats": "Human_Melee",
             "cvrid": "19b3b125-b450-15e6-20f0-11830c150741", "visual": "",
             "note": "obs043 promotion (owner-confirmed HumanF winner): Cine_Humans_Female_Guild_Melee_01 body (eye-tested round 3, clean)"},
        ],
    },
    "Humans_Female_Guild_Ranger_d3378977-3240-4233-8f72-4970d38b1125": {
        "nm": "HumanFGuildRanger",
        "pool": "GUILD",
        "variants": [
            {"label": "GUILD", "short": "HumanFGuildRangerGuild", "stats": "Human_Ranger",
             "cvrid": "19b3b125-b450-15e6-20f0-11830c150741", "visual": "",
             "note": "obs043 promotion (owner-confirmed HumanF winner): Cine_Humans_Female_Guild_Melee_01 body (eye-tested round 3, clean)"},
        ],
    },
    "Humans_Female_Harper_Melee_285ac2fd-1858-470f-80f5-a120d6ffe13f": {
        "nm": "HumanFHarperMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "HumanFHarperMeleeDefender", "stats": "Human_Melee",
             "cvrid": "3d78a458-34aa-9815-7dc5-9b792aff2bd0", "visual": "",
             "note": "obs043 promotion (owner-confirmed HumanF winner): FlamingFist_Melee_Defender body (eye-tested round 3, clean)"},
        ],
    },
    "Humans_Female_Harper_Ranger_b8f53895-c394-41f9-a842-cab00cea6246": {
        "nm": "HumanFHarperRanger",
        "pool": "RANGERB",
        "variants": [
            {"label": "RANGERB", "short": "HumanFHarperRangerRangerB", "stats": "Human_Ranger",
             "cvrid": "3d114dfe-a60b-131d-15fc-702da2ad7cfe", "visual": "",
             "note": "obs043 promotion (owner-confirmed HumanF winner): FlamingFist_Ranger_B body (eye-tested round 3, clean)"},
        ],
    },
    "Humans_Female_Zhentarim_Melee_3012143b-699b-4c7f-a3f8-cc0ad76e8dd2": {
        "nm": "HumanFZhentarimMelee",
        "pool": "DEFENDER",
        "variants": [
            {"label": "DEFENDER", "short": "HumanFZhentarimMeleeDefender", "stats": "Human_Melee",
             "cvrid": "3d78a458-34aa-9815-7dc5-9b792aff2bd0", "visual": "",
             "note": "obs043 promotion (owner-confirmed HumanF winner): FlamingFist_Melee_Defender body (eye-tested round 3, clean)"},
        ],
    },
    "BASE_Tieflings_67432cf5-52a4-4ca9-bba6-d6103869cc44": {
        "nm": "TieflingMCommoner",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMCommonerCivilian", "stats": "Tiefling_Commoner",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "icon": "576a9e8f-88f2-fbdc-5103-4591553e6bef-_(Icon_Tiefling_Male)",
             "generate_portrait": "Icon_Tiefling_Male",
             "note": "obs043 promotion (owner-confirmed TieflingM winner): Tieflings_Male_Asmodeus_Civilian body (eye-tested round 3, perfect match); portrait Icon+GeneratePortrait added (obs043 follow-up 2026-12-31: root chain inherits Portrait_Unknown = shadowed face; key from Tieflings_Male_Asmodeus_* faction roots)"},
        ],
    },
    "Tieflings_Male_Asmodeus_FlamingFist_Caster_17edfd5e-5686-430f-a0f8-2e079757022b": {
        "nm": "TieflingMFlamingFistCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMFlamingFistCasterCivilian", "stats": "Tiefling_Caster",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingM winner): Tieflings_Male_Asmodeus_Civilian body (eye-tested round 3, perfect match)"},
        ],
    },
    "Tieflings_Male_Asmodeus_Guard_Caster_806815fc-a6ae-4ad0-b928-10c189597abb": {
        "nm": "TieflingMGuardCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMGuardCasterCivilian", "stats": "Tiefling_Caster",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingM winner): Tieflings_Male_Asmodeus_Civilian body (eye-tested round 3, perfect match)"},
        ],
    },
    "Tieflings_Male_Asmodeus_Guard_Ranger_eb7dcd02-4507-49b7-8d53-44bceae7e24d": {
        "nm": "TieflingMGuardRanger",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMGuardRangerCivilian", "stats": "Tiefling_Ranger",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingM winner): Tieflings_Male_Asmodeus_Civilian body (eye-tested round 3, perfect match)"},
        ],
    },
    "Tieflings_Male_Asmodeus_Harper_Caster_f8f24658-168a-4949-b0a1-52e8f639ee0c": {
        "nm": "TieflingMHarperCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMHarperCasterCivilian", "stats": "Tiefling_Caster",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingM winner): Tieflings_Male_Asmodeus_Civilian body (eye-tested round 3, perfect match)"},
        ],
    },
    "Tieflings_Male_Asmodeus_Harper_Melee_51e399b3-7537-4f82-8f4b-484904957e32": {
        "nm": "TieflingMHarperMelee",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMHarperMeleeCivilian", "stats": "Tiefling_Melee",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingM winner): Tieflings_Male_Asmodeus_Civilian body (eye-tested round 3, perfect match)"},
        ],
    },
    "Tieflings_Male_Asmodeus_Harper_Ranger_97d940b7-0907-43b5-8161-995c79190601": {
        "nm": "TieflingMHarperRanger",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMHarperRangerCivilian", "stats": "Tiefling_Ranger",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingM winner): Tieflings_Male_Asmodeus_Civilian body (eye-tested round 3, perfect match)"},
        ],
    },
    "Tieflings_Male_Asmodeus_Zhentarim_Caster_a0a33e44-6769-40c7-8927-a0140d7b2076": {
        "nm": "TieflingMZhentarimCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMZhentarimCasterCivilian", "stats": "Tiefling_Caster",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingM winner): Tieflings_Male_Asmodeus_Civilian body (eye-tested round 3, perfect match)"},
        ],
    },
    "Tieflings_Male_Asmodeus_Zhentarim_Melee_8921c09f-a1a8-4d64-af22-d59675eada68": {
        "nm": "TieflingMZhentarimMelee",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMZhentarimMeleeCivilian", "stats": "Tiefling_Melee",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingM winner): Tieflings_Male_Asmodeus_Civilian body (eye-tested round 3, perfect match)"},
        ],
    },
    "Tieflings_Male_Asmodeus_Zhentarim_Ranger_ec350ba3-3d82-4f84-9375-5eae885b9ae0": {
        "nm": "TieflingMZhentarimRanger",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingMZhentarimRangerCivilian", "stats": "Tiefling_Ranger",
             "cvrid": "be6f2283-b6e7-8298-4224-0d76b44f9161", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingM winner): Tieflings_Male_Asmodeus_Civilian body (eye-tested round 3, perfect match)"},
        ],
    },
    "Tieflings_Female_Asmodeus_FlamingFist_Caster_e5f80c42-f6d1-4914-9fd6-685fb58c2574": {
        "nm": "TieflingFFlamingFistCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingFFlamingFistCasterCivilian", "stats": "Tiefling_Caster",
             "cvrid": "c6077438-66ea-0737-36f6-b9f3e1f39382", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingF winner): Tieflings_Female_Asmodeus_Civilian body (eye-tested round 3, best match)"},
        ],
    },
    "Tieflings_Female_Asmodeus_Guard_Caster_95a5fe31-72d7-4443-bc35-5ff2b8756995": {
        "nm": "TieflingFGuardCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingFGuardCasterCivilian", "stats": "Tiefling_Caster",
             "cvrid": "c6077438-66ea-0737-36f6-b9f3e1f39382", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingF winner): Tieflings_Female_Asmodeus_Civilian body (eye-tested round 3, best match)"},
        ],
    },
    "Tieflings_Female_Asmodeus_Guard_Melee_fc3ff4f7-eff0-4512-a82d-2bac0336f76a": {
        "nm": "TieflingFGuardMelee",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingFGuardMeleeCivilian", "stats": "Tiefling_Melee",
             "cvrid": "c6077438-66ea-0737-36f6-b9f3e1f39382", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingF winner): Tieflings_Female_Asmodeus_Civilian body (eye-tested round 3, best match)"},
        ],
    },
    "Tieflings_Female_Asmodeus_Harper_Caster_8772125c-20aa-4f87-bfd9-cb9552047924": {
        "nm": "TieflingFHarperCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingFHarperCasterCivilian", "stats": "Tiefling_Caster",
             "cvrid": "c6077438-66ea-0737-36f6-b9f3e1f39382", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingF winner): Tieflings_Female_Asmodeus_Civilian body (eye-tested round 3, best match)"},
        ],
    },
    "Tieflings_Female_Asmodeus_Harper_Melee_9f14b510-297a-43db-b784-f7c784117013": {
        "nm": "TieflingFHarperMelee",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingFHarperMeleeCivilian", "stats": "Tiefling_Melee",
             "cvrid": "c6077438-66ea-0737-36f6-b9f3e1f39382", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingF winner): Tieflings_Female_Asmodeus_Civilian body (eye-tested round 3, best match)"},
        ],
    },
    "Tieflings_Female_Asmodeus_Harper_Ranger_76c8a05f-5491-411d-97e7-c199e65384c0": {
        "nm": "TieflingFHarperRanger",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingFHarperRangerCivilian", "stats": "Tiefling_Ranger",
             "cvrid": "c6077438-66ea-0737-36f6-b9f3e1f39382", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingF winner): Tieflings_Female_Asmodeus_Civilian body (eye-tested round 3, best match)"},
        ],
    },
    "Tieflings_Female_Asmodeus_Zhentarim_Caster_adab2bae-489d-4d4d-b477-fb5af4c7ddd2": {
        "nm": "TieflingFZhentarimCaster",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingFZhentarimCasterCivilian", "stats": "Tiefling_Caster",
             "cvrid": "c6077438-66ea-0737-36f6-b9f3e1f39382", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingF winner): Tieflings_Female_Asmodeus_Civilian body (eye-tested round 3, best match)"},
        ],
    },
    "Tieflings_Female_Asmodeus_Zhentarim_Melee_9905008a-3f70-477d-82e3-312b8cbab480": {
        "nm": "TieflingFZhentarimMelee",
        "pool": "CIVILIAN",
        "variants": [
            {"label": "CIVILIAN", "short": "TieflingFZhentarimMeleeCivilian", "stats": "Tiefling_Melee",
             "cvrid": "c6077438-66ea-0737-36f6-b9f3e1f39382", "visual": "",
             "note": "obs043 promotion (owner-confirmed TieflingF winner): Tieflings_Female_Asmodeus_Civilian body (eye-tested round 3, best match)"},
        ],
    },
}

# obs056 (2027-01-02) - append-only probe ladders for the selective CHAOST donor patch.
# These are deliberately NOT in DRESSED: two bases already have frozen obs029 H2 ladders, and a
# dict keyed by base id cannot hold a second ladder without replacing it. Every entry is probe-only
# (no pool), keeps the original parent and real stats, and is appended after all existing filters.
# No female production mapping is promoted here; the player trailer and complete Harper root are
# intentionally absent. OLD controls and inherited/cleared pairs isolate body vs VisualTemplate.
APPEND_DRESSED = [
    ("CHAOST_wizard_L8_halfelf_m_a5269fa0-9cbc-5969-97cf-afb506f5fca0", {
        "nm": "H3HalfElfMCaster",
        "variants": [
            {"label": "OLD", "short": "H3HalfElfMCasterOld", "stats": "CHAOST_wizard_L8",
             "cvrid": "f87255bc-40a8-a7ec-efd4-a650181719d9",
             "note": "obs056 probe only: original half-elf caster body on the original CHAOST parent"},
            {"label": "CITYWATCH", "short": "H3HalfElfMCasterCitywatch", "stats": "CHAOST_wizard_L8",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91",
             "note": "obs056 probe only: complete city-watch body with inherited VisualTemplate; caster production unchanged"},
            {"label": "CITYWATCH-CLEAR", "short": "H3HalfElfMCasterCitywatchClear", "stats": "CHAOST_wizard_L8",
             "cvrid": "c352110b-1462-c45e-5697-dc244e948a91", "visual": "",
             "note": "obs056 probe only: same city-watch body with VisualTemplate cleared to isolate the body effect"},
        ],
    }),
    ("CHAOST_ranger_L8_halfling_m_0fab5e35-6135-5734-b468-c369860a3ff2", {
        "nm": "H3HalflingMRanged",
        "variants": [
            {"label": "OLD", "short": "H3HalflingMRangedOld", "stats": "CHAOST_ranger_L8",
             "cvrid": "9e36debd-d0de-08bc-dac8-884d75c8f078",
             "note": "obs056 probe only: original halfling ranged body; frozen obs029 H2 ladder is unchanged"},
            {"label": "REFUGEE", "short": "H3HalflingMRangedRefugee", "stats": "CHAOST_ranger_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs056 probe only: proven melee refugee body reached on the ranged CHAOST parent"},
            {"label": "REFUGEE-CLEAR", "short": "H3HalflingMRangedRefugeeClear", "stats": "CHAOST_ranger_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e", "visual": "",
             "note": "obs056 probe only: refugee body with VisualTemplate cleared for the inherited/cleared control"},
            {"label": "HARPER", "short": "H3HalflingMRangedHarper", "stats": "CHAOST_ranger_L8",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565",
             "note": "obs056 probe only: owner-eyed Harper pool body as a ranged-role alternative; not a promotion"},
        ],
    }),
    ("CHAOST_wizard_L8_halfling_m_fe3af2e1-a72b-529d-8749-ccf7888379b3", {
        "nm": "H3HalflingMCaster",
        "variants": [
            {"label": "OLD", "short": "H3HalflingMCasterOld", "stats": "CHAOST_wizard_L8",
             "cvrid": "91d0c768-02d0-054d-ed11-231ddb33292e",
             "note": "obs056 probe only: original halfling caster body; frozen obs029 H2 ladder is unchanged"},
            {"label": "REFUGEE", "short": "H3HalflingMCasterRefugee", "stats": "CHAOST_wizard_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs056 probe only: proven melee refugee body reached on the caster CHAOST parent"},
            {"label": "REFUGEE-CLEAR", "short": "H3HalflingMCasterRefugeeClear", "stats": "CHAOST_wizard_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e", "visual": "",
             "note": "obs056 probe only: refugee body with VisualTemplate cleared for the inherited/cleared control"},
            {"label": "HARPER", "short": "H3HalflingMCasterHarper", "stats": "CHAOST_wizard_L8",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565",
             "note": "obs056 probe only: owner-eyed Harper pool body as a caster-role alternative; not a promotion"},
        ],
    }),
    ("HalfElves_Female_High_Guard_Melee_772eb5f4-f9a3-480e-90b1-25b0ba107a44", {
        "nm": "H3HalfElfFMelee",
        "variants": [
            {"label": "OLD", "short": "H3HalfElfFMeleeOld", "stats": "HalfElf_Melee",
             "cvrid": "80ef47f8-58e4-a6f0-e19a-45cd2895187f",
             "note": "obs056 probe only: original high-elf female guard body has no Underwear slot"},
            {"label": "HIGHCIV", "short": "H3HalfElfFMeleeHighciv", "stats": "HalfElf_Melee",
             "cvrid": "6070ef4e-d7ae-2f7c-c248-fab45ec2536a",
             "note": "obs056 probe only: high-elf female civilian body with Underwear; original parent and real melee stats"},
            {"label": "HIGHCIV-CLEAR", "short": "H3HalfElfFMeleeHighcivClear", "stats": "HalfElf_Melee",
             "cvrid": "6070ef4e-d7ae-2f7c-c248-fab45ec2536a", "visual": "",
             "note": "obs056 probe only: same high civilian body with VisualTemplate cleared"},
            {"label": "DROWCIV", "short": "H3HalfElfFMeleeDrowciv", "stats": "HalfElf_Melee",
             "cvrid": "28ba06b8-741e-349a-da9d-b0c130796b6e",
             "note": "obs056 probe only: drow female civilian body with Underwear as a cross-subrace candidate"},
            {"label": "DROW-CONTROL", "short": "H3HalfElfFMeleeDrowControl", "stats": "HalfElf_Melee",
             "cvrid": "c88abef0-86fa-904f-36cd-8985151318b4",
             "note": "obs056 probe only: statically complete drow female body as a control on the high-elf parent"},
        ],
    }),
    ("HalfElves_Female_High_Guard_Caster_798ee8f7-358e-4664-89dd-38cba4743ea3", {
        "nm": "H3HalfElfFCaster",
        "variants": [
            {"label": "OLD", "short": "H3HalfElfFCasterOld", "stats": "HalfElf_Caster",
             "cvrid": "69eec15b-8b91-2b8f-4056-223ecf1bbd14",
             "note": "obs056 probe only: original high-elf female caster body has no Underwear slot"},
            {"label": "HIGHCIV", "short": "H3HalfElfFCasterHighciv", "stats": "HalfElf_Caster",
             "cvrid": "6070ef4e-d7ae-2f7c-c248-fab45ec2536a",
             "note": "obs056 probe only: high civilian candidate reached on the female caster pool root"},
            {"label": "DROW-CONTROL", "short": "H3HalfElfFCasterDrowControl", "stats": "HalfElf_Caster",
             "cvrid": "c88abef0-86fa-904f-36cd-8985151318b4",
             "note": "obs056 probe only: complete drow female control on the high-elf caster parent"},
        ],
    }),
    ("BASE_Halflings_4ee6c70a-510b-4b4f-915a-0218fa444f4d", {
        "nm": "H3HalflingBase",
        "variants": [
            {"label": "OLD", "short": "H3HalflingBaseOld", "stats": "Halfling_Commoner",
             "cvrid": "13b8a6c9-8b6d-c374-a17f-96e801ef6b18",
             "note": "obs056 probe only: original BASE_Halflings body on its own commoner root"},
            {"label": "REFUGEE", "short": "H3HalflingBaseRefugee", "stats": "Halfling_Commoner",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs056 probe only: refugee candidate on the previously unmapped base pool root"},
            {"label": "REFUGEE-CLEAR", "short": "H3HalflingBaseRefugeeClear", "stats": "Halfling_Commoner",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e", "visual": "",
             "note": "obs056 probe only: base-root refugee candidate with VisualTemplate cleared"},
            {"label": "HARPER", "short": "H3HalflingBaseHarper", "stats": "Halfling_Commoner",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565",
             "note": "obs056 probe only: Harper alternative on the base root; no live mapping"},
        ],
    }),
    ("Halflings_Male_FlamingFist_Caster_c3bd4282-766d-401f-86d4-415182420ac1", {
        "nm": "H3HalflingMFlamingFistCaster",
        "variants": [
            {"label": "OLD", "short": "H3HalflingMFlamingFistCasterOld", "stats": "Halfling_Caster",
             "cvrid": "9527c9d2-9c3c-278e-a236-bc88c7dae076",
             "note": "obs056 probe only: original Flaming Fist caster body and inherited native equipment"},
            {"label": "REFUGEE", "short": "H3HalflingMFlamingFistCasterRefugee", "stats": "Halfling_Caster",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs056 probe only: refugee candidate on the unmapped male pool caster root"},
            {"label": "REFUGEE-CLEAR", "short": "H3HalflingMFlamingFistCasterRefugeeClear", "stats": "Halfling_Caster",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e", "visual": "",
             "note": "obs056 probe only: pool-caster refugee candidate with VisualTemplate cleared"},
            {"label": "HARPER", "short": "H3HalflingMFlamingFistCasterHarper", "stats": "Halfling_Caster",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565",
             "note": "obs056 probe only: Harper alternative on the pool caster root; no live mapping"},
        ],
    }),
]

# obs057 (2027-01-02) - paired-portrait follow-ups for the owner's clothing-only picks.
# Keep these in a separate list so the obs056 H3 controls remain byte-identical. Every entry is
# probe-only (no pool), keeps the original parent and real stats, and adds only the vanilla donor's
# paired Icon + GeneratePortrait to the corresponding H3 body/VisualTemplate shape. No production
# mapping is promoted.
APPEND_PORTRAIT_DRESSED = [
    ("CHAOST_wizard_L8_halfelf_m_a5269fa0-9cbc-5969-97cf-afb506f5fca0", {
        "nm": "H4HalfElfMCasterPortrait",
        "variants": [
            {"label": "CITYWATCH-PORTRAIT", "short": "H4HalfElfMCasterCitywatchPortrait",
             "stats": "CHAOST_wizard_L8", "cvrid": "c352110b-1462-c45e-5697-dc244e948a91",
             "icon": "c352110b-1462-c45e-5697-dc244e948a91-EQP_END_CityWatch_Melee_(Icon_HalfElf_Male)",
             "generate_portrait": "Icon_HalfElf_Male",
             "note": "obs057 probe only: CITYWATCH clothing pick + exact QUEST_END_HalfElves_Male_CityWatch_Melee portrait pair; original parent/stats"},
        ],
    }),
    ("CHAOST_ranger_L8_halfling_m_0fab5e35-6135-5734-b468-c369860a3ff2", {
        "nm": "H4HalflingMRangedPortrait",
        "variants": [
            {"label": "HARPER-PORTRAIT", "short": "H4HalflingMRangedHarperPortrait",
             "stats": "CHAOST_ranger_L8", "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565",
             "icon": "a682a222-2d89-ccd5-569a-6c20fc482565-_(Icon_Halfling_Male)",
             "generate_portrait": "Icon_Halfling_Male",
             "note": "obs057 probe only: HARPER clothing pick + exact Halflings_Male_Harper_Melee portrait pair; original parent/stats"},
        ],
    }),
    ("CHAOST_wizard_L8_halfling_m_fe3af2e1-a72b-529d-8749-ccf7888379b3", {
        "nm": "H4HalflingMCasterPortrait",
        "variants": [
            {"label": "HARPER-PORTRAIT", "short": "H4HalflingMCasterHarperPortrait",
             "stats": "CHAOST_wizard_L8", "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565",
             "icon": "a682a222-2d89-ccd5-569a-6c20fc482565-_(Icon_Halfling_Male)",
             "generate_portrait": "Icon_Halfling_Male",
             "note": "obs057 probe only: HARPER clothing pick + exact Halflings_Male_Harper_Melee portrait pair; original parent/stats"},
        ],
    }),
    ("HalfElves_Female_High_Guard_Melee_772eb5f4-f9a3-480e-90b1-25b0ba107a44", {
        "nm": "H4HalfElfFMeleePortrait",
        "variants": [
            {"label": "HIGHCIV-PORTRAIT", "short": "H4HalfElfFMeleeHighcivPortrait",
             "stats": "HalfElf_Melee", "cvrid": "6070ef4e-d7ae-2f7c-c248-fab45ec2536a",
             "icon": "6070ef4e-d7ae-2f7c-c248-fab45ec2536a-_(Icon_HalfElf_Female)",
             "generate_portrait": "Icon_HalfElf_Female",
             "note": "obs057 probe only: inherited HIGHCIV control + exact HalfElves_Female_High_Civilian portrait pair; original parent/stats"},
            {"label": "HIGHCIV-CLEAR-PORTRAIT", "short": "H4HalfElfFMeleeHighcivClearPortrait",
             "stats": "HalfElf_Melee", "cvrid": "6070ef4e-d7ae-2f7c-c248-fab45ec2536a", "visual": "",
             "icon": "6070ef4e-d7ae-2f7c-c248-fab45ec2536a-_(Icon_HalfElf_Female)",
             "generate_portrait": "Icon_HalfElf_Female",
             "note": "obs057 probe only: HIGHCIV-CLEAR clothing pick + exact female-civilian portrait pair; original parent/stats"},
            {"label": "DROW-CONTROL-PORTRAIT", "short": "H4HalfElfFMeleeDrowControlPortrait",
             "stats": "HalfElf_Melee", "cvrid": "c88abef0-86fa-904f-36cd-8985151318b4",
             "icon": "c88abef0-86fa-904f-36cd-8985151318b4-_(Icon_Drow_Female)",
             "generate_portrait": "Icon_Drow_Female",
             "note": "obs057 probe only: DROW-CONTROL alternative + exact BASE_HalfElves_Female_Drow portrait pair; original parent/stats"},
        ],
    }),
]

# obs061 (2027-01-02) - exact-production-root HARPER A/B/A probes. Each minted child uses the
# failed production root itself as parent, so level/stats/Icon/DisplayName inherit from that root;
# mint re-emits the standard CHAOS_Spawn tag (the only tag on these roots today). REFUGEE-CONTROL
# duplicates the current donor to isolate minted-child inheritance; HARPER
# changes only CVRID. No pool/live mapping, parent override, VisualTemplate, Equipment or portrait
# change is allowed here. This is probe-only and does not promote any of the 103 production roots.
APPEND_EXACT_ROOT_DRESSED = [
    ("CHAOST_druid_shifter_L11_halfling_m_d74818c9-93e4-5360-9eef-fca52516630c", {
        "nm": "H5DruidShifterL11",
        "variants": [
            {"label": "REFUGEE-CONTROL", "short": "H5DruidShifterL11RefugeeControl",
             "stats": "CHAOST_druid_shifter_L11",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs061 probe only: minted-child REFUGEE control on the exact failed production root; isolates child inheritance from the donor change"},
            {"label": "HARPER", "short": "H5DruidShifterL11Harper",
             "stats": "CHAOST_druid_shifter_L11",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565",
             "note": "obs061 probe only: HARPER on the exact failed production root; no production mapping or portrait change"},
        ],
    }),
    ("CHAOST_fighter_dual_L11_halfling_m_39a0ed84-eb81-502f-934c-ea3b0cf0c955", {
        "nm": "H5FighterDualL11",
        "variants": [
            {"label": "REFUGEE-CONTROL", "short": "H5FighterDualL11RefugeeControl",
             "stats": "CHAOST_fighter_dual_L11",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs061 probe only: minted-child REFUGEE control on the exact failed production root; isolates child inheritance from the donor change"},
            {"label": "HARPER", "short": "H5FighterDualL11Harper",
             "stats": "CHAOST_fighter_dual_L11",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565",
             "note": "obs061 probe only: HARPER on the exact failed production root; no production mapping or portrait change"},
        ],
    }),
    ("CHAOST_fighter_brute_L8_halfling_m_c83435e8-a800-56ee-838c-6eb096413ad6", {
        "nm": "H5FighterBruteL8",
        "variants": [
            {"label": "REFUGEE-CONTROL", "short": "H5FighterBruteL8RefugeeControl",
             "stats": "CHAOST_fighter_brute_L8",
             "cvrid": "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e",
             "note": "obs061 probe only: minted-child REFUGEE control on the exact failed production root; isolates child inheritance from the donor change"},
            {"label": "HARPER", "short": "H5FighterBruteL8Harper",
             "stats": "CHAOST_fighter_brute_L8",
             "cvrid": "a682a222-2d89-ccd5-569a-6c20fc482565",
             "note": "obs061 probe only: HARPER on the exact failed production root; no production mapping or portrait change"},
        ],
    }),
]

ALL_APPEND_DRESSED = (APPEND_DRESSED + APPEND_PORTRAIT_DRESSED
                      + APPEND_EXACT_ROOT_DRESSED)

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
    """One override node: CHAOST shape plus optional visual, equipment and portrait fields."""
    mapkey = str(uuid.uuid5(TEMPLATE_NS, name))
    attrs = [("Name", "LSString", name),
             ("MapKey", "FixedString", mapkey),
             ("ParentTemplateId", "FixedString", parent),
             ("Stats", "FixedString", spec["stats"]),
             ("SpellSet", "FixedString", "CommonNPCActions"),
             ("Type", "FixedString", "character")]
    if "visual" in spec:            # "" = clear the inherited VisualTemplate (vanilla NPC shape)
        attrs.append(("VisualTemplate", "FixedString", spec["visual"]))
    if "equipment" in spec:         # spawn-time pack composition (obs028 probe); NOT a post-spawn give
        attrs.append(("Equipment", "FixedString", spec["equipment"]))
    attrs.append(("CharacterVisualResourceID", "FixedString", spec["cvrid"]))
    if "generate_portrait" in spec:  # portrait generation is independent of the body CVRID (obs030-1)
        attrs.append(("GeneratePortrait", "LSString", spec["generate_portrait"]))
    if "icon" in spec:               # explicit portrait donor; otherwise the parent chain's Icon wins
        attrs.append(("Icon", "FixedString", spec["icon"]))
    # OBS036 Option A: the minted CHAOS_Spawn ownership tag rides on every dressed
    # template from creation (inert data until production logic reads it).
    node = (NODE_OPEN + "".join(ATTR.format(*a) for a in attrs)
            + "".join(l + "\r\n" for l in tag_block_lines("\t\t\t\t\t\t")) + NODE_CLOSE)
    return node, f"{name}_{mapkey}", mapkey


def main() -> int:
    for _, entry in ALL_APPEND_DRESSED:
        if entry.get("pool") or any("look" in v for v in entry["variants"]):
            print(f"FAIL: append probe '{entry['nm']}' must be a plain probe-only ladder (no pool/look)")
            return 1
    for entry in list(DRESSED.values()) + [e for _, e in ALL_APPEND_DRESSED]:
        labels = [v["label"] for v in entry["variants"]]
        if entry.get("pool") and entry["pool"] not in labels:
            print(f"FAIL: pool variant '{entry['pool']}' is not in the ladder {labels}")
            return 1
        for var in entry["variants"]:
            if "equipment" in var and not var["equipment"]:
                print(f"FAIL: variant {var['label']} has an empty Equipment pack name")
                return 1
            if ("icon" in var) != ("generate_portrait" in var):
                print(f"FAIL: variant {var['label']} must specify Icon and GeneratePortrait together")
                return 1
            if "look" in var and (entry.get("pool") or not var["look"] or var["look"] == entry["nm"]):
                print(f"FAIL: variant {var['label']} needs a distinct look filter on a probe-only entry")
                return 1
            if var["cvrid"] in BAD_DONORS:
                print(f"FAIL: variant {var['label']} uses a known-bad donor: "
                      f"{BAD_DONORS[var['cvrid']]}")
                return 1

    # one MapKey per template: a repeated `short` would mint two nodes with the same uuid5 and the
    # game keeps one - a silently missing body.
    shorts = [v["short"] for e in list(DRESSED.values()) + [e for _, e in ALL_APPEND_DRESSED]
              for v in e["variants"]]
    dupes = {s for s in shorts if shorts.count(s) > 1}
    if dupes:
        print(f"FAIL: duplicate variant name(s) -> colliding MapKeys: {sorted(dupes)}")
        return 1

    nodes, lua = [], ["-- Auto-generated by tools/gen_look_templates.py - dressed variants for the",
                      "-- pool entries whose body cannot compose gear (obs #010/#011).",
                      "-- CHAOS_DRESSED rewrites CHAOS_DB ids at load; CHAOS_LOOK feeds !chaos_look.",
                      "CHAOS_DRESSED = {"]
    pairs, extra_pairs, append_pairs = [], [], []
    # Existing entries retain their historical sorted order and filter indices. Standalone append
    # probes are generated afterward and appended after the existing extra filters. The separate
    # list permits a second probe ladder on the same base without replacing its frozen DRESSED key.
    ordered = [(pid, e, False) for pid, e in sorted(DRESSED.items())]
    append_ordered = [(pid, e, True) for pid, e in sorted(
        ALL_APPEND_DRESSED, key=lambda item: (item[1]["nm"], item[0]))]
    for pool_id, entry, is_append in ordered + append_ordered:
        pool_parent = pool_id.split("_")[-1]            # the MapKey tail of the pool id
        chosen, variants = None, []
        extra_variants = {}
        for var in entry["variants"]:
            name = f"CHAOSDRESSED_{var['short']}"
            node, dressed_id, _ = mint(name, var.get("parent", pool_parent), var)
            nodes.append(node)
            if var["label"] == entry.get("pool"):
                chosen = dressed_id
                lua.append(f'  ["{pool_id}"] = "{dressed_id}",')
            row = (var["label"], dressed_id, var["cvrid"],
                   'cleared' if "visual" in var else "inherited",
                   var.get("equipment", ""), var["note"],
                   var.get("icon", ""), var.get("generate_portrait", ""))
            if "look" in var:
                extra_variants.setdefault(var["look"], []).append(row)
            else:
                variants.append(row)
        target_pairs = append_pairs if is_append else pairs
        target_pairs.append((entry["nm"], pool_id, chosen, variants))
        for look_nm, look_rows in extra_variants.items():
            extra_pairs.append((look_nm, pool_id, None, look_rows))

    # Additional probe filters share a real base template without replacing its DRESSED dict key.
    # Append them after the original filters so every existing CHAOS_LOOK idx/row stays byte-identical.
    pairs.extend(sorted(extra_pairs, key=lambda pair: (pair[0], pair[1])))
    # New standalone probe ladders come last; neither their base ids nor their variants go live.
    pairs.extend(append_pairs)
    lua.append("}")
    lua.append("CHAOS_LOOK = {")
    for i, (short, base_id, chosen, variants) in enumerate(pairs, 1):
        lua.append(f'  {{ idx = {i}, nm = "{short}", base = "{base_id}", '
                   f'dressed = "{chosen or ""}",')
        lua.append("    variants = {")
        for label, dressed_id, cvrid, vis, equipment, note, icon, generate_portrait in variants:
            row = (f'      {{ label = "{label}", id = "{dressed_id}", cvrid = "{cvrid}", '
                   f'visual = "{vis}", equipment = "{equipment}", note = "{note}"')
            if icon:
                row += f', icon = "{icon}"'
            if generate_portrait:
                row += f', generatePortrait = "{generate_portrait}"'
            lua.append(row + " },")
        lua.append("    } },")
    lua.append("}")

    os.makedirs(os.path.dirname(OUT_TPL), exist_ok=True)
    lsx = ('<?xml version="1.0" encoding="UTF-8"?>\r\n<save>\r\n\t<version major="4" minor="0" '
           'revision="9" build="0" />\r\n\t<region id="Templates">\r\n\t\t<node id="Templates">\r\n'
           '\t\t\t<children>\r\n' + "\r\n".join(nodes) +
           '\r\n\t\t\t</children>\r\n\t\t</node>\r\n\t</region>\r\n</save>\r\n')
    with open(OUT_TPL, "w", encoding="utf-8", newline="") as handle:
        handle.write(lsx)
    ET.parse(OUT_TPL)   # a malformed .lsx ships as ZERO templates - fail here instead

    os.makedirs(os.path.dirname(OUT_LUA), exist_ok=True)
    with open(OUT_LUA, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lua) + "\n")

    all_entries = list(DRESSED.items()) + ALL_APPEND_DRESSED
    print(f"{sum(len(e['variants']) for _, e in all_entries)} dressed template(s) "
          f"for {len(all_entries)} pool entry(ies) -> {os.path.relpath(OUT_TPL, REPO)}")
    for pool_id, entry in sorted(DRESSED.items()) + sorted(
            ALL_APPEND_DRESSED, key=lambda item: (item[0], item[1]["nm"])):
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
