-- Checks the JSON encoder. Usage: luajit tests/json.lua
local mod = arg[0]:gsub("tests/[^/]*$", "") .. "Contents/mods/ServerStatusAPI/42/media/lua/"
local Json = dofile(mod .. "shared/ServerStatusAPIJson.lua")

local function check(value, expected)
    local actual = Json.encode(value)
    assert(actual == expected, "expected " .. expected .. ", got " .. actual)
end

check(nil, "null")
check(Json.null, "null")
check(true, "true")
check(0 / 0, "null")
check(-math.huge, "null")
check(1766700000123, "1766700000123")
check(-1.5, "-1.5")
check(23.70499992, "23.705")
check(9.9999999, "10")
check(0.00025, "0.00025")
check(-0.0000012, "-0.0000012")
check('a"b\\c\n\1\31', '"a\\"b\\\\c\\n\\u0001\\u001f"')
check("服务器", '"服务器"')
check({}, "{}")
check(Json.array({}), "[]")
check({ b = 1, a = Json.array({ "x", false, { c = Json.null } }) }, '{"a":["x",false,{"c":null}],"b":1}')
print("ok")
