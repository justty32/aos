# tests/34j-steps-qa2.sh: run.sh section 34j, part 5 (sourced by run.sh after tests/34j-steps.sh; uses its SJ, HKJ, VWJ,
# hj, pyj): what the second QA found (12-13, line alt-steps-1213, on b73db37144) -- F1-F5 keys masked whole and their
# quotes and = kept (NAME=$(...), `...`, ${...}, echo X |<newline> --password-stdin, a written \n before password, curl
# -uuser:pw, --cookie, -b, -d pass=, npm/aws config set NAME X), F6-F14 Bash readings (interpreters' options, bash -e
# script, xargs -I under sh -c, {a,b} expanded, cd a*, cd ... &, git restore -s / -S, git clone -j, pushd +1, awk -i
# inplace, tail +5, $'..', $"..", sed w, --files0-from, $(...) in ${...} and $((...)), (( ))), F15 a long command read in
# short time, .lock junk numbers, and the status of a step by its Post hook. Fake keys and fake hook inputs only.
echo; echo "# 34j (part 5). eca steps: the second QA (F1-F15)"

# --- F1-F5: masked whole, quotes and = kept ---
XQ=$SJ/Q2; mkdir -p "$XQ"
python3 - "$ME" "$XQ" > "$SJ/qa2-mask" 2>&1 <<'PY'
import json, subprocess, sys
sys.path.insert(0, sys.argv[1]); import ecastepsmask as M
H, V, X = sys.argv[1] + "/eca-steps-hook", sys.argv[1] + "/eca-steps-view", sys.argv[2]
S = "S3cr3tQA2x9"
CASES = [   # (input, what it must become); S must be nowhere after
 ("TOKEN=$(echo %s) && ls", "TOKEN=*** && ls"), ("TOKEN=$(cat f) run", "TOKEN=*** run"),
 ("MY_TOKEN=`echo %s` run", "MY_TOKEN=*** run"), ("API_KEY=${X:-%s} node a.js", "API_KEY=*** node a.js"),
 ("DB_PASS=\"a\"'%s' run", "DB_PASS=*** run"), ("TOKEN=$(printf '%%s' \")\" %s) x", "TOKEN=*** x"),
 ("export GH_TOKEN=$(gh auth token; echo %s) && ls", "export GH_TOKEN=*** && ls"),
 ("echo \"TOKEN=%s more\" x", "echo \"TOKEN=***\" x"),
 ("echo %s |\n  docker login --password-stdin", "echo *** |\n  docker login --password-stdin"),
 ("echo %s \\\n | docker login --password-stdin", "echo *** \\\n | docker login --password-stdin"),
 ("printf 'machine h\\nlogin bob\\npassword %s\\n' > ~/.netrc", "printf 'machine h\\nlogin bob\\npassword ***\\n' > ~/.netrc"),
 ("curl -ualice:%s https://x", "curl -ualice:*** https://x"), ("curl -u %s: https://x", "curl -u ***: https://x"),
 ("curl --cookie \"sid=%s\" https://x", "curl --cookie \"***\" https://x"),
 ("curl -sS -b 'sid=%s; a=1' https://x", "curl -sS -b '***' https://x"),
 ("curl -d \"pass=%s\" x", "curl -d \"pass=***\" x"), ("curl --data \"user=a&passwd=%s\" x", "curl --data \"user=a&passwd=***\" x"),
 ("curl -F client_secret=%s x", "curl -F client_secret=*** x"),
 ("npm config set //registry.npmjs.org/:_authToken %s", "npm config set //registry.npmjs.org/:_authToken ***"),
 ("aws configure set aws_secret_access_key %s", "aws configure set aws_secret_access_key ***"),
 ("curl -H \"Authorization: Bearer %s\" x", "curl -H \"Authorization: ***\" x"), ("password = \"%s\"", "password = \"***\""),
 ("redis-cli -a %s ping", "redis-cli -a *** ping"), ("zip -P %s x.zip y", "zip -P *** x.zip y"),
 ("ssh-keygen -N %s -f k", "ssh-keygen -N *** -f k"), ("7z a -p%s x.7z y", "7z a -p*** x.7z y"),
 ("echo %s | gh auth login --with-token", "echo *** | gh auth login --with-token"),
]
KEEP = ["mkdir -p x", "set -euo pipefail", "git config user.name x", "curl -d '{\"a\": 1}' x", "npm config set registry https://r",
        "sort -k2 f", "echo a | sudo tee f"]
