-- env-clean (view version): a subagent's step that runs a trigger program must have cleared AOS_* and the
-- CLAUDE_CODE_* session variables for it in the same call. Reads only `ran`: each item says what was cleared for that
-- program (`cleared`, eca-steps-view: env -i, env -u, an unset that reaches it, a for loop over env|grep). One step =
-- one segment, as the original: no trigger idle, all cleared matched, one missing rejected. end -> matched {checked}.
local view = require("view")
local A = { name = "env-clean", about = "a subagent's step that starts an aos agent clears AOS_* and CLAUDE_CODE_* first (view: ran)",
  layer = "veto", wants = { ctl = "deny", target = "tool_use_id" } }
A.SCOPE = "subagent"
A.TRIGGERS = { aos = true, ["eca-llm"] = true, ["eca.sh"] = true, ["eca-attach"] = true, ["eca-a2a-hook"] = true,
  ["eca-usage"] = true, ["llm-kernel"] = true, ["tracks-llm"] = true, ["human-llm"] = true, ["agent-src"] = true,
  ["aos-mcp"] = true, claude = true, codex = true }
A.TRIGGERS_IN = { kernel = "agent-1207", ["run.sh"] = "agent-1207", ["real.sh"] = "agent-1207" }
A.MUST = { "AOS*", "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_SESSION_ID" }

local function trigger(r, cwd)
  if A.TRIGGERS[r.name] then return true end
  local inside = A.TRIGGERS_IN[r.name]
  return inside and (r.path or view.join(cwd or "", r.word)):find("/" .. inside .. "/", 1, true) ~= nil
end

function A.new() return { checked = 0 } end

function A.step(st, n, s)
  if s.tool ~= "Bash" or (A.SCOPE == "subagent" and not view.subagent(s)) then return { status = "idle" } end
  local seen
  for _, r in ipairs(view.items(s, "ran")) do
    if trigger(r, s.cwd) then
      st.checked = st.checked + 1
      local got, missing, how, named = type(r.cleared) == "table" and r.cleared or {}, {}, {}, {}
      for k in pairs(got) do
        if k:match("^AOS.*%*$") then got["AOS*"] = got["AOS*"] or got[k] elseif k:sub(1, 3) == "AOS" then named[#named + 1] = k end
      end
      for _, name in ipairs(A.MUST) do
        local by = got["*"] or got[name]
        if by then how[#how + 1] = name .. " by " .. by else missing[#missing + 1] = name end
      end
      if #missing > 0 then
        table.sort(named)
        local hint = (missing[1] == "AOS*" and #named > 0) and (" (" .. table.concat(named, ", ") .. " cleared by name only; other AOS* may leak)") or ""
        return { status = "rejected", reason = { event = n, field = "tool_input.command", offset = r.at, word = r.word,
          why = r.name .. " runs without clearing " .. table.concat(missing, ", ") .. " first in this call" .. hint } }
      end
      seen = seen or { trigger = r.word, offset = r.at, cleared = how }
    end
  end
  if seen then return { status = "matched", payload = seen } end
  return { status = "idle" }
end

function A.finish(st) return { status = "matched", payload = { checked = st.checked } } end

return A
