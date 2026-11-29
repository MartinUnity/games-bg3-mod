-- Client bootstrap (SE auto-loads BootstrapClient.lua when present). Channel first
-- (same object as the server side), then the announcement toast receiver.
-- v3.53: same mod-variable registration as BootstrapServer (SE wants identical settings on
-- both sides); the ledger itself is server-only, this just mirrors the prototype.
pcall(function ()
    Ext.Vars.RegisterModVariable(ModuleUUID, "ChaosLeakedGear", {
        Server = true, Client = true, Persistent = true,
    })
end)
Ext.Require("Shared/Channels.lua")
Ext.Require("Client/AnnounceClient.lua")
pcall(Ext.Print, "[CHAOS] Chaos Reinforcements client bootstrap loaded")
