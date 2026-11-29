-- Client bootstrap (SE auto-loads BootstrapClient.lua when present). Channel first
-- (same object as the server side), then the announcement toast receiver.
-- v3.53: same mod-variable registration as BootstrapServer (SE wants identical settings on
-- both sides); the ledger itself is server-only, this just mirrors the prototype.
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
Ext.Require("Client/AnnounceClient.lua")
pcall(Ext.Print, "[CHAOS] Chaos Reinforcements client bootstrap loaded")
