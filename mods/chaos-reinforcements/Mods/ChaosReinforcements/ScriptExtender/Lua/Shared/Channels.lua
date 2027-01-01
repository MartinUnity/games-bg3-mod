-- Net channels - required by BOTH BootstrapServer.lua and BootstrapClient.lua
-- (the doc + proven ManyMoreMonsters pattern: create the same channel in both contexts).
Channels = {}

-- server pushes announcement text; client shows an IMGUI toast
Channels.Announce = Ext.Net.CreateChannel(ModuleUUID, "ChaosAnnounce")

-- v4.8.1 (owner 2026-12-30): the server pushes the Nemesis Tier shout's current-setting
-- title text ("Chaos Tune: Nemesis Tier (current: Normal)"); the client overrides the
-- shout's DisplayName loca handle with it via Ext.Loca.UpdateTranslatedString, because
-- spellbook tooltips render in the CLIENT state. Runtime-only: re-applied on load.
-- v5.3 (owner 2026-01-01): the XP Tier shout's title works the same way; the broadcast
-- payload is { handle = <DisplayName handle>, text = <title> } so ONE channel serves
-- both shouts (plain-string payloads are treated as the nemesis title, legacy).
Channels.TuneText = Ext.Net.CreateChannel(ModuleUUID, "ChaosTuneText")
Channels.NemesisTierNameHandle = "h72108e3ag6aa5g4e7dg84eagb77f958730da"  -- Shout_CHAOS_TuneNemesis DisplayName
Channels.XPTierNameHandle = "hd208fa0fg698fg4e58gb6a2g32f272cd5f72"  -- Shout_CHAOS_TuneXP DisplayName
