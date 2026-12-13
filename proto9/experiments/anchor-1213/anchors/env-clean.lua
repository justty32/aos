-- env-clean: a subagent's Bash call that starts an aos agent (or anything that talks to an aos tree or a Claude Code
-- messaging socket) must first clear AOS_* and the CLAUDE_CODE_* session variables in the same call (rule: wf/ws/main/
-- notes.md "先 unset CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_SESSION_ID 並清 AOS_*"; each Bash call is a new shell,
-- so an unset in an earlier call does not count).
-- Looks at PreToolUse of Bash from a subagent (agent_id set; see SCOPE). One call = one segment:
--   no trigger -> idle; trigger and every name cleared before it -> matched {trigger, offset, cleared};
--   trigger with a name not cleared -> rejected at the trigger word, saying which names. end -> matched {checked = N}.
local shell = require("shell")
local events = require("events")

local A = {
  name = "env-clean",
  about = "a subagent's Bash call that starts an aos agent first clears AOS_* and CLAUDE_CODE_* session vars",
  layer = "veto",
  wants = { ctl = "deny", target = "tool_use_id" },
}

A.SCOPE = "subagent"   -- "subagent": only calls with agent_id; "all": the main agent too

-- programs that start an aos agent or reach an aos tree / a messaging socket (basename of the program word)
A.TRIGGERS = {
  aos = true,              -- any aos command: with a leaked AOS_HOME it reads or writes the wrong tree
  ["eca-llm"] = true, ["eca.sh"] = true, ["eca-attach"] = true, ["eca-a2a-hook"] = true, ["eca-usage"] = true,
  ["llm-kernel"] = true, ["tracks-llm"] = true, ["human-llm"] = true, ["agent-src"] = true, ["aos-mcp"] = true,
  claude = true, codex = true,   -- real CLIs: pick up CLAUDE_CODE_MESSAGING_SOCKET of the session that ran them
}
-- generic names that count only when the program path (joined onto cwd) lies in the agent-1207 prototype
A.TRIGGERS_IN = { kernel = "agent-1207", ["run.sh"] = "agent-1207", ["real.sh"] = "agent-1207" }

-- what must be cleared: "AOS*" means every variable whose name starts with AOS (only a pattern clears it: unset of
-- $(env | grep ... AOS ...), a for loop over such a list, or env -i); the others by name (or env -i, env -u NAME)
A.MUST = { "AOS*", "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_SESSION_ID" }

local function pattern_word(w) -- a word like $(env | grep -o '^AOS[0-9A-Z_]*') : lists every AOS variable
  return w.subst and w.raw:find("env", 1, true) and w.raw:find("AOS", 1, true)
end

-- what the commands before `target` cleared for it: set of names, "AOS*" for the pattern, "*" for everything
local function cleared_for(cmds, target, p)
  local got = {}
  if p.env.clear_all then got["*"] = "env -i" end
  for name in pairs(p.env.unset) do got[name] = "env -u" end
  local up = target.parent                -- env -i bash -c '...': what the launching command cleared reaches inside
  while up do
    local q = shell.program(up)
    if q and q.env.clear_all then got["*"] = "env -i (on the enclosing " .. q.name .. ")" end
    if q then for name in pairs(q.env.unset) do got[name] = got[name] or "env -u (on the enclosing " .. q.name .. ")" end end
    up = up.parent
  end
  local loopvar = {}  -- for V in $(env | grep AOS...)
  for _, c in ipairs(cmds) do
    if c.index >= target.index then break end
    local words = {}
    for _, w in ipairs(c.words) do if not w.redir then words[#words + 1] = w end end
    if words[1] and words[1].text == "for" and words[2] and words[3] and words[3].text == "in" then
      for j = 4, #words do if pattern_word(words[j]) then loopvar[words[2].text] = true end end
    end
    local q = shell.program(c)
    if q and q.name == "unset" and shell.reaches(c, target) then
      for _, a in ipairs(q.args) do
        local v = a.raw:match('^"?%${?([%a_][%w_]*)}?"?$')
        if pattern_word(a) then got["AOS*"] = "unset $(env|grep AOS)"
        elseif v and loopvar[v] then got["AOS*"] = "for loop over env|grep AOS"
        elseif a.text:sub(1, 1) ~= "-" then got[a.text] = "unset" end
      end
    end
  end
  return got
end

local function is_trigger(p, cwd)
  if p.dynamic then return false end
  if A.TRIGGERS[p.name] then return true end
  local inside = A.TRIGGERS_IN[p.name]
  if inside then
    local full = events.join(cwd or "", p.path)
    return full:find("/" .. inside .. "/", 1, true) ~= nil
  end
  return false
end

function A.new() return { checked = 0 } end

function A.step(st, n, ev)
  local cmd = ev.hook_event_name == "PreToolUse" and events.bash(ev)
  if not cmd or (A.SCOPE == "subagent" and not events.subagent(ev)) then return { status = "idle" } end
  local cmds = shell.commands(cmd)
  local seen = nil
  for _, c in ipairs(cmds) do
    local p = shell.program(c)
    if p and is_trigger(p, ev.cwd) then
      st.checked = st.checked + 1
      local got = cleared_for(cmds, c, p)
      local missing, how = {}, {}
      for _, name in ipairs(A.MUST) do
        local by = got["*"] or got[name]
        if by then how[#how + 1] = name .. " by " .. by else missing[#missing + 1] = name end
      end
      if #missing > 0 then
        local hint = ""
        if missing[1] == "AOS*" then
          local named = {}
          for k in pairs(got) do if k:sub(1, 3) == "AOS" and k ~= "AOS*" then named[#named + 1] = k end end
          table.sort(named)
          if #named > 0 then hint = " (" .. table.concat(named, ", ") .. " cleared by name only; other AOS* may leak)" end
        end
        return { status = "rejected", reason = {
          event = n, field = "tool_input.command", offset = p.word.start, word = p.path,
          why = p.name .. " runs without clearing " .. table.concat(missing, ", ") .. " first in this call" .. hint,
        } }
      end
      seen = seen or { trigger = p.path, offset = p.word.start, cleared = how }
    end
  end
  if seen then return { status = "matched", payload = seen } end
  return { status = "idle" }
end

function A.finish(st) return { status = "matched", payload = { checked = st.checked } } end

return A
