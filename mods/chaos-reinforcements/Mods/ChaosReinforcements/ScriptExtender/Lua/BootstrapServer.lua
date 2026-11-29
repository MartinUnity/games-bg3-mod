-- Server bootstrap. Probe.lua stays in the pak as the proven reference implementation but is
-- NOT required anymore (both listeners would double-spawn).
-- Require order matters: Common (log + shared helpers) -> CreatureDB (CHAOS_DB) -> Equip
-- -> Flavor -> Toggle (CHAOS_STATE, before the engines read it) -> Chaos (reinforcement
-- engine) -> Wild (standing world encounters).
-- v3.53: persistent ledger of the gear our spawns carry (Common.lua RememberGear /
-- SweepLeakedGear). A temporary actor that is ALIVE when the game is saved does not come
-- back on load, but the items in its inventory do - they stay in the world at the actor's
-- exact position (owner playtest 2026-11-29: a 5-mob warband became 5 neat gear piles, no
-- corpses, 3 piles ~ the 3-group cap). The ledger is what lets a load-time sweep delete
-- exactly those items. SE needs the prototype registered BEFORE a savegame is deserialized,
-- hence here and not in Common.lua.
pcall(function ()
    Ext.Vars.RegisterModVariable(ModuleUUID, "ChaosLeakedGear", {
        Server = true, Client = true, Persistent = true,
    })
    -- v3.57: same for the rolled LEADER names (Common.lua RememberLeaderName /
    -- RestoreLeaderNames): a SetStoryDisplayName rename is a session-local loca string, so a
    -- reloaded leader would show its class name instead of "Vex the Devil-Debt Collector".
    Ext.Vars.RegisterModVariable(ModuleUUID, "ChaosLeaderNames", {
        Server = true, Client = true, Persistent = true,
    })
    -- v3.58: probe ledger for `!chaos_persist` (does a temporary actor survive a save/load?)
    Ext.Vars.RegisterModVariable(ModuleUUID, "ChaosProbeSpawns", {
        Server = true, Client = true, Persistent = true,
    })
    -- v3.59: the wild-group ledger (which packs this save still has out there)
    Ext.Vars.RegisterModVariable(ModuleUUID, "ChaosGroups", {
        Server = true, Client = true, Persistent = true,
    })
end)
Ext.Require("Shared/Channels.lua")
Ext.Require("Server/Common.lua")
Ext.Require("Server/CreatureDB.lua")
Ext.Require("Server/TeamTemplates.lua")
Ext.Require("Server/Equip.lua")
Ext.Require("Server/Flavor.lua")
Ext.Require("Server/Toggle.lua")
Ext.Require("Server/Chaos.lua")
Ext.Require("Server/Wild.lua")
-- Ext.Print is nil on the SERVER runtime (this version) -> it threw "attempt to call
-- a nil value (field 'Print')" every load. Use log() (Common.lua is already required).
log("Chaos Reinforcements bootstrap loaded")
