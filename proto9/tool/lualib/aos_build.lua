-- aos_build.lua: aos.build of aos.lua, which writes a tree with sh and renames it into place (loaded by aos.lua; not required by name).
-- A module of aos.lua: aos.lua loads this file next to itself with loadfile and calls the function it returns with (aos table, helpers).
return function(M, I)
local fail, q, onekeys, set = I.fail, I.q, I.onekeys, I.set
local flatten = M.flatten

-- run lines as one sh script (written to a temp file); returns true, or false and what it printed
local function sh(lines)
  local name = os.tmpname()
  local f = io.open(name, "wb")
  if not f then fail("cannot write a temp script " .. name) end
  f:write("set -u\n", table.concat(lines, "\n"), "\necho 'aos-lua: ok'\n")
  f:close()
  local p = io.popen("sh " .. q(name) .. " 2>&1 </dev/null")
  local out = p:read("*a") or ""
  p:close()
  os.remove(name)
  local body, last = out:match("^(.-)\n?([^\n]*)\n$")
  if last == "aos-lua: ok" then return true, body end
  return false, (out:gsub("\n+$", ""):gsub("\n", "; "))
end

local function step(cmd, why) return cmd .. " || { echo " .. q(why) .. "; exit 1; }" end

-- probe(p): "none", "link", "dir" or "other" (a link is "link" whatever it points at)
local function probe(p)
  local ok, out = sh { "if [ -L " .. q(p) .. " ]; then echo link; elif [ -d " .. q(p) .. " ]; then echo dir; " ..
    "elif [ -e " .. q(p) .. " ]; then echo other; else echo none; fi" }
  if not ok then fail("cannot look at " .. p .. ": " .. out) end
  return out
end

