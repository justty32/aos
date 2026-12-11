# tests/23-catchup.sh: run.sh section 23 (12-09 catch-up, line p9-catchup-1209): tooldef rule 1 names on both sides (agent tools add --name, ./aos-mcp leaves a bad name out); the shell-mode tests are in proto9/aos/test.sh now; sourced by run.sh in order (the kernel $K, newagent). Not a script of its own.
echo; echo "# 23. catch-up: tooldef names on both sides"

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
cat > "$W/fx23.py" <<'EOF'
# fx23.py: a stand-in agent root for section 23 (a .sock server): "agent tools ls -j" lists one good and two bad names
import socket, sys
s = socket.socket(socket.AF_UNIX); s.bind(sys.argv[1]); s.listen(5)
LIST = (b'{"name": "good_1", "description": "ok", "inputSchema": {"type": "object"}}\n'
        b'{"name": "bad name", "description": "blank", "inputSchema": {"type": "object"}}\n'
        b'{"name": "", "description": "empty", "inputSchema": {"type": "object"}}\n')
while True:
    c, _ = s.accept()
    d = b''
    while not d.endswith(b'\n'):
        b = c.recv(4096)
        if not b:
            break
        d += b
    if d.split(b'\n')[0] == b'agent tools ls -j':
        c.sendall(LIST + b'\0exit 0\n')
    else:
        c.sendall(b'error: fx23: ' + d.strip() + b'\n\0exit 1\n')
    c.close()
EOF
python3 -B "$W/fx23.py" "$W/fx23/.sock" & FX23=$!; BG+=("$FX23")
waitfor '[ -S "$W/fx23/.sock" ]' 100
OUT=$(timeout -k 2 30 "$W/mcpc" "$ME/aos-mcp" "$W/fx23" -- "$INIT" "$INITD" wait:1 "$LIST" wait:2 2> "$W/fx23.err"); RC=$?
c "23.2 aos-mcp: tools/list gives only the tool whose name is 1-64 of A-Z a-z 0-9 _ - (good_1)" mj '[t["name"] for t in R(2)["result"]["tools"]] == ["good_1"]'
c "23.2 ... and says on stderr which it left out (aos-mcp: warning:)" bash -c '[ "$(grep -c "^aos-mcp: warning: tool .* left out" "$0")" = 2 ]' "$W/fx23.err"

# (the interactive shell tests that were run from here moved to proto9/aos/test.sh, with the aos command)
kill "$FX23" 2>/dev/null; wait "$FX23" 2>/dev/null
