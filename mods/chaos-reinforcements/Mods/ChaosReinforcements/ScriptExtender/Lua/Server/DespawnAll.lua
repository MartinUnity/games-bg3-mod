-- Despawn-all switch (v4.2, owner decision 2026-12-27, docs/despawn-all-switch.md section 9).
-- One button / console command removes EVERYTHING this mod spawned: wild packs (tracked and
-- adopted), reinforcement-wave leftovers in the spawned registry, nemesis party members
-- (disarmed + full reset FIRST, so the death->resurrect->flee chain cannot undo the sweep),
-- our corpses (the body takes its loot with it - established corpse-reap behaviour), and
-- the loose gear items our mobs dropped (gear ledger). Vanilla actors are never touched:
-- every guid comes from our own registries/ledgers, and the host is skipped defensively.
--
-- Panel: "Chaos: Despawn All" shout (Shout_CHAOS_DespawnAll, unlocked by CHAOS_CONFIG_MENU).
-- Console: !chaos_despawn [nocorpses] [nonemesis]
--
-- Proven mechanics (obs #020, docs/disposable-text/020-test-despawning-mobs.log):
-- RequestDeleteTemporary works on IN-COMBAT _Temporary actors and ends the combat when the
-- last enemy is removed; the same call on a corpse reaps body + loot. IsDestroyed THROWS on
-- a living actor - liveness is read with Osi.IsDead (reapGroup/isDeadGuid precedent).
-- Osiris CALLs return nil even on success (only an explicit false = refusal), so the delete
-- helper falls back to SetOnStage(guid, 0) - the nemesis TTL sweeper's proven primitive -
-- when RequestDeleteTemporary refuses or throws (e.g. a non-temporary actor).

local DESPAWN_SHOUT = "Shout_CHAOS_DespawnAll"

local function deleteActor(guid)
    local okD, resD = pcall(Osi.RequestDeleteTemporary, guid)
    if okD and resD ~= false then return "deleted" end
    local okS, resS = pcall(Osi.SetOnStage, guid, 0)
    if okS and resS ~= false then return "staged-off" end
    return nil
end

function DespawnAllSpawned(opts)
    opts = opts or {}
    local reapCorpses = opts.corpses ~= false   -- owner decision: reap our corpses too
    local doNemesis = opts.nemesis ~= false     -- owner decision: nemesis sweep + full reset

    local hostRaw = nil
    pcall(function ()
        local okH, h = pcall(Osi.GetHostCharacter)
        if okH and h and h ~= "" then
            hostRaw = RawGuid and RawGuid(h) or tostring(h)
        end
    end)

    -- 1. nemesis FIRST: disarm + reset before any delete (the flee chain resurrects).
    local nemesisGuids = {}
    if doNemesis and type(NemesisSweepReset) == "function" then
        local okN, res = pcall(NemesisSweepReset)
        if okN and type(res) == "table" then nemesisGuids = res
        else log("despawn: nemesis sweep failed:", tostring(res)) end
    end

    -- 2. enumerate the union of every "ours" source; dedup by raw guid, keep every original
    --    shape as an alias (ReapOwnedGear matches the owner string verbatim).
    local seen, order, aliases = {}, {}, {}
    local function add(g)
        if g == nil then return end
        local s = tostring(g)
        if s == "" then return end
        local raw = RawGuid and RawGuid(s) or s
        if not raw or raw == "" then return end
        if hostRaw and raw == hostRaw then return end       -- never the host
        if not seen[raw] then
            seen[raw] = true
            order[#order + 1] = raw
            aliases[raw] = {}
        end
        local al = aliases[raw]
        for _, a in ipairs(al) do if a == s then return end end
        al[#al + 1] = s
    end
    for _, g in ipairs(nemesisGuids) do add(g) end
    if type(WildGroupsSnapshot) == "function" then
        local okW, snap = pcall(WildGroupsSnapshot)
        if okW and type(snap) == "table" then
            for _, grp in ipairs(snap) do
                for _, m in ipairs(grp.members or {}) do add(m) end
            end
        else log("despawn: wild snapshot failed:", tostring(snap)) end
    end
    if type(SpawnedRegistryGuids) == "function" then
        local okS, list = pcall(SpawnedRegistryGuids)
        if okS and type(list) == "table" then for _, g in ipairs(list) do add(g) end
        else log("despawn: spawned registry read failed:", tostring(list)) end
    end
    if type(GearLedgerOwners) == "function" then
        local okG, list = pcall(GearLedgerOwners)
        if okG and type(list) == "table" then for _, g in ipairs(list) do add(g) end
        else log("despawn: gear ledger read failed:", tostring(list)) end
    end

    -- 3. one delete path for every source. Liveness via Osi.IsDead (IsDestroyed THROWS on a
    --    living actor, obs #020). Corpses only when asked; their loot goes with them.
    local mobs, corpses, kept, refused = 0, 0, 0, 0
    for _, raw in ipairs(order) do
        local guid = aliases[raw][1]
        local okDead, dead = pcall(Osi.IsDead, guid)
        local isDead = okDead and (dead == 1 or dead == true)
        if isDead and not reapCorpses then
            kept = kept + 1
        else
            local how = deleteActor(guid)
            if how then
                if isDead then corpses = corpses + 1 else mobs = mobs + 1 end
                if how == "staged-off" then
                    log("despawn:", guid, "- RequestDeleteTemporary refused, SetOnStage fallback used")
                end
            else
                refused = refused + 1
                log("despawn: delete REFUSED for", guid, "(not temporary and not stageable?)")
            end
        end
        if type(ReapOwnedGear) == "function" then
            for _, a in ipairs(aliases[raw]) do pcall(ReapOwnedGear, a) end
        end
        if type(ForgetSpawned) == "function" then pcall(ForgetSpawned, guid) end
        if type(ForgetLeaderName) == "function" then pcall(ForgetLeaderName, guid) end
    end

    -- 4. clear the wild-group registry + its savegame ledger (members already deleted above)
    local groupsCleared = 0
    if type(WildClearGroups) == "function" then
        local okC, n = pcall(WildClearGroups)
        if okC and tonumber(n) then groupsCleared = tonumber(n) end
    end

    local summary = string.format("despawned %d mob(s) + %d corpse(s) (%d kept, %d refused); %d group(s) cleared",
        mobs, corpses, kept, refused, groupsCleared)
    log("despawn:", summary, "| nemesis", doNemesis and "reset" or "untouched",
        ", corpses", reapCorpses and "reaped" or "kept", ", guids seen:", #order)
    Announce("Chaos: " .. summary, 6000)
    return { mobs = mobs, corpses = corpses, kept = kept, refused = refused,
             groups = groupsCleared, total = #order }
end

Ext.RegisterConsoleCommand("chaos_despawn", function (_, arg1, arg2)
    local opts = {}
    for _, a in ipairs({ arg1, arg2 }) do
        local v = tostring(a or ""):lower()
        if v == "nocorpses" then opts.corpses = false end
        if v == "nonemesis" then opts.nemesis = false end
    end
    local ok, err = pcall(DespawnAllSpawned, opts)
    if not ok then log("despawn threw:", err) end
end)

-- panel button: same CastedSpell pattern as Toggle.lua/Tune.lua. Only the host ever carries
-- CHAOS_CONFIG_MENU, so only the host can cast the shout (Toggle.lua comment); the sweep
-- itself only ever touches our own registries and skips the host defensively anyway.
pcall(function ()
    Ext.Osiris.RegisterListener("CastedSpell", 5, "after", function (caster, spell, a, b, c)
        if tostring(spell) ~= DESPAWN_SHOUT then return end
        local ok, err = pcall(DespawnAllSpawned, {})
        if not ok then log("despawn shout threw:", err) end
    end)
end)

log("DespawnAll.lua loaded (!chaos_despawn [nocorpses] [nonemesis] + panel shout Shout_CHAOS_DespawnAll)")
