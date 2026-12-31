-- OBS042 scale-design probe (2026-12-31, owner-approved probe-first).
-- Design question: non-humanoids spawn at native stats and stay irrelevant as the party
-- levels (beta feedback), while humanoids scale via CHAOST teams. Chosen direction:
-- universal stat-anchored scaling for ALL non-humanoids (real Ability() boosts, not flat
-- RollBonus), pure scaling (no band-gating). This command is the feasibility probe.
-- Owner add-on (same session): can we grant passives at runtime - ExtraAttack in
-- particular - without a new root template? Probe covers both routes (below).
--
-- Server-VM console command: !chaos_scaleprobe <sub> (registered here, like !chaos_kit).
-- Memory-only: the probe mob guid lives in a module local; no registry writes, no mod
-- variables, no save impact. The probe mob is a NEUTRAL, untagged, unregistered
-- _Temporary boar at the host (same primitive class as !chaos_wolf / despawnprobe
-- control) - vanilla actors are never touched.
-- Readbacks use only the proven Osi queries (GetStatString / GetLevel / GetHitpoints /
-- GetMaxHitpoints / GetAbility / HasPassive - see !chaos_kit / IdentityProbe) plus
-- pcall-wrapped Ext.Stats/Entity discovery. Never == nil an SE object: type()/truthiness.
--
-- Subcommands (full runbook: docs/console-commands.md §3.22):
--   spawn     neutral probe boar at the host + baseline readback (+800ms settle)
--   read      readback only (stat, level, HP/max, six abilities, probe statuses,
--             HasPassive ExtraAttack + negative control, Osi passive-API existence)
--   str       apply CHAOS_PROBE_STR4  (Ability(Strength,4))      + readback +600ms
--   stack     apply CHAOS_PROBE_STR2  (Ability(Strength,2), other StackId) + readback
--   con       apply CHAOS_PROBE_CON4  (Ability(Constitution,4))  + readback
--   hp        apply CHAOS_PROBE_HP    (IncreaseMaxHP(50%);IncreaseMaxHP(2d20)) + readback
--   ownerlvl  apply CHAOS_PROBE_OWNERLVL (IncreaseMaxHP(Owner.Level)) + readback
--   ea        Osi.AddPassive(guid, "ExtraAttack") - PROVEN API (Toggle.lua grants the
--             config passive this way) + readback +600ms
--   eastatus  apply CHAOS_PROBE_EA (status-Boost UnlockPassive(ExtraAttack)) - NOT
--             vanilla-proven syntax; candidate because a status persists in the
--             savegame, a bare AddPassive may not + readback +600ms
--   hostile   WARNING: flip probe mob EVIL + enter combat (owner watches the combat-log
--             attack roll vs the boosted Strength AND the attack count per round)
--   vit       READ-ONLY Vitality discovery (Ext.Stats.Get entry.Vitality incl. the
--             level-scaled Get(stat,5) read + entity component name scan) - zero writes
--   cleanup   RequestDeleteTemporary on the probe mob (proven non-combat route)
--   help      subcommand list

local EVIL = "Evil_4be9261a-e481-8d9d-3528-f36956a19b17"   -- same ids as Common.lua /
local HERO = "Hero_a1542c81-6895-929e-4522-10ce218bb360"   -- DespawnProbe.lua (defensive local)

local PROBE_TEMPLATE = "BOAR_A_b9186958-8507-4076-ade5-0a3b43763997"  -- str 13 / hp 11 boar
local PROBE_STATUSES = {
    "CHAOS_PROBE_STR4", "CHAOS_PROBE_STR2", "CHAOS_PROBE_CON4",
    "CHAOS_PROBE_HP", "CHAOS_PROBE_OWNERLVL", "CHAOS_PROBE_EA",
}
local APPLY = {
    str = "CHAOS_PROBE_STR4",
    stack = "CHAOS_PROBE_STR2",
    con = "CHAOS_PROBE_CON4",
    hp = "CHAOS_PROBE_HP",
    ownerlvl = "CHAOS_PROBE_OWNERLVL",
    eastatus = "CHAOS_PROBE_EA",
}

