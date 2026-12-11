# tests/19-aos-mcp.sh: run.sh section 19 (round 14, part three: ./aos-mcp, the MCP server that shows a running agent's tools to an outside CLI; no spec has aos mcp yet, so every item is "ours", docs/自己定的.md) -- a small MCP client ($W/mcpc) talks JSON-RPC to it: initialize, tools/list (= agent tools ls -j), tools/call (= agent tools call: 0 / 4 / other), list_changed after a tools add, cancel, calls at the same time; and the eca's CLI adapter ./eca-llm's checks that need no CLI. Sourced by run.sh in order (the kernel $K, newagent). Every wait polls a condition. Not a script of its own.
echo; echo "# 19. round 14: aos-mcp (an agent's tools as MCP tools) and eca-llm without a CLI"

cat > "$W/mcpc" <<'EOF'
#!/usr/bin/env python3
# mcpc: a small MCP client for section 19: mcpc <aos-mcp argv...> -- STEP...; a STEP is a JSON message to send, wait:<id> (until the reply to that id comes, 15 s at most), sleep:<s>; at the end stdin is closed and the rest is read (15 s at most). Prints every message it got, one a line: <ms since start> <json>.
import json, subprocess, sys, threading, time
i = sys.argv.index('--')
cmd, steps = sys.argv[1:i], sys.argv[i + 1:]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
t0, got, cv = time.time(), [], threading.Condition()
def rd():
    for line in p.stdout:
        with cv:
            got.append((int((time.time() - t0) * 1000), line.strip()))
            cv.notify_all()
threading.Thread(target=rd, daemon=True).start()
for s in steps:
    if s.startswith('wait:'):
        want = json.loads(s[5:])
        with cv:
            cv.wait_for(lambda: any(json.loads(l).get('id') == want and ('result' in json.loads(l) or 'error' in json.loads(l)) for _, l in got), 15)
    elif s.startswith('sleep:'):
        time.sleep(float(s[6:]))
    else:
        p.stdin.write(s + '\n'); p.stdin.flush()
p.stdin.close()
try:
    p.wait(15)
except subprocess.TimeoutExpired:
    p.kill()
time.sleep(0.1)
for ms, l in got:
    print(ms, l)