bad = []
for n, (inp, want) in enumerate(CASES):
    s = inp % S if "%s" in inp else inp
    got = M.mask_str(s)
    if got != want or S in got:
        bad.append((s, got))
    d = {"hook_event_name": "PreToolUse", "session_id": "q", "cwd": "/w", "tool_name": "Bash", "tool_use_id": "q%d" % n,
         "tool_input": {"command": s}}
    subprocess.run([H, X], input=json.dumps(d).encode(), capture_output=True)
subprocess.run([V, X], capture_output=True)
leaks = [f for f in ("events.jsonl", "view.jsonl") if S in open(X + "/eca/steps/" + f).read()]
kept = [s for s in KEEP if M.mask_str(s) != s]
print("cases", len(CASES), "bad", len(bad), "leaks", leaks, "kept", kept)
for b in bad: print("BAD", json.dumps(b))
PY
c "34j.21 F1-F5: 27 keys masked whole and nothing else touched (NAME=\$(...), \`...\`, \${...}, mixed quotes, in \"...\"; echo X |<newline> and \\\\<newline> | --password-stdin; a written \\\\n before password; curl -uuser:pw, -u token:, --cookie, -b, -d pass=, --data ...&passwd=, -F client_secret=; npm/aws config set NAME X; the quotes and = kept; redis-cli -a, zip -P, ssh-keygen -N, 7z -p, gh --with-token); not in events.jsonl nor view.jsonl" grep -qx 'cases 27 bad 0 leaks \[\] kept \[\]' "$SJ/qa2-mask"
grep -q 'bad 0 leaks \[\] kept \[\]' "$SJ/qa2-mask" || head -12 "$SJ/qa2-mask"

# --- F6-F14: Bash readings ---
python3 - "$ME" > "$SJ/qa2-bash" <<'PY'
import sys, json; sys.path.insert(0, sys.argv[1]); import ecasteps as V
CASES = [   # command -> read, wrote, ran (path or name; ? = sure false, ! = known false)
 ("python3 -m pytest tests/", "", "", "python3!"), ("python3 -m http.server 8000", "", "", "python3!"),
 ("python3 -W ignore x.py", "/w/x.py", "", "python3!"), ("python3 -X dev x.py", "/w/x.py", "", "python3!"),
 ("python3 -uW ignore x.py", "/w/x.py", "", "python3!"), ("python3 -Q x.py", "/w/x.py?", "", "python3!"),
 ("node -r ts-node/register a.ts", "/w/a.ts", "", "node!"), ("node --frob app.js", "/w/app.js?", "", "node!"),
 ("ruby -I lib x.rb", "/w/x.rb", "", "ruby!"), ("perl -pi -e 's/a/b/' f", "/w/f", "/w/f", "perl!"),
 ("bash -e script.sh arg", "/w/script.sh", "", "bash!"), ("sh -eu script.sh", "/w/script.sh", "", "sh!"),
 ("bash -o pipefail script.sh", "/w/script.sh", "", "bash!"), ("bash -o pipefail -c 'cat a'", "/w/a", "", "bash cat"),
 ("ls | xargs -I{} git rm {}", "/w", "{}?!", "ls git!"), ("ls | xargs -I{} sh -c 'cat {}'", "/w {}?!", "", "ls sh! cat"),
 ("ls | xargs -I{} bash -c 'echo {} > {}.bak'", "/w", "{}.bak?!", "ls bash!"),
 ("ls | xargs -I % sh -c \"bash -c 'cp % /d/'\"", "/w %?!", "/d", "ls sh! bash cp"),
 ("cp a.txt{,.bak}", "/w/a.txt", "/w/a.txt.bak", "cp"), ("mv a.{txt,md}", "", "/w/a.md /w/a.txt", "mv"),
 ("cp f{01..03} d", "/w/f01 /w/f02 /w/f03", "/w/d", "cp"), ("rm a\"b\"{1,2}", "", "/w/ab{1,2}?", "rm"),
 ("echo x > out{1,2}", "", "/w/out{1,2}?", ""), ("cd a*; cat y", "y?", "", "cat"), ("cd /a b; cat y", "y?", "", "cat"),
 ("cd /a && cat x & cat y", "/a/x /w/y", "", "cat cat"), ("if true; then cd /a; fi & cat y", "/w/y", "", "cat"),
 ("git restore -s REV a", "", "/w/a", "git"), ("git restore --source REV a", "", "/w/a", "git"),
 ("git restore -S a", "", "/w?", "git!"), ("git restore -S -W a", "", "/w/a", "git"),
 ("git clone --config x=y URL d", "", "/w/d", "git"), ("git clone -j 4 URL d", "", "/w/d", "git"),
 ("git blame -L 1,5 a.txt", "/w/a.txt", "", "git"), ("pushd +1; cat a", "a?", "", "cat"),
 ("awk -i inplace '{print}' f", "/w/f", "/w/f?", "awk!"), ("tail +5 f", "/w/+5? /w/f", "", "tail"),
 ("cat $'a\\nb'", "/w/a\\nb?", "", "cat"), ("cat $\"a\"", "/w/a?", "", "cat"),
 ("sed 's/a/b/w out.txt' f", "/w/f", "/w/out.txt?", "sed!"), ("wc -l --files0-from=list", "/w/list", "", "wc!"),
 ("echo ${x:-$(cat a)}", "/w/a", "", "cat"), ("echo $(( $(cat a) + 1 ))", "/w/a", "", "cat"),
 ("(( x = 1 )) && cat a", "/w/a?", "", "x?! cat?"),
]
bad = 0
f = lambda items: " ".join((i.get("path") or i.get("name") or "") + ("" if i.get("sure", True) else "?") + ("!" if i.get("known") is False else "") for i in items)
for cmd, r, w, ran in CASES:
    v = V.bash(cmd, "/w")
    got = (f(v["read"]), f(v["wrote"]), f(v["ran"]))
    if got != (r, w, ran):
        bad += 1; print("MISMATCH", json.dumps(cmd), "want", (r, w, ran), "got", got)