local probeGuid = nil

local function s(v)   -- safe tostring
    local ok, t = pcall(tostring, v)
    return ok and t or ("<" .. type(v) .. ">")
end

local function apiType(name)   -- Osi function existence scan (IdentityProbe pattern)
    local ok, v = pcall(function () return Osi[name] end)
    return ok and type(v) or "ERR"
end

local function readback(tag)
    if not probeGuid or probeGuid == "" then
        log("scaleprobe:", tag, "- no probe mob (run: !chaos_scaleprobe spawn)")
        return
    end
    local g = probeGuid
    local okS, stat = pcall(Osi.GetStatString, g)
    local okL, lvl = pcall(Osi.GetLevel, g)
    local okH, hp = pcall(Osi.GetHitpoints, g)
    local okM, mhp = pcall(Osi.GetMaxHitpoints, g)
    log("scaleprobe:", tag, "| stat", (okS and s(stat) or "?"),
        "| lvl", (okL and s(lvl) or "?"),
        "| HP", (okH and s(hp) or "?") .. "/" .. (okM and s(mhp) or "?"))
    local ab = {}
    for _, a in ipairs({ "Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma" }) do
        local okA, v = pcall(Osi.GetAbility, g, a)
        ab[#ab + 1] = a:sub(1, 3) .. " " .. (okA and s(v) or "?")
    end
    log("scaleprobe:", tag, "| abilities:", table.concat(ab, ", "))
    local st = {}
    for _, name in ipairs(PROBE_STATUSES) do
        local okHas, has = pcall(Osi.HasActiveStatus, g, name)
        if okHas and (has == 1 or has == true) then st[#st + 1] = name end
    end
    log("scaleprobe:", tag, "| probe statuses active:",
        (#st > 0) and table.concat(st, ",") or "none")
    -- passive readback (Osi.HasPassive proven - IdentityProbe.lua) + API existence scan
    local okP, hasEA = pcall(Osi.HasPassive, g, "ExtraAttack")
    local okN, hasNope = pcall(Osi.HasPassive, g, "CHAOS_NOPE")
    log("scaleprobe:", tag, "| HasPassive ExtraAttack=", (okP and s(hasEA) or "ERR"),
        "neg-control CHAOS_NOPE=", (okN and s(hasNope) or "ERR"),
        "| Osi.AddPassive=", apiType("AddPassive"),
        "Osi.RemovePassive=", apiType("RemovePassive"))
end

local function applyAndRead(sub, statusName)
    if not probeGuid or probeGuid == "" then
        log("scaleprobe:", sub, "- no probe mob (run: !chaos_scaleprobe spawn)")
        return
    end
    local g = probeGuid
    local ok, err = pcall(Osi.ApplyStatus, g, statusName, -1, 1, g)
    log("scaleprobe:", sub, "applied", statusName, "ok=" .. s(ok),
        (ok and "" or ("err=" .. s(err))))
    -- statuses/boost entities resolve over the next frames - settle, then read back
    pcall(Ext.Timer.WaitForRealtime, 600, function () readback(sub .. " +600ms") end)
end

Ext.RegisterConsoleCommand("chaos_scaleprobe", function (_, arg)
    if not probesEnabled() then log("chaos_scaleprobe: probes disabled (PROBES_ENABLED in Common.lua)") return end
    local sub = tostring(arg or ""):lower()
    if sub == "" or sub == "help" then
        log("scaleprobe: subcommands: spawn | read | str | stack | con | hp | ownerlvl | ea | eastatus | hostile | vit | cleanup")
        return
    end
    if sub == "spawn" then
        local host = Osi.GetHostCharacter()
        if not host or host == "" then log("scaleprobe: no host character") return end
        local ok, created = pcall(Osi.CreateAtObject, PROBE_TEMPLATE, host, 1, 0, "", 1)
        if not ok or type(created) ~= "string" or created == "" then
            log("scaleprobe: spawn FAILED ok=" .. s(ok), "created=" .. s(created))
            return
        end
        probeGuid = created   -- NEUTRAL: no SetFaction, no registry tag, untracked
        log("scaleprobe: spawned neutral probe boar", probeGuid)
        pcall(Ext.Timer.WaitForRealtime, 800, function () readback("baseline +800ms") end)
        return
    end
    if sub == "read" then readback("read") return end
    if APPLY[sub] then applyAndRead(sub, APPLY[sub]) return end
    if sub == "ea" then
        -- proven runtime passive grant (Toggle.lua: Osi.AddPassive for the config passive)
        if not probeGuid or probeGuid == "" then log("scaleprobe: ea - no probe mob") return end
        local g = probeGuid
        local ok, err = pcall(Osi.AddPassive, g, "ExtraAttack")
        log("scaleprobe: ea AddPassive(ExtraAttack) ok=" .. s(ok),
            (ok and "" or ("err=" .. s(err))))
        pcall(Ext.Timer.WaitForRealtime, 600, function () readback("ea +600ms") end)
        return
    end
    if sub == "hostile" then
        if not probeGuid or probeGuid == "" then log("scaleprobe: hostile - no probe mob") return end
        local host = Osi.GetHostCharacter()
        pcall(Osi.SetFaction, probeGuid, EVIL)
        local okX, eX = pcall(Osi.SetHostileAndEnterCombat, EVIL, HERO, probeGuid, host)
        log("scaleprobe: hostile ok=" .. s(okX), (okX and "" or ("err=" .. s(eX))),
            "- WATCH THE COMBAT LOG: attack roll total vs AC (boosted Str should show)",
            "AND the attack count per round (granted ExtraAttack should double it);",
            "then: !chaos_scaleprobe cleanup")
        return
    end
    if sub == "vit" then
        -- READ-ONLY discovery. Zero writes.
        if not probeGuid or probeGuid == "" then log("scaleprobe: vit - no probe mob") return end
        local g = probeGuid
        local okS, stat = pcall(Osi.GetStatString, g)
        stat = (okS and type(stat) == "string" and stat ~= "") and stat or nil
        log("scaleprobe: vit | stat string:", s(stat))
        if stat then
            local okE, entry = pcall(Ext.Stats.Get, stat)
            log("scaleprobe: vit | Ext.Stats.Get ok=" .. s(okE),
                "entry type=" .. (okE and type(entry) or "ERR"))
            if okE and entry then
                local okV, vit = pcall(function () return entry.Vitality end)
                log("scaleprobe: vit | entry.Vitality ok=" .. s(okV), "value=" .. s(vit))
                local okL2, entryL = pcall(Ext.Stats.Get, stat, 5)
                local okV2, vitL = pcall(function ()
                    return (okL2 and entryL) and entryL.Vitality or nil
                end)
                log("scaleprobe: vit | Get(stat,5).Vitality ok=" .. s(okV2), "value=" .. s(vitL))
            end
        end
        pcall(function ()
            local ent = Ext.Entity.Get(g)
            if type(ent) == "nil" then
                log("scaleprobe: vit | Ext.Entity.Get returned nil")
                return
            end
            local hits = {}
            for k, v in pairs(ent) do
                local kn = tostring(k):lower()
                if kn:find("stat") or kn:find("health") or kn:find("hitpoint") or kn:find("hp")
                    or kn:find("passive") then
                    hits[#hits + 1] = tostring(k) .. ":" .. type(v)
                end
            end
            log("scaleprobe: vit | entity stat/health/passive-ish components:",
                (#hits > 0) and table.concat(hits, ", ") or "none")
        end)
        return
    end
    if sub == "cleanup" then
        if not probeGuid or probeGuid == "" then log("scaleprobe: cleanup - no probe mob") return end
        local g = probeGuid
        probeGuid = nil
        local ok, err = pcall(Osi.RequestDeleteTemporary, g)
        log("scaleprobe: cleanup RequestDeleteTemporary ok=" .. s(ok),
            (ok and "" or ("err=" .. s(err))))
        return
    end
    log("scaleprobe: unknown subcommand:", sub, "- try: help")
end)
