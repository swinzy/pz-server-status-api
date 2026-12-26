-- A small JSON encoder. Tables are encoded as objects with sorted keys;
-- wrap a list in ServerStatusAPIJson.array() to encode it as an array.
ServerStatusAPIJson = {}

local ARRAY = {}
local NULL = {}
ServerStatusAPIJson.null = NULL

local ESCAPES = {
    ['"'] = '\\"',
    ["\\"] = "\\\\",
    ["\b"] = "\\b",
    ["\f"] = "\\f",
    ["\n"] = "\\n",
    ["\r"] = "\\r",
    ["\t"] = "\\t",
}
local HEX = "0123456789abcdef"

function ServerStatusAPIJson.array(list)
    return { [ARRAY] = list }
end

local function encodeString(text)
    local parts = {}
    local start = 1
    for i = 1, #text do
        local char = text:sub(i, i)
        local code = text:byte(i)
        local escape = ESCAPES[char]
        if not escape and code < 32 then
            local low = code % 16
            local high = (code - low) / 16
            escape = "\\u00" .. HEX:sub(high + 1, high + 1) .. HEX:sub(low + 1, low + 1)
        end
        if escape then
            parts[#parts + 1] = text:sub(start, i - 1)
            parts[#parts + 1] = escape
            start = i + 1
        end
    end
    parts[#parts + 1] = text:sub(start)
    return '"' .. table.concat(parts) .. '"'
end

local function encodeNumber(number)
    -- NaN and the infinities do not exist in JSON.
    if number ~= number or number == math.huge or number == -math.huge then
        return "null"
    end
    if number == math.floor(number) then
        return string.format("%.0f", number)
    end
    -- Six decimals hide the noise of Java's floats (23.705 is stored as
    -- 23.70499992). Small numbers get more, so that they do not become 0.
    local small = number > -0.001 and number < 0.001
    local text = string.format(small and "%.12f" or "%.6f", number)
    return (text:gsub("0+$", ""):gsub("%.$", ""))
end

function ServerStatusAPIJson.encode(value)
    local kind = type(value)
    if value == NULL or kind == "nil" then
        return "null"
    elseif kind == "string" then
        return encodeString(value)
    elseif kind == "number" then
        return encodeNumber(value)
    elseif kind == "boolean" then
        return value and "true" or "false"
    elseif kind ~= "table" then
        error("cannot encode a " .. kind)
    end

    local parts = {}
    local list = value[ARRAY]
    if list then
        for i = 1, #list do
            parts[i] = ServerStatusAPIJson.encode(list[i])
        end
        return "[" .. table.concat(parts, ",") .. "]"
    end

    local keys = {}
    for key in pairs(value) do
        keys[#keys + 1] = key
    end
    table.sort(keys)
    for i = 1, #keys do
        parts[i] = encodeString(keys[i]) .. ":" .. ServerStatusAPIJson.encode(value[keys[i]])
    end
    return "{" .. table.concat(parts, ",") .. "}"
end

return ServerStatusAPIJson
