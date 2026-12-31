-- Server bootstrap. Probe.lua stays in the pak as the proven reference implementation but is
-- NOT required anymore (both listeners would double-spawn).
-- Require order matters: Common (log + shared helpers) -> Rounds (combat round clock, feeds
-- Chaos' arrival timing) -> CreatureDB (CHAOS_DB) -> Equip -> Flavor -> Toggle (CHAOS_STATE,
-- before the engines read it) -> Chaos (reinforcement engine) -> Wild (standing world
-- encounters).
-- v3.53: persistent ledger of the gear our spawns carry (Common.lua RememberGear /
-- SweepLeakedGear). SE needs the prototype registered BEFORE a savegame is deserialized,
-- hence here and not in Common.lua.
-- v3.61: every registration is logged (v3.53-v3.60 hid them behind ONE pcall, so a mod-variable
-- layer that never registered looked exactly like an empty ledger). Registration errors are
-- collected here and written once Common.lua is required (log() lives there).
local notes = {}
local function registerVar(name, opts)
    if not (Ext.Vars and Ext.Vars.RegisterModVariable) then
        notes[#notes + 1] = "vars: RegisterModVariable MISSING (Ext.Vars = "
            .. type(Ext.Vars) .. ") - " .. name .. " not registered"
        return false
    end
    local ok, err = pcall(Ext.Vars.RegisterModVariable, ModuleUUID, name, opts)
    if not ok then
        notes[#notes + 1] = "vars: register FAILED for " .. name .. " - " .. tostring(err)
    end
    return ok
end

local OPTS = { Server = true, Client = true, Persistent = true }
-- v3.57: the rolled LEADER names (Common.lua RememberLeaderName / RestoreLeaderNames): a
-- SetStoryDisplayName rename is a session-local loca string, so a reloaded leader would show
-- its class name instead of "Vex the Devil-Debt Collector".
-- v3.58: probe ledger for `!chaos_persist` (does a temporary actor survive a save/load?)
-- v3.59: the wild-group ledger (which packs this save still has out there)
-- v3.61: ChaosStoreProbe = the write/read round trip that decides which backend is live
registerVar("ChaosLeakedGear", OPTS)
registerVar("ChaosLeaderNames", OPTS)
registerVar("ChaosProbeSpawns", OPTS)
registerVar("ChaosGroups", OPTS)
registerVar("ChaosNemesis", OPTS)   -- v3.115: the nemesis-party roster ledger (Nemesis.lua)
registerVar("ChaosNemesisTrigger", OPTS)   -- v3.119: per-level trigger ledger (Nemesis.lua)
registerVar("ChaosStoreProbe", OPTS)
-- v3.61 fallback backend: a USER variable on the host character holding all four ledgers as a
-- table (persistent, restored with the savegame - vendor doc "Persistence"). Registered here
-- because user variables, like mod variables, must exist before a savegame is loaded.
local function registerUserVar(name, opts)
    if not (Ext.Vars and Ext.Vars.RegisterUserVariable) then
        notes[#notes + 1] = "vars: RegisterUserVariable MISSING (Ext.Vars = "
            .. type(Ext.Vars) .. ") - " .. name .. " not registered"
        return false
    end
    local ok, err = pcall(Ext.Vars.RegisterUserVariable, name, opts)
    if not ok then
        notes[#notes + 1] = "vars: register USER var FAILED for " .. name .. " - " .. tostring(err)
    end
    return ok
end
-- one variable per ledger (strings; a table read back is a proxy, not a table - v3.65)
for _, name in ipairs({ "ChaosUL_Gear", "ChaosUL_Names", "ChaosUL_Probes", "ChaosUL_Groups",
                        "ChaosUL_Nemesis", "ChaosUL_NemesisTrigger", "ChaosUL_Probe" }) do
    registerUserVar(name, { Server = true, Client = true, Persistent = true })
end

Ext.Require("Shared/ChaosVariant.lua")   -- v4.4: per-variant build stamp (CHAOS_VARIANT); must load before every Server module
Ext.Require("Shared/Channels.lua")
Ext.Require("Server/Common.lua")
Ext.Require("Server/Rounds.lua")
Ext.Require("Server/CreatureDB.lua")
Ext.Require("Server/TeamTemplates.lua")
Ext.Require("Server/LootPools.lua")   -- generated loot pools (tools/build_loot_pools.py <- tools/db_loot.csv); must load before Equip.lua
Ext.Require("Server/LookTemplates.lua")   -- obs #011 dress-test templates (CHAOS_LOOK), no engine role
Ext.Require("Server/Equip.lua")
Ext.Require("Server/Flavor.lua")
Ext.Require("Server/Toggle.lua")
Ext.Require("Server/Tune.lua")     -- wraps diffProfile(): live number tuning, must load before the engines
Ext.Require("Server/XPTier.lua")   -- obs044: XP-tier knob (kill-XP scaling of our spawns); reads TuneXPTier(), hooks the spawn sites via XPSpawnWrapped
Ext.Require("Server/Chaos.lua")
Ext.Require("Server/Wild.lua")
Ext.Require("Server/Nemesis.lua")   -- recurring named rival party (roster + forced spawn)
Ext.Require("Server/DespawnAll.lua")   -- v4.2: despawn-all switch (!chaos_despawn + panel shout)
Ext.Require("Server/DespawnProbe.lua")   -- v4.1 investigation: in-combat delete probe (!chaos_despawnprobe)
Ext.Require("Server/IdentityProbe.lua")   -- read-only server-VM identity/enumeration evidence
Ext.Require("Server/IdentityLog.lua")   -- read-only GUID registry dump (!chaos_log)
Ext.Require("Server/TagProbe.lua")   -- OBS034 MUTATING single-target tag set/clear diagnostic
Ext.Require("Server/TagProbe2.lua")   -- OBS035 MUTATING discriminating probe: controls + arity + known-tag write
Ext.Require("Server/ScaleProbe.lua")   -- OBS042 scale-design probe (!chaos_scaleprobe; CHAOS_PROBE_* statuses in CHAOS_Boosts.txt)
Ext.Require("Server/XPProbe.lua")   -- 2026-12-31 XP-reward tier probe (!chaos_xpprobe; GOTCHAS §23, P1-P3)
for _, note in ipairs(notes) do log(note) end
-- Ext.Print is nil on the SERVER runtime (this version) -> it threw "attempt to call
-- a nil value (field 'Print')" every load. Use log() (Common.lua is already required).
log("Chaos Reinforcements bootstrap loaded")
