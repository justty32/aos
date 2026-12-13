-- json.lua: a small JSON reader and writer, enough for Claude Code hook inputs (one object per line).
-- decode(s) -> value | nil, "error at byte N: what"   (null becomes json.null; numbers become Lua numbers)
-- encode(v) -> string with object keys sorted by bytes, so two runs give the same bytes (arrays: tables with
--   t[1] ~= nil or marked by json.array(t); empty plain tables encode as {}).
-- Plain Lua 5.1 .. 5.5 and LuaJIT; \u escapes are turned into UTF-8 (surrogate pairs joined).
local M = {}
M.null = setmetatable({}, { __tostring = function() return "null" end })
local ARRAY = setmetatable({}, { __mode = "k" })
function M.array(t) ARRAY[t] = true; return t end

local function utf8char(c)
  if c < 0x80 then return string.char(c)
  elseif c < 0x800 then return string.char(0xC0 + math.floor(c / 64), 0x80 + c % 64)
  elseif c < 0x10000 then
    return string.char(0xE0 + math.floor(c / 4096), 0x80 + math.floor(c / 64) % 64, 0x80 + c % 64)
  else
    return string.char(0xF0 + math.floor(c / 262144), 0x80 + math.floor(c / 4096) % 64,
      0x80 + math.floor(c / 64) % 64, 0x80 + c % 64)
  end
end

function M.decode(s)
  local pos = 1
  local function fail(what) error({ msg = "error at byte " .. pos .. ": " .. what }, 0) end
  local function ws() pos = s:find("[^ \t\r\n]", pos) or #s + 1 end
  local value
  local function str()
    pos = pos + 1
    local out = {}
    while true do
      local a, b = s:find('^[^"\\%c]+', pos)
      if a then out[#out + 1] = s:sub(a, b); pos = b + 1 end
      local c = s:sub(pos, pos)
      if c == '"' then pos = pos + 1; return table.concat(out)
      elseif c == "\\" then
        local e = s:sub(pos + 1, pos + 1)
        local map = { ['"'] = '"', ["\\"] = "\\", ["/"] = "/", b = "\b", f = "\f", n = "\n", r = "\r", t = "\t" }
        if map[e] then out[#out + 1] = map[e]; pos = pos + 2
        elseif e == "u" then
          local h = s:match("^%x%x%x%x", pos + 2) or fail("bad \\u escape")
          local cp = tonumber(h, 16); pos = pos + 6
          if cp >= 0xD800 and cp < 0xDC00 then
            local l = s:match("^\\u(%x%x%x%x)", pos)
            local lo = l and tonumber(l, 16)
            if lo and lo >= 0xDC00 and lo < 0xE000 then
              cp = 0x10000 + (cp - 0xD800) * 1024 + (lo - 0xDC00); pos = pos + 6
            end
          end
          out[#out + 1] = utf8char(cp)
        else fail("bad escape \\" .. e) end
      elseif c == "" then fail("string not closed")
      else fail("control character in string") end
    end
  end
  function value()
    ws()
    local c = s:sub(pos, pos)
    if c == "{" then
      pos = pos + 1; local t = {}; ws()
      if s:sub(pos, pos) == "}" then pos = pos + 1; return t end
      while true do
        ws(); if s:sub(pos, pos) ~= '"' then fail("expected a key string") end
        local k = str(); ws()
        if s:sub(pos, pos) ~= ":" then fail("expected ':'") end
        pos = pos + 1; t[k] = value(); ws()
        local d = s:sub(pos, pos); pos = pos + 1
        if d == "}" then return t elseif d ~= "," then pos = pos - 1; fail("expected ',' or '}'") end
      end
    elseif c == "[" then
      pos = pos + 1; local t = M.array({}); ws()
      if s:sub(pos, pos) == "]" then pos = pos + 1; return t end
      while true do
        t[#t + 1] = value(); ws()
        local d = s:sub(pos, pos); pos = pos + 1
        if d == "]" then return t elseif d ~= "," then pos = pos - 1; fail("expected ',' or ']'") end
      end
    elseif c == '"' then return str()
    elseif s:find("^true", pos) then pos = pos + 4; return true
    elseif s:find("^false", pos) then pos = pos + 5; return false
    elseif s:find("^null", pos) then pos = pos + 4; return M.null
    else
      local n = s:match("^-?%d+%.?%d*[eE]?[-+]?%d*", pos)
      if not n or n == "" or n == "-" then fail(c == "" and "unexpected end" or "unexpected '" .. c .. "'") end
      pos = pos + #n; return tonumber(n) or fail("bad number " .. n)
    end
  end
  local ok, v = pcall(function() local r = value(); ws(); if pos <= #s then fail("text after the value") end; return r end)
  if ok then return v end
  if type(v) == "table" then return nil, v.msg end
  error(v, 0)
end

local function esc(s)
  return '"' .. s:gsub('[%c"\\]', function(c)
    local m = { ['"'] = '\\"', ["\\"] = "\\\\", ["\n"] = "\\n", ["\r"] = "\\r", ["\t"] = "\\t" }
    return m[c] or string.format("\\u%04x", c:byte())
  end) .. '"'
end

function M.encode(v)
  local t = type(v)
  if v == M.null or v == nil then return "null"
  elseif t == "boolean" then return tostring(v)
  elseif t == "number" then
    if v == math.floor(v) and v > -1e15 and v < 1e15 then return string.format("%d", v) end
    return string.format("%.14g", v)
  elseif t == "string" then return esc(v)
  elseif t == "table" then
    if ARRAY[v] or v[1] ~= nil then
      local out = {}
      for i = 1, #v do out[i] = M.encode(v[i]) end
      return "[" .. table.concat(out, ",") .. "]"
    end
    local keys = {}
    for k in pairs(v) do keys[#keys + 1] = tostring(k) end
    table.sort(keys)
    local out = {}
    for i, k in ipairs(keys) do out[i] = esc(k) .. ":" .. M.encode(v[k]) end
    return "{" .. table.concat(out, ",") .. "}"
  end
  error("json.encode: cannot encode a " .. t)
end

return M
