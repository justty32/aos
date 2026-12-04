-- fits.lua: the check, carrier-free: does an object fit an interface? Existence only; the object is never listed.
-- I = {list(node) -> member names (never the escape area), get(node, name) -> child or nil, meta(node) -> escape area
-- or nil, text(node) -> string or nil (used only for "table")}. O = {get, meta}. In an interface node's escape area,
-- ".aos" = what the object's own escape area must hold (the escape, doubled, is literal); at the top only, "table" =
-- the name of the object's table for this interface. Reasons go to out, one per line.

local function fits(O, o, om, I, i, at, out, d)  -- members are looked for under o; literal parts in om, the object's own escape area
  if i == nil then error("the interface has a member that cannot be opened: " .. at, 0) end
  if d > 100 then error("the interface is too deep at " .. at .. " (it loops?)", 0) end
  for _, name in ipairs(I.list(i)) do
    local c = O.get(o, name)
    if c == nil then out[#out + 1] = at .. name .. ": missing"
    else fits(O, c, O.meta(c), I, I.get(i, name), at .. name .. "/", out, d + 1) end
  end
  local m = I.meta(i)
  local lit = m ~= nil and I.get(m, ".aos") or nil
  if lit == nil then return end
  at = d == 0 and "" or at                       -- at the top, literal parts are about the object itself, table or not
  if om == nil then out[#out + 1] = at .. ".aos: missing"
  else fits(O, om, O.meta(om), I, lit, at .. ".aos/", out, d + 1) end
end

local function table_name(I, i)                  -- the name the interface gives its table (its top escape area), or nil
  local m = i ~= nil and I.meta(i) or nil
  local n = m ~= nil and I.get(m, "table") or nil
  if n == nil then return nil end
  local s = I.text(n)
  s = type(s) == "string" and s:match("^%s*(.-)%s*$") or nil
  if s == nil or s == "" or s == "." or s == ".." or s == ".aos" or s:find("[/\r\n]") then
    error("the interface's table name is not one plain name (one line, no '/', not '.', '..', '.aos')", 0)
  end
  return s
end

return function(O, o, I, i, tree)                -- list of reasons; empty = fits. tree: o is an interface tree too (no table)
  local out, om, T = {}, O.meta(o), table_name(I, i)
  local t = T and not tree and om and O.get(om, T)   -- lookup order, step 1: the object placed .aos/<table>
  fits(O, t or o, om, I, i, t and ".aos/" .. T .. "/" or "", out, 0)   -- ... so its members are looked for there
  return out
end
