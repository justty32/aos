-- json.lua: JSON text <-> Lua values, for Lua 5.1, 5.4, 5.5 and LuaJIT; used by client.lua (model calls) and obj.lua (the words of a request).
-- encode: a table with [1] is an array, json.array{} an empty one, any other an object. decode: null comes back as json.null, never as nil.
local M = {}
M.null = setmetatable({}, {__tostring = function() return 'null' end})
local ARRAY = {}
function M.array(t) return setmetatable(t or {}, ARRAY) end

local ESC = {['"'] = '\\"', ['\\'] = '\\\\', ['\n'] = '\\n', ['\t'] = '\\t', ['\r'] = '\\r'}
local UNESC = {n = '\n', t = '\t', r = '\r', b = '\b', f = '\f', ['"'] = '"', ['\\'] = '\\', ['/'] = '/'}

function M.quote(s)
  return '"' .. s:gsub('[%c"\\]', function(c) return ESC[c] or ('\\u%04x'):format(c:byte()) end) .. '"'
end

function M.encode(v)
  local k = type(v)
  if v == M.null then return 'null' end
  if k == 'string' then return M.quote(v) end
  if k == 'boolean' then return tostring(v) end
  if k == 'number' then
    if v ~= v or v == math.huge or v == -math.huge then error('json: not a finite number', 0) end
    return v % 1 == 0 and ('%.0f'):format(v) or ('%.17g'):format(v)
  end
  if k ~= 'table' then error('json: cannot write a ' .. k, 0) end
  local t = {}
  if v[1] ~= nil or getmetatable(v) == ARRAY then
    for i = 1, #v do t[i] = M.encode(v[i]) end
    return '[' .. table.concat(t, ',') .. ']'
  end
  for key, x in pairs(v) do
    if type(key) ~= 'string' then error('json: an object key must be a string', 0) end
    t[#t + 1] = M.quote(key) .. ':' .. M.encode(x)
  end
  table.sort(t)
  return '{' .. table.concat(t, ',') .. '}'
end

local function utf8(n)
  local f = math.floor
  if n < 0x80 then return string.char(n) end
  if n < 0x800 then return string.char(0xC0 + f(n / 0x40), 0x80 + n % 0x40) end
  if n < 0x10000 then return string.char(0xE0 + f(n / 0x1000), 0x80 + f(n / 0x40) % 0x40, 0x80 + n % 0x40) end
  return string.char(0xF0 + f(n / 0x40000), 0x80 + f(n / 0x1000) % 0x40, 0x80 + f(n / 0x40) % 0x40, 0x80 + n % 0x40)
end

local function hex(s, i)
  local h = s:match('^%x%x%x%x', i)
  if not h then error('json: bad \\u escape', 0) end
  return tonumber(h, 16)
end

-- s:sub(i, i) is '"' -> the string, the index after it
function M.string_at(s, i)
  local t = {}
  i = i + 1
  while true do
    local j = s:find('["\\]', i)
    if not j then error('json: a string without its end', 0) end
    t[#t + 1] = s:sub(i, j - 1)
    if s:sub(j, j) == '"' then return table.concat(t), j + 1 end
    local e = s:sub(j + 1, j + 1)
    if e == 'u' then
      local n = hex(s, j + 2)
      i = j + 6
      if n >= 0xD800 and n < 0xDC00 and s:sub(i, i + 1) == '\\u' then      -- two halves of one character (emoji)
        local low = hex(s, i + 2)
        if low >= 0xDC00 and low < 0xE000 then n = 0x10000 + (n - 0xD800) * 0x400 + low - 0xDC00; i = i + 6 end
      end
      if n >= 0xD800 and n < 0xE000 then n = 0xFFFD end      -- a lone half is no character
      t[#t + 1] = utf8(n)
    else
      t[#t + 1] = UNESC[e] or error('json: bad escape \\' .. e, 0)
      i = j + 2
    end
  end
end

local value
local function skip(s, i) return s:find('[^ \t\r\n]', i) or #s + 1 end

local function items(s, i, close, depth)      -- s:sub(i, i) opened the list or object
  local t = close == ']' and M.array() or {}
  i = skip(s, i + 1)
  if s:sub(i, i) == close then return t, i + 1 end
  while true do
    local k, v
    if close == '}' then
      if s:sub(i, i) ~= '"' then error('json: a key must be a string', 0) end
      k, i = M.string_at(s, i)
      i = skip(s, i)
      if s:sub(i, i) ~= ':' then error('json: ":" missing', 0) end
      i = i + 1
    end
    v, i = value(s, i, depth + 1)
    t[k or #t + 1] = v
    i = skip(s, i)
    local c = s:sub(i, i)
    if c == close then return t, i + 1 end
    if c ~= ',' then error('json: "," or "' .. close .. '" missing', 0) end
    i = skip(s, i + 1)
  end
end

function value(s, i, depth)
  if depth > 100 then error('json: nested too deep', 0) end
  i = skip(s, i)
  local c = s:sub(i, i)
  if c == '"' then return M.string_at(s, i) end
  if c == '{' then return items(s, i, '}', depth) end
  if c == '[' then return items(s, i, ']', depth) end
  local w = s:match('^[%w.+-]+', i) or ''
  if w == 'true' then return true, i + 4 elseif w == 'false' then return false, i + 5 elseif w == 'null' then return M.null, i + 4 end
  local n = w:match('^%-?%d') and tonumber(w)
  if not n then error('json: unreadable value', 0) end
  return n, i + #w
end

-- the whole text is one value; anything unreadable raises an error whose text starts with "json: "
function M.decode(s)
  local v, i = value(s, 1, 0)
  if skip(s, i) <= #s then error('json: something after the value', 0) end
  return v
end
return M