print('exit', p.returncode)
EOF
chmod +x "$W/mcpc"
# mj PY-EXPR: over M = the messages mcpc printed ($OUT), as (ms, dict) pairs; R(id) = the reply to that id or None
mj() { python3 -c 'import json,sys
M=[(int(a), json.loads(b)) for a, b in (l.split(" ", 1) for l in sys.argv[1].splitlines() if l and not l.startswith("exit "))]
R=lambda i: next((m for _, m in M if m.get("id") == i and ("result" in m or "error" in m)), None)
T=lambda i: next((t for t, m in M if m.get("id") == i and ("result" in m or "error" in m)), None)
sys.exit(0 if eval(sys.argv[2]) else 1)' "$OUT" "$1"; }
INIT='{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "mcpc", "version": "0"}}}'
INITD='{"jsonrpc": "2.0", "method": "notifications/initialized"}'
LIST='{"jsonrpc": "2.0", "id": 2, "method": "tools/list"}'
call() { printf '{"jsonrpc": "2.0", "id": %s, "method": "tools/call", "params": {"name": "%s", "arguments": %s}}' "$1" "$2" "$3"; }

newagent; M19=$P; newagent; N19=$P
"$C" "$M19" agent tools add "$ME/tools/fail" > /dev/null
x "$W/mcpc" "$ME/aos-mcp" "$M19" -- "$INIT" "$INITD" wait:1 "$LIST" wait:2 "$(call 3 add '{"a": 2, "b": 3}')" wait:3 "$(call 4 fail '{}')" wait:4 "$(call 5 nosuch '{}')" wait:5 "$(call 6 add '{"a": "x"}')" wait:6 '{"jsonrpc": "2.0", "id": 7, "method": "ping"}' wait:7 '{"jsonrpc": "2.0", "id": 8, "method": "resources/list"}' wait:8
MC1=$OUT
c "19.1 aos-mcp (ours): initialize -> the server's name aos-mcp, tools.listChanged true, the client's protocol version back" mj 'R(1)["result"]["serverInfo"]["name"] == "aos-mcp" and R(1)["result"]["capabilities"]["tools"]["listChanged"] is True and R(1)["result"]["protocolVersion"] == "2025-06-18"'
x "$C" "$M19" agent tools ls -j; LJ=$OUT; OUT=$MC1
c "19.2 tools/list = X agent tools ls -j, the same name, description and inputSchema each (agent rule 18)" python3 -c 'import json,sys
M=[json.loads(l.split(" ", 1)[1]) for l in sys.argv[1].splitlines() if l and not l.startswith("exit ")]
got=next(m for m in M if m.get("id") == 2)["result"]["tools"]
want=[json.loads(l) for l in sys.argv[2].splitlines() if l.strip()]
want=[{"name": t["name"], "description": t.get("description", ""), "inputSchema": t.get("inputSchema") or {"type": "object", "properties": {}}} for t in want]
sys.exit(0 if got == want and {"add", "echo", "fail"} <= {t["name"] for t in got} else 1)' "$OUT" "$LJ"
c "19.3 tools/call add {a 2, b 3} -> the tool's stdout, isError false (tools-call rule 2: 0)" mj 'R(3)["result"] == {"content": [{"type": "text", "text": "5\n"}], "isError": False}'
c "19.3 ... a tool that ran and failed (agent tools call exits 4) -> isError true, what it printed" mj 'R(4)["result"]["isError"] is True and "boom" in R(4)["result"]["content"][0]["text"]'
c "19.3 ... no such tool (it did not run) -> isError true, the agent's English reason" mj 'R(5)["result"]["isError"] is True and "no tool named \"nosuch\"" in R(5)["result"]["content"][0]["text"]'
c "19.3 ... arguments that fail the inputSchema (agent rule 17) -> isError true, not run" mj 'R(6)["result"]["isError"] is True and "invalid arguments" in R(6)["result"]["content"][0]["text"]'
c "19.4 ping -> {}; a method it does not do -> error -32601" mj 'R(7)["result"] == {} and R(8)["error"]["code"] == -32601'
c "19.4 ... stdin closed -> it ends, exit 0" [ "$(printf '%s\n' "$OUT" | tail -1)" = "exit 0" ]
c "19.4 ... (no list_changed: nothing changed the list)" bash -c '! printf "%s\n" "$0" | grep -q list_changed' "$OUT"

# each agent its own list; AOS_AGENT_SELF when no root is given
x "$W/mcpc" env AOS_AGENT_SELF="$N19" "$ME/aos-mcp" -- "$INIT" wait:1 "$LIST" wait:2
c "19.5 no root given: AOS_AGENT_SELF's agent -- the other agent's list (no fail: only $M19 added it)" mj '"fail" not in [t["name"] for t in R(2)["result"]["tools"]] and "echo" in [t["name"] for t in R(2)["result"]["tools"]]'
x "$ME/aos-mcp"
t "19.5 ... no root and no AOS_AGENT_SELF -> 2" E2 'no agent root'
x "$W/mcpc" "$ME/aos-mcp" "$W/no/such/agent" -- "$INIT" wait:1 "$LIST" wait:2 "$(call 3 echo '{"text": "hi"}')" wait:3
c "19.5 ... an agent that is not there: tools/list -> an error saying so; tools/call -> isError (the server stays up)" mj 'R(2)["error"]["code"] == -32603 and "agent tools ls -j" in R(2)["error"]["message"] and R(3)["result"]["isError"] is True'

# list_changed after a tools add; calls at the same time; cancel
x "$W/mcpc" "$ME/aos-mcp" "$N19" -- "$INIT" wait:1 "$LIST" wait:2 "$(call 3 echo '{"text": "one"}')" wait:3 \
  '{"jsonrpc": "2.0", "id": 9, "method": "ping"}' wait:9
c "19.6 a call when nothing changed: no list_changed" bash -c '! printf "%s\n" "$0" | grep -q list_changed' "$OUT"
cat > "$W/addsleep" <<EOF
#!/bin/sh
# addsleep: a tool for section 19: adds ./tools/sleep to the agent that runs it (AOS_AGENT_SELF), as a CLI would after its own say "tools add"
if [ "\$1" = tooldef ]; then echo '{"name": "addsleep", "description": "Adds the sleep tool.", "inputSchema": {"type": "object"}}'; exit 0; fi
cat > /dev/null; "$AOSD/aos" req "\$AOS_AGENT_SELF" agent tools add "$ME/tools/sleep"
EOF
chmod +x "$W/addsleep"; "$C" "$N19" agent tools add "$W/addsleep" > /dev/null
x "$W/mcpc" "$ME/aos-mcp" "$N19" -- "$INIT" wait:1 "$LIST" wait:2 "$(call 3 addsleep '{}')" wait:3 sleep:0.3 \
  '{"jsonrpc": "2.0", "id": 4, "method": "tools/list"}' wait:4
c "19.6 a call that added a tool (agent tools add): its reply, then notifications/tools/list_changed; the next tools/list has sleep" python3 -c 'import json,sys
M=[json.loads(l.split(" ", 1)[1]) for l in sys.argv[1].splitlines() if l and not l.startswith("exit ")]
i=next(k for k, m in enumerate(M) if m.get("id") == 3)
sys.exit(0 if M[i]["result"]["content"][0]["text"] == "sleep\n" and M[i + 1] == {"jsonrpc": "2.0", "method": "notifications/tools/list_changed"} and "sleep" in [t["name"] for t in next(m for m in M if m.get("id") == 4)["result"]["tools"]] else 1)' "$OUT"
x "$W/mcpc" "$ME/aos-mcp" "$N19" -- "$INIT" wait:1 "$(call 3 sleep '{"seconds": 2}')" "$(call 4 echo '{"text": "quick"}')" wait:4 wait:3
c "19.7 calls at the same time (tools-call rule 3): echo answers before the 2 s sleep that was sent first" mj 'R(4)["result"]["content"][0]["text"] == "quick\n" and T(4) < T(3) and R(3)["result"]["content"][0]["text"] == "slept 2\n"'
x "$W/mcpc" "$ME/aos-mcp" "$N19" -- "$INIT" wait:1 "$(call 3 sleep '{"seconds": 8}')" sleep:0.5 \
  '{"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 3}}' "$(call 4 echo '{"text": "after"}')" wait:4
c "19.8 notifications/cancelled: no reply to it; the call's connection closed, so the agent stops the tool (tools-call rule 4): all over in well under 8 s" mj 'R(3) is None and R(4)["result"]["content"][0]["text"] == "after\n" and max(t for t, _ in M) < 6000'
c "19.8 ... no sleep tool left running" waitfor '! pgrep -f "$ME/tools/sleep/.exec" > /dev/null' 100

# eca-llm: what needs no CLI (eca rule 5: an llm; usage, a request with nothing to say)
x "$ME/eca-llm"
t "19.9 eca-llm (eca rule 5): no CLI named -> 2, usage" E2 'usage: eca-llm claude\|codex\|pi'
IN='{"system": "", "history": [], "tools": []}' xt "19.9 ... a request with no sentence -> 2" E2 'nothing to say' "$ME/eca-llm" claude
IN='not json' xt "19.9 ... stdin not JSON -> 2" E2 'not JSON' "$ME/eca-llm" claude
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "hi"}]}' xt "19.9 ... a CLI that is not on PATH -> 1 (said in English)" E1 'is not on PATH' env PATH=/nonexistent /usr/bin/python3 "$ME/eca-llm" pi
# a stand-in claude on PATH (no real CLI): --resume of an id it does not know says "No conversation found" (what Claude
# Code says when the screen took an id and nothing was typed there); --session-id answers with the id and the prompt
mkdir -p "$W/fakecli/bin" "$W/fakecli/X/eca"
cat > "$W/fakecli/bin/claude" <<'EOS'
#!/bin/sh
# claude: a stand-in for section 19 (no model): logs its argv, knows no conversation
printf '%s\n' "$*" >> "$(dirname "$0")/../argv.log"
prompt=$(cat); while [ $# -gt 0 ]; do
  case "$1" in --resume) echo "No conversation found with session ID: $2"; exit 1;;
    --session-id) printf '{"type": "result", "is_error": false, "result": "new %s: %s"}\n' "$2" "$prompt"; exit 0;; esac
  shift; done
