-- Checks the setting overrides. Usage: luajit tests/overrides.lua
local mod = arg[0]:gsub("tests/[^/]*$", "") .. "Contents/mods/ServerStatusAPI/42/media/lua/"
local Overrides = dofile(mod .. "shared/ServerStatusAPIOverrides.lua")

local function check(text, name, isPublic, expected, problemCount)
    local actions, problems = Overrides.parse(text)
    assert(Overrides.isExported(name, isPublic, actions) == expected, text .. " / " .. name)
    assert(#problems == (problemCount or 0), text .. ": " .. #problems .. " problems")
end

check("", "PVP", true, true)
check("", "Password", false, false)
check("WebhookAddress=exclude", "WebhookAddress", true, false)
check("WebhookAddress=exclude", "PVP", true, true)
check(" webhookaddress = Exclude ; ; Seed=exclude;", "WebhookAddress", true, false)
check(" webhookaddress = Exclude ; ; Seed=exclude;", "Seed", true, false)
check("Hidden=include", "Hidden", false, true)
check("Seed=exclude;Seed=include", "Seed", true, true)
check("Seed=exlude", "Seed", true, false, 1)
check("Seed", "Seed", true, false, 1)
local own = "Sandbox.ServerStatusAPI.SettingOverrides"
check("WebhookAddress=exclude", own, true, true)
check("WebhookAddress=exclude;" .. own .. "=exclude", own, true, false)
print("ok")
