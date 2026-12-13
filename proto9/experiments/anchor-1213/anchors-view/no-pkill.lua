-- no-pkill (view version): no step runs pkill or killall. Reads only the step's `ran` (eca-steps-view already told the
-- words run as programs from data). Every Bash step counts once, whatever its status (a step seen only after it ran,
-- post-only, too). A step the view could not read (unknown) is counted, not judged. end -> matched {bash_calls, unknown}.
local view = require("view")
local A = { name = "no-pkill", about = "no step runs pkill or killall (view: ran)", layer = "veto",
  wants = { ctl = "deny", target = "tool_use_id" } }
local BANNED = { pkill = true, killall = true }

function A.new() return { bash = 0, unknown = 0 } end

function A.step(st, n, s)
  if s.tool ~= "Bash" then return { status = st.bash > 0 and "matching" or "idle" } end
  st.bash = st.bash + 1
  if s.unknown then st.unknown = st.unknown + 1 end
  for _, r in ipairs(view.items(s, "ran")) do
    if BANNED[r.name] then
      local how = type(r.via) == "table" and #r.via > 0 and (" (behind " .. table.concat(r.via, ", ") .. ")") or ""
      return { status = "rejected", reason = { event = n, field = "tool_input.command", offset = r.at, word = r.word,
        why = r.name .. " is run as a program" .. how .. (r["in"] and (" inside " .. r["in"]) or "") } }
    end
  end
  return { status = "matching" }
end

function A.finish(st) return { status = "matched", payload = { bash_calls = st.bash, unknown = st.unknown } } end

return A
