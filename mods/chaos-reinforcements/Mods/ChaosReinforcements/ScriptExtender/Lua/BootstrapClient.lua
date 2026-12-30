-- Client bootstrap (SE auto-loads BootstrapClient.lua when present). Channel first
-- (same object as the server side), then the announcement toast receiver.
-- v3.53: same mod-variable registration as BootstrapServer (SE wants identical settings on
-- both sides); the ledger itself is server-only, this just mirrors the prototype.
-- v3.61: logged per name instead of one silent pcall - a registration that fails on the
-- client is the kind of thing that made the server-side ledger look merely empty.
local notes = {}
local OPTS = { Server = true, Client = true, Persistent = true }

local function registerVar(name, opts)
    local ok, err = pcall(function ()
        return Ext.Vars.RegisterModVariable(ModuleUUID, name, opts)
    end)
    if not ok then
        notes[#notes + 1] = "client vars: register FAILED for " .. name .. " - " .. tostring(err)
    end
end

registerVar("ChaosLeakedGear", OPTS)
registerVar("ChaosLeaderNames", OPTS)
registerVar("ChaosProbeSpawns", OPTS)
registerVar("ChaosGroups", OPTS)
registerVar("ChaosNemesisTrigger", OPTS)   -- v3.119: mirror the server trigger ledger
registerVar("ChaosStoreProbe", OPTS)
for _, name in ipairs({ "ChaosUL_Gear", "ChaosUL_Names", "ChaosUL_Probes", "ChaosUL_Groups",
                        "ChaosUL_NemesisTrigger", "ChaosUL_Probe" }) do
    local ok = pcall(function ()
        Ext.Vars.RegisterUserVariable(name, { Server = true, Client = true, Persistent = true })
    end)
    if not ok then notes[#notes + 1] = "client vars: register USER var FAILED for " .. name end
end
Ext.Require("Shared/Channels.lua")
Ext.Require("Client/AnnounceClient.lua")
Ext.Require("Client/TuneTextClient.lua")   -- v4.8.1: nemesis tier shout title (loca override)
for _, note in ipairs(notes) do pcall(Ext.Print, "[CHAOS] " .. note) end
pcall(Ext.Print, "[CHAOS] Chaos Reinforcements client bootstrap loaded")
