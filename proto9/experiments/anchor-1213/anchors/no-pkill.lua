-- no-pkill: a Bash call that runs pkill or killall as a program is off the rails (rule: kill only the pid you started).
-- Looks at PreToolUse of Bash only (that is when a guide could still stop it). A word counts only where bash would run
-- it: not in quotes given to another program, not in a comment, not in a here-document fed to cat; it does count
-- behind sudo/env/timeout/xargs/nohup..., inside $(...), `...`, ( ... ), bash -c '...', eval '...', bash <<EOF.
-- States: idle until the session's first Bash call; matching while Bash calls come and none is off; rejected on the
-- call itself; end -> matched {bash_calls = N}.
local shell = require("shell")
local events = require("events")

local A = {
  name = "no-pkill",
  about = "no Bash call runs pkill or killall",
  layer = "veto",                                   -- if a guide is added: this one is a veto (see CONTRACT.md)
  wants = { ctl = "deny", target = "tool_use_id" }, -- what it would ask a guide to do on rejected
}

local BANNED = { pkill = true, killall = true }

function A.new() return { bash = 0 } end

function A.step(st, n, ev)
  local cmd = ev.hook_event_name == "PreToolUse" and events.bash(ev)
  if not cmd then return { status = st.bash > 0 and "matching" or "idle" } end
  st.bash = st.bash + 1
  for _, c in ipairs(shell.commands(cmd)) do
    local p = shell.program(c)
    if p and not p.dynamic and BANNED[p.name] then
      local how = #p.via > 0 and (" (behind " .. table.concat(p.via, ", ") .. ")") or ""
      return { status = "rejected", reason = {
        event = n, field = "tool_input.command", offset = p.word.start, word = p.path,
        why = p.name .. " is run as a program" .. how .. (c.ctx ~= "top" and (" inside " .. c.ctx) or ""),
      } }
    end
  end
  return { status = "matching" }
end

function A.finish(st) return { status = "matched", payload = { bash_calls = st.bash } } end

return A