local function chunks(list, n)
  local out, cur = {}, {}
  for _, x in ipairs(list) do
    cur[#cur + 1] = x
    if #cur == n then out[#out + 1] = cur; cur = {} end
  end
  if #cur > 0 then out[#out + 1] = cur end
  return out
end

local seeded = false

-- aos.build(t, path[, { force = true }]): write the tree at path; returns path. The path must not be there, unless
-- force is set and it is a folder aos.build made before (it has the marker file .aos-lua-built at its top): then it is
-- replaced as a whole. Everything is written to a temp folder next to path first and renamed into place at the end;
-- on any failure the temp folder is removed and nothing is left.
function M.build(t, path, opts)
  if type(path) ~= "string" or path == "" then fail("aos.build: the path must be a non-empty string") end
  if path:find("%z") then fail("aos.build: the path has a NUL byte") end
  opts = opts or {}
  if type(opts) ~= "table" then fail("aos.build: the third argument must be { force = true|false }") end
  onekeys(opts, set { "force" }, "aos.build")
  local list = flatten(t, "aos.build " .. path)
  if M.dry then
    io.write("# aos.build " .. path .. " (--show: nothing written)\n", M.show(t))
    return path
  end
  local p = path:gsub("(.)/+$", "%1")
  if p:sub(1, 1) ~= "/" then p = "./" .. p end
  local parent, base = p:match("^(.*)/([^/]+)$")
  if parent == "" then parent = "/" end
  if not base or base == "." or base == ".." then fail("aos.build: " .. path .. ": the path must end in a name") end
  if probe(parent) ~= "dir" then fail("aos.build: " .. path .. ": the folder above (" .. parent .. ") is not there") end
  local was = probe(p)
  local replace = false
  if was ~= "none" then
    if not opts.force then fail("aos.build: " .. path .. ": already there (force = true replaces only a folder aos.build made)") end
    if was ~= "dir" then fail("aos.build: " .. path .. ": already there and not a folder (" .. (was == "link" and "a link" or "a file or other non-folder") .. "); force does not replace it") end
    if probe(p .. "/" .. M.MARKER) ~= "other" then
      fail("aos.build: " .. path .. ": already there and has no " .. M.MARKER .. " (not made by aos.build); not replaced")
    end
    replace = true
  end
  -- temp folders of this same target left by a build that was killed (kill -9, power cut): removed when older than an
  -- hour, a real folder (not a link), named exactly .<name>.aos-lua-tmp.NNNNNN (or that + .old), and holding the marker
  -- file or nothing at all; anything else is left alone
  local pre = "." .. base:sub(1, 180) .. ".aos-lua-tmp."
  sh { "for d in " .. q(parent .. "/" .. pre) .. "*; do",
    "  [ -d \"$d\" ] && [ ! -L \"$d\" ] || continue",
    "  case ${d##*/} in " .. q(pre) .. "[0-9][0-9][0-9][0-9][0-9][0-9]|" .. q(pre) .. "[0-9][0-9][0-9][0-9][0-9][0-9].old) ;; *) continue;; esac",
    "  [ -n \"$(find \"$d\" -maxdepth 0 -mmin +60 2>/dev/null)\" ] || continue",
    "  if { [ -f \"$d/" .. M.MARKER .. "\" ] && [ ! -L \"$d/" .. M.MARKER .. "\" ]; } || [ -z \"$(ls -A \"$d\" 2>/dev/null)\" ]; then rm -rf -- \"$d\"; fi",
    "done" }
  if not seeded then math.randomseed(os.time() + math.floor((os.clock() * 1000000) % 1000000)); seeded = true end
  local tmp
  for _ = 1, 20 do
    local c = parent .. "/." .. base:sub(1, 180) .. ".aos-lua-tmp." .. string.format("%06d", math.random(0, 999999))
    local ok = sh { "mkdir -- " .. q(c) .. " 2>/dev/null || exit 1" }
    if ok then tmp = c; break end
    if probe(parent) ~= "dir" then break end
  end
  if not tmp then fail("aos.build: " .. path .. ": cannot make a temp folder in " .. parent .. " (not writable?)") end
  do   -- the marker first, so a temp folder left by a kill is recognised as ours by the next build
    local f = io.open(tmp .. "/" .. M.MARKER, "wb")
    if f then f:write(M.MARKER_TEXT); f:close() end
  end
  local function undo(msg)
    sh { "rm -rf -- " .. q(tmp) }
    fail("aos.build: " .. path .. ": " .. msg)
  end
  -- 1. the folders
  local dirs, lines = {}, {}
  for _, e in ipairs(list) do if e.kind == "dir" then dirs[#dirs + 1] = q(tmp .. "/" .. e.path) end end
  for _, c in ipairs(chunks(dirs, 200)) do lines[#lines + 1] = step("mkdir -- " .. table.concat(c, " "), "cannot make the folders") end
  local ok, out = sh(lines)
  if not ok then undo(out) end
  -- 2. the files
  for _, e in ipairs(list) do
    if e.kind == "file" then
      local f, err = io.open(tmp .. "/" .. e.path, "wb")
      if not f then undo("cannot write " .. e.path .. ": " .. tostring(err)) end
      local w, werr = f:write(e.text)
      f:close()
      if not w then undo("cannot write " .. e.path .. ": " .. tostring(werr)) end
    end
  end
  -- 3. links, copies, modes
  lines = {}
  local bymode = {}
  for _, e in ipairs(list) do
    local dst = tmp .. "/" .. e.path
    if e.kind == "link" then
      lines[#lines + 1] = step("ln -s -- " .. q(e.target) .. " " .. q(dst), "cannot make the link " .. e.path)
    elseif e.kind == "copy" then
      lines[#lines + 1] = step("[ -e " .. q(e.src) .. " ]", "copy source not there: " .. e.src .. " (for " .. e.path .. ")")
      lines[#lines + 1] = step("cp -R -H -p -- " .. q(e.src) .. " " .. q(dst), "cannot copy " .. e.src .. " to " .. e.path)
    elseif e.kind == "file" then
      bymode[e.mode] = bymode[e.mode] or {}
      table.insert(bymode[e.mode], q(dst))
    end
  end
  local modes = {}
  for m in pairs(bymode) do modes[#modes + 1] = m end
  table.sort(modes)
  for _, m in ipairs(modes) do
    for _, c in ipairs(chunks(bymode[m], 200)) do lines[#lines + 1] = step("chmod " .. m .. " -- " .. table.concat(c, " "), "cannot set modes") end
  end
  dirs[#dirs + 1] = q(tmp)
  for _, c in ipairs(chunks(dirs, 200)) do lines[#lines + 1] = step("chmod 0755 -- " .. table.concat(c, " "), "cannot set modes") end
  ok, out = sh(lines)
  if not ok then undo(out) end
  -- 4. into place
  if replace then
    local old = tmp .. ".old"
    local r1, e1 = os.rename(p, old)
    if not r1 then undo("cannot move the old folder away: " .. tostring(e1)) end
    local r2, e2 = os.rename(tmp, p)
    if not r2 then os.rename(old, p); undo("cannot rename into place: " .. tostring(e2)) end
    sh { "rm -rf -- " .. q(old) }
  else
    local r, e = os.rename(tmp, p)
    if not r then undo("cannot rename into place: " .. tostring(e)) end
  end
  return path
end
end
