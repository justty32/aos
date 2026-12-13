# tests/34j-steps-mask.sh: run.sh section 34j, part 3 (sourced by tests/34j-steps.sh; uses its SJ, HKJ, VWJ, hj, pyj):
# ./eca-steps-hook on hard input (12-13, line alt-steps-1213, the QA's E1, E2, M2, M3, M5): fast on any input (a long run
# of letters, 100 MB, deep JSON), each kind of key in README's table masked in events.jsonl and in view.jsonl, the seq
# going on when .lock is gone, a line at most 8 KiB, a FIFO in place of events.jsonl, the modes of the folder and files.
# Fake hook inputs only. Not a script.

# --- E1: fast on any input ---
XT=$SJ/T; mkdir -p "$XT"
python3 - "$ME" "$XT" > "$SJ/time-out" 2>&1 <<'PY'
import json, os, subprocess, sys, time
sys.path.insert(0, sys.argv[1]); import ecastepsmask as M
H, X = sys.argv[1] + "/eca-steps-hook", sys.argv[2]
def ev(ti, tool="Bash"):
    return json.dumps({"hook_event_name": "PreToolUse", "session_id": "s", "tool_name": tool, "tool_use_id": "t", "tool_input": ti}).encode()
big = os.path.join(X, "big.in")
with open(big, "wb") as fh:
    fh.write(b"hello world " * (100 * 1024 * 1024 // 12))
cases = [("1 MB of letters", ev({"command": "a" * (1 << 20)})), ("1 MB after \"token\": ", ev({"content": "\"token\": \"" + "a" * (1 << 20)}, "Write")),
         ("64 KB of https://a:", ev({"command": "https://a:" * 6600})), ("100 MB of text", big),
         ("30 MB of JSON", ev({"content": "x " * (15 * 1024 * 1024)}, "Write")), ("200000 strings", ev({"l": ["ab"] * 200000}, "X")),
         ("JSON 5000 deep", b'{"hook_event_name": "PreToolUse", "session_id": "s", "tool_name": "X", "tool_input": ' + b"[" * 5000 + b"]" * 5000 + b"}")]
slow = []
for name, data in cases:
    best = 9.0
    for _ in range(2):      # the better of two: the machine may be busy
        fh = open(data, "rb") if isinstance(data, str) else None
        t = time.time()
        subprocess.run([H, X], input=None if fh else data, stdin=fh, capture_output=True)
        best = min(best, time.time() - t)
        if fh: fh.close()
    print("%-24s %.3f s" % (name, best))
    if best > 0.5: slow.append(name)
os.remove(big)
worst = 0
for unit in ["a", "sk-", "a://b:", "Bearer ", "password: \"", "\\\"password\\\":\\\"", "--token ", "eyJabcd.", "-----BEGIN ", "?keyaaaa=",
             "mysql -p ", "echo a |", "login a ", "a-token: ", "A_TOKEN", "TOKEN=\\\n", "-u a:", "{", "--password-stdin echo a ",
             "TOKEN=$(", "TOKEN=\"", "curl -d pass=", "set a_token ", "curl \"", "x \"TOKEN=a ", "echo a \\\n|"]:
    s = (unit * (65536 // len(unit) + 1))[:65536 - 16] + "--password-stdin"
    t = time.time(); M.mask_str(s); worst = max(worst, time.time() - t)
print("mask_str worst on 64 KiB: %.3f s" % worst)
print("slow", len(slow) + (worst > 0.2), slow)
PY
c "34j.16 E1: the hook is back within 0.5 s on 1 MB of letters, 100 MB of text, 30 MB of JSON, 200000 strings, JSON 5000 deep; masking 64 KiB of any of 26 hard patterns within 0.2 s" grep -qx 'slow 0 \[\]' "$SJ/time-out"
grep -q 'slow 0 \[\]' "$SJ/time-out" || cat "$SJ/time-out"
pyj "$XT/eca/steps/events.jsonl" 'len(L) == 12 and all(len(json.dumps(d).encode()) <= 8192 for d in L)'
c "34j.16 ... each kept as one line of at most 8 KiB (100 MB of text is not JSON: nothing)" [ $? = 0 ]

# --- E2: each kind of key masked, in events.jsonl and in view.jsonl ---
XK=$SJ/K; mkdir -p "$XK"
python3 - "$ME" "$XK" > "$SJ/mask-out" 2>&1 <<'PY'
import json, subprocess, sys
H, V, X = sys.argv[1] + "/eca-steps-hook", sys.argv[1] + "/eca-steps-view", sys.argv[2]
S = "S3cr3tV4lue99"
B, W = "Bash", "Write"
cases = [   # (tool, tool_input); S must not be seen anywhere after
 (W, {"file_path": "/x/k.pem", "content": "-----BEGIN RSA PRIVATE KEY-----\nMIIEow%s\n-----END RSA PRIVATE KEY-----\n" % S}),
 (W, {"file_path": "/x/id", "content": "-----BEGIN PRIVATE KEY-----\nMIIE%s" % S}),
 (B, {"command": "git clone https://me:%s@host/r.git" % S}), (B, {"command": "curl https://me:p@ss%sword@host/" % S}),
 (B, {"command": "git clone https://%s@github.com/o/r.git" % S}), (B, {"command": "curl -H 'Authorization: Bearer %s' https://x" % S}),
 (B, {"command": "curl -H \"Cookie: sid=%s\" x" % S}), (B, {"command": "curl -H \"X-Auth-Token: %s\" x" % S}),
 (B, {"command": "curl -H \"X-GitHub-Token: %s\" x" % S}), (B, {"command": "echo Basic %s" % S}),
 (B, {"command": "GITHUB_TOKEN=%s git push" % S}), (B, {"command": "export OPENAI_API_KEY=\"%s\"" % S}),
 (B, {"command": "DB_PASS=%s mysql" % S}), (B, {"command": "MYSQL_PWD=%s mysql" % S}), (B, {"command": "ADMIN_PASSWD_X=%s run" % S}),
 (B, {"command": "export TOKEN = %s" % S}), (B, {"command": "TOKEN=\\\n%s ./run" % S}),
 (W, {"file_path": "/x/c.json", "content": "{\"api_key\": \"%s\"}" % S}), (B, {"command": "echo \"{\\\"password\\\":\\\"%s\\\"}\"" % S}),
 (W, {"file_path": "/x/c.json", "content": "{\"token\": {\"v\": \"%s\"}, \"keys\": 1}" % S}), (W, {"file_path": "/x/c.yml", "content": "auth:\n  token: %s\n" % S}),
 ("Mcp", {"token": {"v": S}, "secrets": [S], "Authorization": S}), (W, {"file_path": "/x/a", "content": "password = \"%s\"" % S}),
 (W, {"file_path": "/home/u/.netrc", "content": "machine example.com\nlogin bob\npassword %s\n" % S}),
 (B, {"command": "echo \"machine h login bob password %s\" >> ~/.netrc" % S}),
 (B, {"command": "mysql --password=%s" % S}), (B, {"command": "x --pass %s" % S}), (B, {"command": "x --auth %s" % S}),
 (B, {"command": "x --credentials user:%s" % S}), (B, {"command": "openssl enc -pass pass:%s -in a" % S}),
 (B, {"command": "mysql -u root -p%s db" % S}), (B, {"command": "mysql -u root -p %s db" % S}), (B, {"command": "docker login -u me -p %s" % S}),
 (B, {"command": "sshpass -p %s ssh h" % S}), (B, {"command": "curl -u user:%s https://x" % S}), (B, {"command": "curl --user user:%s https://x" % S}),
 (B, {"command": "curl \"https://x/y?key=%s\"" % S}), (B, {"command": "curl \"https://x/y?X-Amz-Signature=%s\"" % S}),
 (B, {"command": "curl \"https://x/y?a=1&sig=%s\"" % S}), (B, {"command": "curl \"https://x/y?signature=%s&b=1\"" % S}),
 (B, {"command": "curl \"https://x/y?secret=%s\"" % S}), (B, {"command": "curl \"https://x/y?password=%s\"" % S}),
 (B, {"command": "echo eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.%s" % S}), (B, {"command": "echo %s | docker login --password-stdin" % S}),
 (B, {"command": "echo %s | sudo -S rm x" % S}), (B, {"command": "echo sk-%s1234567890" % S}),
 (B, {"command": "cat > /w/%s.txt <<'EOF'\nPASSWORD=%s\nEOF" % ("token=" + S, S)}), (B, {"command": "cp a \"$DIR/password=%s\"" % S}),
]
for n, (tool, ti) in enumerate(cases):
    d = {"hook_event_name": "PreToolUse", "session_id": "k", "cwd": "/w", "tool_name": tool, "tool_use_id": "k%d" % n, "tool_input": ti}
    subprocess.run([H, X], input=json.dumps(d).encode(), capture_output=True)
subprocess.run([V, X], capture_output=True)
ev = open(X + "/eca/steps/events.jsonl").read().splitlines()
vw = open(X + "/eca/steps/view.jsonl").read().splitlines()
leaks = [k for k, l in enumerate(ev) if S in l]
vleaks = [k for k, l in enumerate(vw) if S in l]
print("cases", len(cases), "lines", len(ev), len(vw), "leaks", leaks, "view", vleaks)
PY
c "34j.17 E2: 48 kinds of keys (PEM, user:pw@ and token@ in a URL, *-Token: headers, *_PASS *_PWD *PASSWD*, NAME = v, NAME=\\<newline>, escaped JSON, an object or list under a key, .netrc, --pass --auth --credentials -pass pass:, mysql/docker/sshpass -p, curl -u/--user, key= sig= X-Amz-Signature= in a query, a bare JWT, echo X | --password-stdin / sudo -S...) masked: not in events.jsonl, not in view.jsonl (args, path)" grep -qx 'cases 48 lines 48 48 leaks \[\] view \[\]' "$SJ/mask-out"
grep -q 'leaks \[\] view \[\]' "$SJ/mask-out" || cat "$SJ/mask-out"
python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import ecastepsmask as M
keep = ["mkdir -p x", "KEYBOARD=1 hello", "sort -k2 f", "grep -rn password src/", "git push origin main", "sudo -u bob tee /etc/y", "echo a | sudo tee f"]
sys.exit(0 if all(M.mask_str(s) == s for s in keep) else 1)' "$ME"
c "34j.17 ... and left alone: mkdir -p x, KEYBOARD=1, sort -k2, grep -rn password src/, sudo -u bob, echo a | sudo tee f" [ $? = 0 ]

# --- M2, M5, the FIFO, M3 ---
XS=$SJ/S; mkdir -p "$XS"; ES=$XS/eca/steps/events.jsonl
for i in 1 2 3; do hj "$XS" "$PREJ"; done; rm "$XS/eca/steps/.lock"; hj "$XS" "$PREJ"
printf 'junk' > "$XS/eca/steps/.lock"; hj "$XS" "$PREJ"
c "34j.18 M2: .lock deleted, then junk in it: the seq goes on from events.jsonl's last line (4, 5), not from 1" pyj "$ES" '[d["seq"] for d in L] == [1, 2, 3, 4, 5]'
mv "$ES" "$XS/eca/steps/events.1.jsonl"; rm "$XS/eca/steps/.lock"; hj "$XS" "$PREJ"
c "34j.18 ... after a rename with .lock gone: from events.1.jsonl's last line (6)" pyj "$ES" '[d["seq"] for d in L] == [6]'
hj "$XS" "$(python3 -c 'import json; d = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": ["a", "b"], "tool_use_id": {"x": 1}, "tool_input": {"command": "ls"}}
d.update({"agent_x%d_%s" % (i, "n" * 100): "v" * 2000 for i in range(50)}); d.update({"parent_%d" % i: "w" * 900 for i in range(50)}); print(json.dumps(d))')"
c "34j.18 M5: 100 fields named *agent* / *parent* (long names, long values), session_id a list, tool_use_id an object: the line at most 8 KiB, at most 8 such fields, the two left out and named in bad_fields" pyj "$ES" 'len(json.dumps(last, ensure_ascii=False).encode()) <= 8192 and sum(1 for k in last if "agent" in k or "parent" in k) <= 8 and last["bad_fields"] == ["session_id", "tool_use_id"] and "session_id" not in last'
hj "$XS" "$(python3 -c 'import json; d = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "é" * 4000}}
d.update({k: "x" * 5000 for k in ("session_id", "transcript_path", "cwd", "permission_mode", "tool_name", "tool_use_id", "agent_id", "agent_type")}); d.update({"agent_%d" % i: "a" * 1000 for i in range(8)}); print(json.dumps(d))')"
c "34j.18 ... every kept field at its longest: line_cut true, still at most 8 KiB" pyj "$ES" 'last.get("line_cut") is True and len(json.dumps(last, ensure_ascii=False).encode()) <= 8192 and last["hook"] == "PreToolUse"'
XF=$SJ/F; mkdir -p "$XF/eca/steps"; mkfifo "$XF/eca/steps/events.jsonl"; T34J=$(date +%s%N); hj "$XF" "$PREJ"
c "34j.18 events.jsonl a FIFO: the hook does not wait on it (exit 0 at once), writes nothing, the FIFO left" bash -c '[ "$1" = 0 ] && [ "$2" -lt 3000 ] && [ -p "$3" ]' _ "$RC" "$(ms "$T34J")" "$XF/eca/steps/events.jsonl"
rm "$XF/eca/steps/events.jsonl"; mkfifo "$XF/eca/steps/.lock"; T34J=$(date +%s%N); hj "$XF" "$PREJ"
c "34j.18 ... .lock a FIFO: the same, nothing written" bash -c '[ "$1" = 0 ] && [ "$2" -lt 3000 ] && [ ! -e "$3" ]' _ "$RC" "$(ms "$T34J")" "$XF/eca/steps/events.jsonl"
XM=$SJ/M; mkdir -p "$XM"; (umask 022; hj "$XM" "$PREJ"; chmod 755 "$XM/eca/steps"; hj "$XM" "$PREJ"; "$VWJ" "$XM" > /dev/null)
mkdir -p "$SJ/vm"; (umask 022; python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import ecasteps as V
V.VIEW_MAX = 300; V.write(sys.argv[2], [{"n": i, "p": "x" * 100} for i in range(5)])' "$ME" "$SJ/vm")
c "34j.18 M3: X/eca/steps 0700 (put back when it was 0755), events.jsonl, .lock, view.jsonl, view.1.jsonl 0600 (umask 022)" bash -c '[ "$(stat -c %a "$1/eca/steps")" = 700 ] && [ "$(stat -c %a "$1/eca/steps/events.jsonl" "$1/eca/steps/.lock" "$1/eca/steps/view.jsonl" | sort -u)" = 600 ] && [ "$(stat -c %a "$2/view.jsonl" "$2/view.1.jsonl" | sort -u)" = 600 ]' _ "$XM" "$SJ/vm"
