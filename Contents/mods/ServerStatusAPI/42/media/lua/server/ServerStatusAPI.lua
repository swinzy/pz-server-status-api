-- Writes the state of a dedicated server to JSON files in the mod's storage
-- folder. The format is described in docs/format.md.
if not isServer() then return end

require "ServerStatusAPIJson"
require "ServerStatusAPIOverrides"

local Json = ServerStatusAPIJson
local Overrides = ServerStatusAPIOverrides
local MOD_ID = "ServerStatusAPI"
local FORMAT_VERSION = 1

local startedAt = getTimestampMs()

local function orNull(value)
    if value == nil then return Json.null end
    return value
end

local function sandboxOption(name)
    return getSandboxOptions():getOptionByName(MOD_ID .. "." .. name):getValue()
end

-- The names of the cheats that are on, from the game's own list of all cheats.
local function activeCheats(player)
    local types = getCheatTypes()
    local names = {}
    for i = 0, types:size() - 1 do
        local cheat = types:get(i)
        if player:isCheatSet(cheat) then names[#names + 1] = tostring(cheat) end
    end
    return Json.array(names)
end

local function describePlayer(player)
    local descriptor = player:getDescriptor()
    local role = player:getRole()
    local faction = Faction.getPlayerFaction(player)
    local body = player:getBodyDamage()
    return {
        username = orNull(player:getUsername()),
        displayName = orNull(player:getDisplayName()),
        onlineId = player:getOnlineID(),
        role = orNull(role and role:getName()),
        -- The game's own test. A server can rename its roles and add others.
        admin = role ~= nil and role:hasAdminPower(),
        faction = orNull(faction and faction:getName()),
        forename = orNull(descriptor and descriptor:getForename()),
        surname = orNull(descriptor and descriptor:getSurname()),
        female = player:isFemale(),
        x = player:getX(),
        y = player:getY(),
        z = player:getZ(),
        hoursSurvived = player:getHoursSurvived(),
        zombieKills = player:getZombieKills(),
        health = body:getOverallBodyHealth(),
        infected = body:IsInfected(),
        dead = player:isDead(),
        asleep = player:isAsleep(),
        inVehicle = player:getVehicle() ~= nil,
        godMode = player:isGodMod(),
        invisible = player:isInvisible(),
        cheats = activeCheats(player),
    }
end

local function describePlayers()
    local online = getOnlinePlayers()
    local list = {}
    for i = 0, online:size() - 1 do
        list[#list + 1] = describePlayer(online:get(i))
    end
    return {
        count = #list,
        max = getServerOptions():getOptionByName("MaxPlayers"):getValue(),
        list = Json.array(list),
    }
end

-- How fast the clock runs compared to the server's Day Length. The mod Complete
-- Fairness Time Machine changes it. That mod is optional, and can be loaded
-- after this one, so it is looked up each time. Null without it: another mod
-- could change the speed too, and this one would not know.
local function clockSpeed()
    local timeMachine = CompleteFairnessTimeMachine
    if not timeMachine then return Json.null end
    -- An error over there must not stop the whole file.
    local ok, speed = pcall(timeMachine.getCurrentSpeed)
    return ok and orNull(speed) or Json.null
end

local function describeTime()
    local time = getGameTime()
    return {
        year = time:getYear(),
        month = time:getMonth() + 1,
        day = time:getDay() + 1,
        hour = time:getHour(),
        minute = time:getMinutes(),
        nightsSurvived = time:getNightsSurvived(),
        worldAgeHours = time:getWorldAgeHours(),
        speed = clockSpeed(),
    }
end

local function describeWeather()
    local climate = getClimateManager()
    -- For some seconds after the start the game has no weather yet, and all
    -- values are 0.
    if climate:getTemperature() == 0 and climate:getHumidity() == 0 and climate:getWindspeedKph() == 0 then
        return Json.null
    end
    return {
        season = orNull(climate:getSeasonName()),
        temperature = climate:getTemperature(),
        humidity = climate:getHumidity(),
        windKph = climate:getWindspeedKph(),
        clouds = climate:getCloudIntensity(),
        fog = climate:getFogIntensity(),
        raining = climate:isRaining(),
        rain = climate:getRainIntensity(),
        snowing = climate:isSnowing(),
        snow = climate:getSnowIntensity(),
    }
end

local function describeMods()
    local ids = getActivatedMods()
    local list = {}
    for i = 0, ids:size() - 1 do
        local id = ids:get(i)
        local info = getModInfoByID(id)
        list[#list + 1] = {
            id = id,
            name = orNull(info and info:getName()),
            version = orNull(info and info:getModVersion()),
            workshopId = orNull(info and info:getWorkshopID()),
        }
    end
    return Json.array(list)
end

local lastOverrides

local function readOverrides()
    local overrides = sandboxOption("SettingOverrides")
    local actions, problems = Overrides.parse(overrides)
    if overrides ~= lastOverrides then
        lastOverrides = overrides
        for _, problem in ipairs(problems) do
            print("[ServerStatusAPI] setting overrides: " .. problem)
        end
    end
    return actions
end

local function describeSettings(actions)
    local options = getServerOptions()
    local public = options:getPublicOptions()
    local settings = {}
    for i = 0, options:getNumOptions() - 1 do
        local name = options:getOptionByIndex(i):asConfigOption():getName()
        if Overrides.isExported(name, public:contains(name), actions) then
            settings[name] = orNull(options:getOptionByName(name):getValue())
        end
    end
    return settings
end

-- Includes the options of other mods.
local function describeSandbox(actions)
    local options = getSandboxOptions()
    local sandbox = {}
    for i = 0, options:getNumOptions() - 1 do
        local name = options:getOptionByIndex(i):asConfigOption():getName()
        if Overrides.isExported("Sandbox." .. name, true, actions) then
            sandbox[name] = orNull(options:getOptionByName(name):getValue())
        end
    end
    return sandbox
end

local function describeStatus()
    return {
        time = describeTime(),
        weather = describeWeather(),
        players = describePlayers(),
    }
end

local function describeServer()
    local actions = readOverrides()
    return {
        name = getServerName(),
        publicName = getServerOptions():getOptionByName("PublicName"):getValue(),
        gameVersion = getGameVersion(),
        startedAt = startedAt,
        mods = describeMods(),
        settings = describeSettings(actions),
        sandbox = describeSandbox(actions),
    }
end

local function write(name, interval, content)
    local now = getTimestampMs()
    -- The game cannot replace a file in one step, so a reader may see part of
    -- one version and part of the next. "begin" comes first and "end" last:
    -- if they differ, the file was read while it was being written.
    local text = '{"begin":' .. Json.encode(now)
        .. ',"formatVersion":' .. Json.encode(FORMAT_VERSION)
        .. ',"intervalSeconds":' .. Json.encode(interval)
        .. ',"data":' .. Json.encode(content)
        .. ',"end":' .. Json.encode(now) .. "}"
    local writer = getModStorage():writer(name)
    if not writer then error("cannot open " .. name) end
    writer:write(text)
    writer:close()
end

local files = {
    { name = "status.json", option = "StatusIntervalSeconds", describe = describeStatus },
    { name = "server.json", option = "ServerIntervalSeconds", describe = describeServer },
}

local function update(file, now)
    local interval = sandboxOption(file.option)
    -- The second test keeps the files going if the system clock is set back.
    if file.lastWrite and now - file.lastWrite < interval * 1000 and now >= file.lastWrite then return end
    file.lastWrite = now
    write(file.name, interval, file.describe())
end

-- Runs about 10 times a second, also while the game is paused because nobody
-- is online.
local function onTick()
    local now = getTimestampMs()
    for _, file in ipairs(files) do
        local ok, problem = pcall(update, file, now)
        problem = not ok and tostring(problem) or nil
        if problem and problem ~= file.problem then
            print("[ServerStatusAPI] " .. file.name .. ": " .. problem)
        end
        file.problem = problem
    end
end

Events.OnServerStarted.Add(function()
    Events.OnTickEvenPaused.Add(onTick)
    print("[ServerStatusAPI] writing status.json and server.json")
end)
