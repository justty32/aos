-- fits.lua: the check, carrier-free: does object o fit interface i? Uses only a carrier's list / get / meta.
-- A carrier is {list = f(node) -> names (never the escape), get = f(node, name) -> child or nil,
-- meta = f(node) -> the node's escape area or nil}. O carries the object, I the interface; they may differ.
-- In an interface's escape area: ".aos" = what the object's own escape area must hold (literal),
-- "needs" = interfaces the object must also fit, "each" = what every member of the object must fit,
-- "doc" = text for people (not read here). Only existence is checked. Reasons go to out, one per line.

local fits

local function member(O, o, name, I, i, at, out, d)   -- the object's member `name` must exist and fit i
  local c = O.get(o, name)
  if c == nil then out[#out + 1] = at .. name .. ": missing"
  else fits(O, c, I, i, at .. name .. "/", out, d + 1) end
end

function fits(O, o, I, i, at, out, d)
  if i == nil then out[#out + 1] = (at == "" and "./" or at) .. ": the interface cannot be opened" return end
  if d > 32 then out[#out + 1] = (at == "" and "./" or at) .. ": too deep (a needs/each loop?)" return end
  for _, name in ipairs(I.list(i)) do member(O, o, name, I, I.get(i, name), at, out, d) end
  local m = I.meta(i)
  if m == nil then return end
  local lit, needs, each = I.get(m, ".aos"), I.get(m, "needs"), I.get(m, "each")
  if lit ~= nil then
    local om = O.meta(o)
    if om == nil then out[#out + 1] = at .. ".aos: missing"
    else fits(O, om, I, lit, at .. ".aos/", out, d + 1) end
  end
  if needs ~= nil then
    for _, n in ipairs(I.list(needs)) do fits(O, o, I, I.get(needs, n), at, out, d + 1) end
  end
  if each ~= nil then
    for _, n in ipairs(O.list(o)) do member(O, o, n, I, each, at, out, d) end
  end
end

return function(O, o, I, i)       -- list of reasons; empty = fits
  local out = {}
  fits(O, o, I, i, "", out, 0)
  return out
end