p = [V.bash(c, "/w").get("partial_why") for c in ("bash -e script.sh arg", "curl x | bash", "bash < x.sh", "(( x = 1 ))",
                                                  "bash -c 'ls'", "bash -s <<'E'\nls\nE", "python3 x.py")]
print("partial", "ok" if all(p[:4]) and not any(p[4:]) else p)
print("cases", len(CASES), "bad", bad)
PY
c "34j.22 F6-F14: 44 Bash readings (python -m / -W / -X / -uW / an unknown option, node -r, ruby -I, perl -pi -e, bash -e / -o NAME script, xargs -I{} under git, sh -c, bash -c two deep, {a,b} {01..03} expanded, a quoted one not, > out{1,2}, cd a*, cd /a b, cd ... & and if ... fi &, git restore -s / --source / -S / -S -W, git clone --config / -j, git blame -L, pushd +1, awk -i inplace, tail +5, \$'a\\\\nb', \$\"a\", sed w, --files0-from, \$(...) in \${...} and \$((...)), (( )))" grep -qx 'cases 44 bad 0' "$SJ/qa2-bash"
c "34j.22 ... partial: a script file run by bash, a script piped or < into bash, (( )); not: bash -c, bash -s <<here-document, python3 x.py" grep -qx 'partial ok' "$SJ/qa2-bash"
grep -q 'bad 0' "$SJ/qa2-bash" || head -8 "$SJ/qa2-bash"

