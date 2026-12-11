# test-kind.sh: section 10 of test.sh (sourced, uses its ic, want, x, W, T): iface-check check by kind (iface-check rules 9-11) -- registration first, real read-only calls only when not registered (user 12-10 part 342, question 2 "C").
echo "# 10. check by kind: registration first, then read-only calls"
K=$W/kind; mkdir -p "$K"
fake "$K/a"
ic iface check agent "$K/a"; want "10.1 a folder answering agent status with idle -> agent, ok" 0 '^ok$'
[ "$(cat "$K/a.called")" = "agent status" ] && ok "10.2 ... it made only that call" || no "10.2" "$(cat "$K/a.called")"
ic iface check kernel "$K/a"; want "10.3 ... kernel ls exits 0 -> kernel, ok" 0 '^ok$'
ic iface check eca "$K/a"; want "10.4 ... eca ext ls exits 1 -> not of kind eca, 1, says the call" 1 "^$K/a: not of kind eca \(\`eca ext ls\` answered exit 1: unknown call"
fake "$K/b" hello; ic iface check agent "$K/b"; want "10.5 agent status answering hello -> 1, wants idle, busy..." 1 "not of kind agent .*'hello'; want one of idle, busy, paused, stopping"
AOS_PROC_SELF=/x AOS_AGENT_SELF=/y ic iface check agent "$K/a"; want "10.6 a request carries no env: still ok with AOS_PROC_SELF, AOS_AGENT_SELF set" 0 '^ok$'
# "via": "exec": a temporary kind in a copy of this checker (kinds/ sits next to it); its calls run the target (aos exec)
PX=$W/pyx; mkdir -p "$PX"; cp -R "$HERE"/. "$PX"/; rm -rf "$PX/__pycache__"
printf '{"via": "exec", "how": "runs it", "calls": [["agent", "status"]], "first-line": ["idle"]}' > "$PX/kinds/runs.json"
printf '{"how": "no via", "calls": [["agent", "status"]]}' > "$PX/kinds/novia.json"
mkdir -p "$K/ex"; printf '#!/bin/sh\nenv > "%s/ex.env"\n[ "$*" = "agent status" ] && echo idle\n' "$K" > "$K/ex/.exec"; chmod +x "$K/ex/.exec"
px() { OUT=$(AOS_PROC_SELF=/x AOS_AGENT_SELF=/y HOME="$W/home" "$PX/iface-check" "$@" 2>"$W/stderr"); RC=$?; ERR=$(cat "$W/stderr"); }
px iface check runs "$K/ex"; want "10.6a \"via\": \"exec\" runs the target (a folder with .exec) with the call as its argv -> ok" 0 '^ok$'
grep -q '^AOS_PROC_SELF=\|^AOS_AGENT_SELF=' "$K/ex.env" && no "10.6b the run carries AOS_PROC_SELF or AOS_AGENT_SELF" "$(grep '^AOS_' "$K/ex.env")" || ok "10.6b ... without AOS_PROC_SELF, AOS_AGENT_SELF (iface-check rule 6)"
px iface check runs "$K/none"; want "10.6c via exec, a target not there -> 1, missing" 1 "^$K/none: missing\$"
mkdir -p "$K/noex"; px iface check runs "$K/noex"; want "10.6d via exec, nothing to run there -> 1, nothing answers" 1 'not of kind runs'
px iface check novia "$K/ex"; want "10.6e a kind without \"via\" -> 2" 2 '^error: .*"via" must be "req" or "exec"'
fake "$K/r"; printf '{"meta": "meta.json"}' > "$K/r/.aosm"; printf '{"ext": ["agent", "kernel"]}' > "$K/r/meta.json"
ic iface check agent "$K/r"; want "10.7 registered: meta.json \"ext\" lists agent -> ok" 0 '^ok$'
[ ! -e "$K/r.called" ] && ok "10.8 ... and nothing was called" || no "10.8" "$(cat "$K/r.called")"
ic iface check eca "$K/r"; want "10.9 not listed (eca) -> the real call; it fails -> 1" 1 'not of kind eca'
[ "$(cat "$K/r.called" 2>/dev/null)" = "eca ext ls" ] && ok "10.10 ... that call was made" || no "10.10" "$(cat "$K/r.called" 2>/dev/null)"
mkdir -p "$K/reg"; printf '{"meta": "m/x.json"}' > "$K/reg/.aosm"; mkdir "$K/reg/m"; printf '{"ext": ["kernel"]}' > "$K/reg/m/x.json"
ic iface check kernel "$K/reg"; want "10.11 registered, nothing callable there -> ok by the registration (user 342: registered counts)" 0 '^ok$'
ic iface check agent "$K/reg"; want "10.12 not registered, nothing callable -> 1, nothing answers" 1 "^$K/reg: not of kind agent \(not registered, and nothing there answers \`agent status\`\)"
fake "$K/bad"; printf 'not json' > "$K/bad/.aosm"; ic iface check agent "$K/bad"; want "10.13 a .aosm that is no JSON -> as not registered: the real call" 0 '^ok$'
fake "$K/s"; printf '{"meta": {"agent": "meta.json"}}' > "$K/s/.aosm"; printf '{"ext": ["agent"]}' > "$K/s/meta.json"
ic iface check agent "$K/s"; [ "$RC" = 0 ] && [ -s "$K/s.called" ] && ok "10.14 \"meta\" an object (not ext-common's string) -> not registered: the real call" || no "10.14" "rc=$RC $OUT"
echo idle > "$K/plain"; ic iface check agent "$K/plain"; want "10.15 a plain file (takes no requests) -> 1" 1 'nothing there answers'
mkdir -p "$K/deep/agent"; echo busy > "$K/deep/agent/status"; ic iface check agent "$K/deep"; want "10.16 X/agent/status a plain file: no request goes to X, so nothing answers -> 1" 1 'nothing there answers'
ic iface check agent "$K/none"; want "10.17 a target not there -> 1, missing" 1 "^$K/none: missing\$"
ic iface check --run=no agent "$K/a"; want "10.18 --run=no with a kind -> 2" 2 '^error: .*--run=no'
ic iface readonly rm agent status
ic iface check agent "$K/a"; want "10.19 agent status off readonly, not registered -> 2, names the call" 2 '^error: .*`agent status`.*not on readonly'
ic iface check agent "$K/r"; want "10.20 ... registered -> ok, no call needed" 0 '^ok$'
ic iface readonly add agent status
fake "$K/slow" SLEEP
ic iface check -t 0.5 agent "$K/slow"; want "10.21 a call past the deadline -> 2, timed out" 2 '^error: timed out'
# over a .sock: one answering with the trailer, one without
SV=$W/sv.py
cat > "$SV" <<'EOF'
import os, socket, sys
p, reply = sys.argv[1], sys.argv[2].encode().decode("unicode_escape").encode("latin-1")
s = socket.socket(socket.AF_UNIX); s.bind(p); s.listen(4)
open(p + ".up", "w").close()
while True:
    c, _ = s.accept(); line = b""
    while not line.endswith(b"\n"):
        b = c.recv(4096)
        if not b: break
        line += b
    with open(p + ".got", "ab") as fh: fh.write(line)
    c.sendall(reply); c.close()
EOF
mkdir -p "$K/sk" "$K/sn"
python3 "$SV" "$K/sk/.sock" 'paused\n\0exit 0\n' & S1=$!
python3 "$SV" "$K/sn/.sock" 'idle\n' & S2=$!
for _ in $(seq 50); do [ -e "$K/sk/.sock.up" ] && [ -e "$K/sn/.sock.up" ] && break; sleep 0.1; done
ic iface check agent "$K/sk"; want "10.22 over .sock: paused and the trailer \\0exit 0 -> agent" 0 '^ok$'
[ "$(cat "$K/sk/.sock.got")" = "agent status" ] && ok "10.23 ... the call went as one line: agent status" || no "10.23" "$(cat "$K/sk/.sock.got")"
ic iface check agent "$K/sn"; want "10.24 over .sock without the trailer -> 2, cannot tell (rule 10)" 2 '^error: .*without its trailer'
kill $S1 $S2 $PIDS 2>/dev/null; wait $S1 $S2 $PIDS 2>/dev/null
