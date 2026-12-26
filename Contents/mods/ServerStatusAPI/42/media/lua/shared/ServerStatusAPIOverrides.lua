-- Decides which server settings are exported: the ones on the game's own list
-- of public options, changed by overrides such as "WebhookAddress=exclude".
ServerStatusAPIOverrides = {}

local function trim(text)
    return (text:gsub("^%s+", ""):gsub("%s+$", ""))
end

-- Parses "Name=action;Name=action". Returns the actions by lower case name, and
-- a list of problems. An entry with an unknown action excludes the setting, so
-- that a typing error cannot export it.
function ServerStatusAPIOverrides.parse(text)
    local actions, problems = {}, {}
    local start = 1
    while start <= #text do
        local stop = text:find(";", start, true) or #text + 1
        local entry = trim(text:sub(start, stop - 1))
        start = stop + 1
        if entry ~= "" then
            local equals = entry:find("=", 1, true)
            local name = trim(entry:sub(1, (equals or #entry + 1) - 1))
            local action = equals and trim(entry:sub(equals + 1)):lower() or ""
            if action ~= "include" and action ~= "exclude" then
                problems[#problems + 1] = "\"" .. entry .. "\" has no valid action, so it excludes the setting"
                action = "exclude"
            end
            actions[name:lower()] = action
        end
    end
    return actions, problems
end

function ServerStatusAPIOverrides.isExported(name, isPublic, actions)
    local action = actions[name:lower()]
    if action then return action == "include" end
    return isPublic
end

return ServerStatusAPIOverrides