# --- F15: long commands read in short time ---
python3 - "$ME" > "$SJ/qa2-time" <<'PY'
import sys, time; sys.path.insert(0, sys.argv[1]); import ecasteps as V
worst, part = 0, []
for unit in ("a;", "cd a && ", "cd a; ", "if a; then cd b; fi; ", "cd a && cat b & ", "unset X; env -u Y z; ", "pushd a; popd; "):
    for n in (2000, 4096, 65536):
        s = (unit * (n // len(unit) + 1))[:n]
        t = time.time(); r = V.bash(s, "/w"); worst = max(worst, time.time() - t)
        if n == 65536: part.append(bool(r.get("partial")))
print("worst %.3f" % worst, "slow" if worst > 0.5 else "fast", "partial", all(part))
PY
c "34j.23 F15: 2000, 4096 and 65536 characters of a; / cd a && / cd a; / if..fi / ... & / unset / pushd: each read within 0.5 s; past 256 simple commands partial (not read one by one)" grep -q 'fast partial True' "$SJ/qa2-time"
grep -q 'fast partial True' "$SJ/qa2-time" || cat "$SJ/qa2-time"

# --- .lock with a number that is junk ---
XL=$SJ/L2; mkdir -p "$XL"; EL=$XL/eca/steps/events.jsonl
for i in 1 2 3; do hj "$XL" "$PREJ"; done
printf '%s\n' -5 > "$XL/eca/steps/.lock"; hj "$XL" "$PREJ"
printf '%s\n' 99999999999999999999 > "$XL/eca/steps/.lock"; hj "$XL" "$PREJ"
printf '%s\n' 1e9 > "$XL/eca/steps/.lock"; hj "$XL" "$PREJ"
c "34j.24 .lock with -5, then 20 digits, then 1e9 in it: junk, the seq goes on from events.jsonl's last line (4, 5, 6)" pyj "$EL" '[d["seq"] for d in L] == [1, 2, 3, 4, 5, 6]'
python3 -c 'import json; print(json.dumps({"seq": 10 ** 20, "hook": "PreToolUse"}))' >> "$EL"; rm "$XL/eca/steps/.lock"; hj "$XL" "$PREJ"
c "34j.24 ... a last line with a seq of 21 digits: junk too, the one before it is taken (7)" pyj "$EL" 'last["seq"] == 7'

# --- the status of a step by its Post hook ---
XU=$SJ/U2; mkdir -p "$XU"
for ev in 'PreToolUse "tool_use_id": "u1"' 'PostToolUse "tool_use_id": "u1", "tool_response": {"interrupted": false}' \
          'PreToolUse "tool_use_id": "u2"' 'PostToolUseFailure "tool_use_id": "u2", "error": "e", "is_interrupt": false' \
          'PreToolUse "tool_use_id": "u3"' 'PostToolUseFailure "tool_use_id": "u3", "error": "e", "is_interrupt": true' \
          'PreToolUse "tool_use_id": "u4"' 'PostToolUse "tool_use_id": "u4", "tool_response": {"interrupted": true}'; do
  hj "$XU" "{\"hook_event_name\": \"${ev%% *}\", \"session_id\": \"u\", \"cwd\": \"/w\", \"tool_name\": \"Read\", \"tool_input\": {\"file_path\": \"/w/a\"}, ${ev#* }}"
done
printf '%s\n' '{"at": 1.0, "hook": "PostToolUseFailure", "line_cut": true}' '{"at": 1.0, "hook": "PostToolUse", "line_cut": true}' >> "$XU/eca/steps/events.jsonl"
x "$VWJ" "$XU"
c "34j.25 a step's status: PostToolUse done; PostToolUseFailure failed; PostToolUseFailure is_interrupt and PostToolUse interrupted: interrupted; a Failure line cut down to at and hook: failed (by the hook's name), a PostToolUse one: done" pyj "$XU/eca/steps/view.jsonl" '[s["status"] for s in L] == ["done", "failed", "interrupted", "interrupted", "failed", "done"] and [s.get("pre_seen") for s in L[4:]] == [False, False]'
python3 -c 'import sys, importlib.machinery, importlib.util
ld = importlib.machinery.SourceFileLoader("hk", sys.argv[1]); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("hk", ld)); ld.exec_module(m)
r = m.fit({"at": 1.0, "hook": "PostToolUseFailure", "done": False, "interrupted": True, "bad_fields": ["x" * 9000]})
sys.exit(0 if r == {"at": 1.0, "hook": "PostToolUseFailure", "done": False, "interrupted": True, "line_cut": True} else 1)' "$HKJ"
c "34j.25 ... the hook's last resort for a line that will not fit keeps done and interrupted (a failed step stays failed)" [ $? = 0 ]