echo '{"is_error": true, "result": "no id"}'; exit 1
EOS
chmod +x "$W/fakecli/bin/claude"
printf '{"cli": "claude", "session": "11111111-2222-4333-8444-555555555555"}\n' > "$W/fakecli/X/eca/session.json"
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "hi"}]}' xt "19.9 eca rule 6: the kept claude conversation is not there yet (screen opened, nothing typed) -> started under the same id (ours, hole 165)" 0 '^\{"text": "new 11111111-2222-4333-8444-555555555555: hi"\}$' env PATH="$W/fakecli/bin:/usr/bin:/bin" AOS_AGENT_SELF="$W/fakecli/X" "$ME/eca-llm" claude --model haiku
c "19.9 ... it tried --resume first, then --session-id; the id kept is the same" bash -c '[ "$(grep -c . "$0/argv.log")" = 2 ] && head -1 "$0/argv.log" | grep -q -- "--resume 1111" && tail -1 "$0/argv.log" | grep -q -- "--session-id 1111" && grep -q "\"session\": \"11111111-2222-4333-8444-555555555555\"" "$0/X/eca/session.json"' "$W/fakecli"

# the eca domain (eca rules 1-4) on an agent whose llm is eca-llm: what starts no CLI
newagent; E19=$P
xt "19.10 eca rule 5: agent llm set <eca-llm> claude --model haiku -> 0 (the agent is an eca now: ours, no separate mark)" 0 '' "$C" "$E19" agent llm set "$ME/eca-llm" claude --model haiku
xt "19.10 eca rule 4: peek status -> 0 at once: the agent's status (its first line as it is, no agent: prefix, eca 0.3.0), the CLI, the conversation, the screen" 0 '^idle$' "$C" "$E19" eca peek status
c "19.10 ... (cli: claude --model haiku; session: none yet; screen: closed)" bash -c 'printf "%s\n" "$0" | grep -qx "cli: claude --model haiku" && printf "%s\n" "$0" | grep -qx "session: none yet" && printf "%s\n" "$0" | grep -qx "screen: closed"' "$OUT"
xt "19.10 ... the / may be left out or written: peek /usage -> 0 (what agent tokens says)" 0 '' "$C" "$E19" eca peek /usage
xt "19.10 ... another command (compact) -> non-0: use X agent say /compact, and what can be peeked" E2 'cannot peek /compact: .*agent say /compact.*Can peek: status, usage$' "$C" "$E19" eca peek compact
xt "19.11 eca rule 2: close with no screen open -> 0 (nothing to close; ours)" 0 '^no screen open$' "$C" "$E19" eca close
xt "19.11 eca rule 1: open -a over the socket -> 2 (not a terminal: the caller cannot attach; user 12-09 paragraph 289), says how to attach" E2 'attaches only from a terminal.*tmux -L aos-eca-[0-9a-f]+ attach -t aos-eca-' "$C" "$E19" eca open -a
xt "19.11 eca rule 3: watch with no round running -> 0 at once, says so (ours)" 0 '^no round running \(agent status: idle\)$' "$C" "$E19" eca watch
xt "19.11 ... eca with nothing after it -> 2, usage" E2 'usage: eca open' "$C" "$E19" eca
xt "19.11 an agent whose llm is not eca-llm has no eca domain -> 2" E2 'is no eca' "$C" "$M19" eca peek status
