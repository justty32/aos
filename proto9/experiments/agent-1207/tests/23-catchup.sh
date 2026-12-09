# tests/23-catchup.sh: run.sh section 23 (12-09 catch-up, line p9-catchup-1209): tooldef rule 1 names on both sides (agent tools add --name, ./aos-mcp leaves a bad name out) and tests/shell.sh (the aoscall shell; its own pty, needs zsh) run from here with its items counted in; sourced by run.sh in order (the kernel $K, newagent). Not a script of its own.
echo; echo "# 23. catch-up: tooldef names on both sides, the aoscall shell"

# --- tooldef rule 1: the name sent to the model is 1-64 of A-Z a-z 0-9 _ -, also when tools add gives it with --name ---
newagent; A23=$P
waitfor '[ -S "$A23/.sock" ]' 200
xt "23.1 tooldef rule 1: agent tools add --name 'bad name' -> 2 (the registered name is the one sent to the model)" E2 'A-Z a-z 0-9' "$C" "$A23" agent tools add --name 'bad name' "$ME/tools/echo"
xt "23.1 ... --name of 65 characters -> 2" E2 'A-Z a-z 0-9' "$C" "$A23" agent tools add --name "$(printf 'a%.0s' $(seq 65))" "$ME/tools/echo"
xt "23.1 ... --name of 64 characters with _ and - -> 0" 0 '' "$C" "$A23" agent tools add --name "ok_23-$(printf 'b%.0s' $(seq 58))" "$ME/tools/echo"
xt "23.1 ... it is listed under that name" 0 "^ok_23-b{58}${TAB}" "$C" "$A23" agent tools ls
x "$C" "$A23" agent tools ls; c "23.1 ... and the bad ones were not added" bash -c '! printf "%s\n" "$0" | grep -q -e "^bad" -e "^aaaa"' "$OUT"
"$C" "$K" kernel rm --kill "$(basename "$A23")" > /dev/null

# --- aos-mcp: a name the agent gives that is not tooldef's leaves that tool out (a stand-in X whose tools ls -j has one) ---
mkdir -p "$W/fx23"
cat > "$W/fx23/.exec" <<'EOF'
#!/bin/sh
# .exec: a stand-in agent root for section 23: "agent tools ls -j" lists one good and two bad names
if [ "$*" = "agent tools ls -j" ]; then
  echo '{"name": "good_1", "description": "ok", "inputSchema": {"type": "object"}}'
  echo '{"name": "bad name", "description": "blank", "inputSchema": {"type": "object"}}'
  echo '{"name": "", "description": "empty", "inputSchema": {"type": "object"}}'
  exit 0
fi
echo "error: fx23: $*"; exit 1
EOF
chmod +x "$W/fx23/.exec"
OUT=$(timeout -k 2 30 "$W/mcpc" "$ME/aos-mcp" "$W/fx23" -- "$INIT" "$INITD" wait:1 "$LIST" wait:2 2> "$W/fx23.err"); RC=$?
c "23.2 aos-mcp: tools/list gives only the tool whose name is 1-64 of A-Z a-z 0-9 _ - (good_1)" mj '[t["name"] for t in R(2)["result"]["tools"]] == ["good_1"]'
c "23.2 ... and says on stderr which it left out (aos-mcp: warning:)" bash -c '[ "$(grep -c "^aos-mcp: warning: tool .* left out" "$0")" = 2 ]' "$W/fx23.err"

# --- tests/shell.sh: the aoscall shell, run as its own script (it makes its own pty; no terminal needed, zsh is) ---
SH23=$(SHELL_SH_SCRATCH=$W/sh23 bash "$ME/tests/shell.sh" "$ME" 2>&1); RC=$?
printf '%s\n' "$SH23" | grep -e '^PASS ' -e '^FAIL ' -e '^SKIP' -e '^note:' | sed 's/^\(PASS\|FAIL\) /\1 23.3 shell.sh /'
N23P=$(printf '%s\n' "$SH23" | grep -c '^PASS '); N23F=$(printf '%s\n' "$SH23" | grep -c '^FAIL ')
PASS=$((PASS + N23P)); FAIL=$((FAIL + N23F))
c "23.4 tests/shell.sh ran to its end (exit $RC, its TOTAL line: $(printf '%s\n' "$SH23" | grep '^TOTAL' | head -1))" bash -c '[ "$0" = 0 ] && printf "%s\n" "$1" | grep -q "^TOTAL: [0-9]* PASS, 0 FAIL"' "$RC" "$SH23"
