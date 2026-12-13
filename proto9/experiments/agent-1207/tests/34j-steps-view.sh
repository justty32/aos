# tests/34j-steps-view.sh: the second half of run.sh section 34j (sourced by tests/34j-steps.sh; uses its SJ, HKJ, VWJ,
# hj, pyj): ./eca-steps-view on fake hook inputs fed through ./eca-steps-hook -- each tool's reading, Bash's rules (and
# ecashell against anchor-1213's lib/shell.lua when a lua is on PATH), Pre/Post pairs and the steps without one, the
# same bytes again, the cap of the view, a pair across the rename of events.jsonl, the settings files. Not a script.
XV=$SJ/V; mkdir -p "$XV"; VJ=$XV/eca/steps/view.jsonl
python3 > "$SJ/in-v.jsonl" <<'PY'
import json
def h(ev, tool, ti, tid, sess="v1", **kw):
    d = dict(hook_event_name=ev, session_id=sess, cwd="/w", tool_name=tool, tool_input=ti, tool_use_id=tid, **kw)
    if ev == "PostToolUse": d["tool_response"] = {"interrupted": tid == "b5"}
    print(json.dumps(d))
def pair(tool, ti, tid, **kw): h("PreToolUse", tool, ti, tid, **kw); h("PostToolUse", tool, ti, tid, **kw)
pair("Read", {"file_path": "/w/a.txt", "offset": 3}, "r1")
pair("Write", {"file_path": "b.txt", "content": "x"}, "w1")
pair("Edit", {"file_path": "/w/c.txt", "old_string": "a", "new_string": "b"}, "e1")
pair("MultiEdit", {"file_path": "/w/d.txt", "edits": []}, "m1")
pair("NotebookEdit", {"notebook_path": "/w/n.ipynb", "new_source": "x"}, "n1")
pair("Glob", {"pattern": "**/*.py", "path": "/w/src"}, "g1")
pair("Grep", {"pattern": "TODO"}, "g2")
pair("Bash", {"command": "cd sub && cat a b > out 2>&1; git -C /r diff -- x.py; sed -i s/a/b/ y.txt"}, "b1")
pair("Bash", {"command": "unset $(env | grep -o '^AOS[0-9A-Z_]*'); aos req /a/b agent mail send --to /c/d --status DONE hi"}, "b2", agent_id="sub1", agent_type="Explore")
pair("Bash", {"command": "F=pkill; $F x; cd $D && cat f"}, "b3")
h("PreToolUse", "Bash", {"command": "pkill -f x"}, "b4")
pair("Bash", {"command": "git diff --stat"}, "b5")
pair("Agent", {"subagent_type": "Explore", "description": "look", "prompt": "p"}, "a1")
pair("Task", {"description": "old name", "prompt": "p"}, "a2")
pair("mcp__aos__mail_send", {"to": "/x/y", "title": "t", "status": "DONE"}, "ms")
pair("WebFetch", {"url": "https://example.org", "prompt": "p"}, "wf")
pair("SomethingNew", {"a": 1}, "sn")
h("PostToolUse", "Read", {"file_path": "/w/late.txt"}, "late")
h("PostToolUseFailure", "Bash", {"command": "false"}, "fl")
h("PreToolUse", "Bash", {"command": "echo " + "a" * 5000}, "cut")
h("PreToolUse", "Read", {"file_path": "/w/z"}, "z1", sess="v2")
h("PreToolUse", "Read", {"file_path": "/w/last"}, "last")
PY
while IFS= read -r l; do hj "$XV" "$l"; done < "$SJ/in-v.jsonl"
x "$VWJ" "$XV"; t "34j.10 eca-steps-view X: one line, how many steps from how many events" 0 '^22 steps from 38 events -> .*/eca/steps/view.jsonl$'
# vj TOOL_USE_ID EXPR: EXPR over s = that step of the view
vj() { pyj "$VJ" 'next(s for s in L if s.get("tool_use_id") == "'"$1"'") and (lambda s: '"$2"')(next(s for s in L if s.get("tool_use_id") == "'"$1"'"))'; }
c "34j.10 a step: n, seq [pre, post], at, status, tool, session_id, cwd, tool_use_id; Read -> read [{path, by Read, sure}]" vj r1 's["n"] == 1 and s["seq"] == [1, 2] and s["status"] == "done" and s["tool"] == "Read" and s["session_id"] == "v1" and s["cwd"] == "/w" and s["read"] == [{"path": "/w/a.txt", "by": "Read", "sure": True}] and s["wrote"] == s["ran"] == s["asked"] == []'
c "34j.10 Write (a relative path joined to cwd), Edit, MultiEdit, NotebookEdit -> wrote" pyj "$VJ" '[s["wrote"][0]["path"] + ":" + s["wrote"][0]["by"] for s in L[1:5]] == ["/w/b.txt:Write", "/w/c.txt:Edit", "/w/d.txt:MultiEdit", "/w/n.ipynb:NotebookEdit"]'
c "34j.10 Glob -> read its path, what names; Grep with no path -> read cwd, what content" pyj "$VJ" 'L[5]["read"] == [{"path": "/w/src", "by": "Glob **/*.py", "what": "names", "sure": True}] and L[6]["read"] == [{"path": "/w/sub" if False else "/w", "by": "Grep TODO", "what": "content", "sure": True}]'
c "34j.10 Bash: cd then cat a b > out (read sub/a sub/b, wrote sub/out), git -C /r diff -- x.py (read /r/x.py), sed -i (read and wrote y.txt in sub)" vj b1 '[i["path"] for i in s["read"]] == ["/w/sub/a", "/w/sub/b", "/r/x.py", "/w/sub/y.txt"] and [(i["path"], i["by"]) for i in s["wrote"]] == [("/w/sub/out", ">"), ("/w/sub/y.txt", "sed -i")] and [r["name"] for r in s["ran"]] == ["cat", "git", "sed"] and all(i["sure"] for i in s["read"] + s["wrote"])'
c "34j.10 ... a subagent's step keeps agent_id, agent_type; aos req ... mail send --to R -> asked [{to R, via mail}]; cleared says AOS* for aos" vj b2 's["agent_id"] == "sub1" and s["agent_type"] == "Explore" and s["asked"] == [{"to": "/c/d", "via": "mail", "what": "agent mail send", "sure": True}] and s["ran"][-1]["name"] == "aos" and s["ran"][-1]["cleared"] == {"AOS*": "unset $(env|grep)"}'
c "34j.10 ... a program named by a variable ($F) and a path after cd \$D: sure false; $F known false" vj b3 's["ran"][0]["word"] == "$F" and s["ran"][0]["sure"] is False and s["ran"][0]["known"] is False and s["read"] == [{"path": "f", "by": "cat", "sure": False}]'
c "34j.10 ... git diff --stat reads nothing; the step was interrupted" vj b5 's["read"] == [] and s["status"] == "interrupted"'
c "34j.10 Agent and Task -> asked subagent:<type> (general-purpose when none); the aos mail_send tool -> asked {to, via mail}" pyj "$VJ" '[a["asked"][0]["to"] for a in L if a["tool"] in ("Agent", "Task", "mcp__aos__mail_send")] == ["subagent:Explore", "subagent:general-purpose", "/x/y"]'
c "34j.10 WebFetch: nothing local; a tool with no rule: unknown, says so" pyj "$VJ" 'L[15]["read"] == L[15]["wrote"] == [] and "unknown" not in L[15] and L[16]["unknown"] == "no rule for the tool SomethingNew" and "read" not in L[16]'
c "34j.11 a Pre with no Post while the session went on: no-post; the session's last one: open" pyj "$VJ" '[s["status"] for s in L if s.get("tool_use_id") in ("b4", "last", "z1")] == ["no-post", "open", "open"]'
c "34j.11 ... a Post with no Pre: its status (done), pre_seen false; PostToolUseFailure: failed" pyj "$VJ" '[(s["status"], s.get("pre_seen")) for s in L if s.get("tool_use_id") in ("late", "fl")] == [("done", False), ("failed", False)]'
c "34j.11 ... a Bash command the hook cut: unknown, nothing guessed" vj cut 's["unknown"].startswith("the command was cut") and "ran" not in s'
cp "$VJ" "$SJ/view-1"; x "$VWJ" "$XV"; c "34j.12 made again: the same bytes" cmp -s "$VJ" "$SJ/view-1"
x "$VWJ" --stdout "$XV/eca/steps/events.jsonl"; c "34j.12 --stdout EVENTS: the same lines, nothing written" bash -c '[ "$1" = 0 ] && [ "$2" = "$(cat "$3")" ]' _ "$RC" "$OUT" "$VJ"
printf 'not json\n{"no": "hook"}\n' >> "$XV/eca/steps/events.jsonl"; x "$VWJ" "$XV"
t "34j.12 lines that are not events: counted, left out" 0 '^22 steps from 38 events, 2 lines not events'
x "$VWJ" "$SJ/none"; t "34j.12 no events there: exit 2" E2 'no events in'
x "$VWJ"; t "34j.12 no argument: usage, exit 2" 2 '^usage: eca-steps-view'
python3 -c 'import sys, os; sys.path.insert(0, sys.argv[1]); import ecasteps as V
V.VIEW_MAX = 1000; d = sys.argv[2]; os.makedirs(d, exist_ok=True)
rows = [{"n": i, "pad": "p" * 80} for i in range(1, 31)]
dropped = V.write(d, rows); a = [l for l in open(d + "/view.jsonl")]; b = [l for l in open(d + "/view.1.jsonl")]
ok = dropped > 0 and a[-1].startswith("{\"n\":30,") and int(b[-1][5:7].strip(",")) + 1 == int(a[0][5:7].strip(",")) and os.path.getsize(d + "/view.jsonl") <= 1000 and os.path.getsize(d + "/view.1.jsonl") <= 1000
V.write(d, rows[:3]); ok = ok and not os.path.exists(d + "/view.1.jsonl") and len(open(d + "/view.jsonl").readlines()) == 3
sys.exit(0 if ok else 1)' "$ME" "$SJ/vcap"
c "34j.13 the view's cap (VIEW_MAX, 16 MiB; here set to 1000 bytes): the newest in view.jsonl, the ones before in view.1.jsonl, older left out; under it view.1.jsonl goes" [ $? = 0 ]
XP=$SJ/P; mkdir -p "$XP/eca/steps"; hj "$XP" '{"hook_event_name": "PreToolUse", "session_id": "p", "cwd": "/w", "tool_name": "Read", "tool_input": {"file_path": "/w/q"}, "tool_use_id": "q1"}'
mv "$XP/eca/steps/events.jsonl" "$XP/eca/steps/events.1.jsonl"; hj "$XP" '{"hook_event_name": "PostToolUse", "session_id": "p", "cwd": "/w", "tool_name": "Read", "tool_input": {"file_path": "/w/q"}, "tool_use_id": "q1", "tool_response": {}}'
x "$VWJ" "$XP"; c "34j.13 a Pre in events.1.jsonl and its Post in events.jsonl: one step, done" pyj "$XP/eca/steps/view.jsonl" 'len(L) == 1 and L[0]["seq"] == [1, 2] and L[0]["status"] == "done"'

# --- Bash: the table (README) and the port of shell.lua ---
python3 - "$ME" > "$SJ/bash-table" <<'PY'
import sys, json; sys.path.insert(0, sys.argv[1]); import ecasteps as V
CASES = [   # command -> read, wrote, ran (path or name; ? = sure false, ! = known false)
 ("cat a b > out 2>&1", "/w/a /w/b", "/w/out", "cat"), ("head -n 3 f >> log < in", "/w/in /w/f", "/w/log", "head"),
 ("git -C /r diff --stat", "", "", "git"), ("git diff HEAD~1 -- x.py", "/w/x.py", "", "git"), ("git diff", "/w", "", "git"),
 ("git diff main feature", "/w/feature?", "", "git"), ("git commit -m x", "", "/w?", "git!"), ("git checkout -- a.py", "", "/w/a.py", "git"),
 ("grep -rn foo src/ | tee hits", "/w/src", "/w/hits", "grep tee"), ("grep -e x a b", "/w/a /w/b", "", "grep"), ("rg pat", "/w", "", "rg"),
 ("cp a b dir/", "/w/a /w/b", "/w/dir", "cp"), ("mv -t dst a b", "", "/w/dst /w/a /w/b", "mv"), ("rm -rf build", "", "/w/build", "rm"),
 ("find . -name '*.pyc' -delete", "/w", "/w?", "find"), ("find src -exec rm {} ;", "/w/src", "", "rm?! find"),
 ("python3 x.py", "/w/x.py", "", "python3!"), ("make -j4", "", "", "make!"), ("ssh h 'rm -rf /'", "", "", "ssh!"),
 ("F=pkill; $F x", "", "", "$F?!"), ("echo hi > /dev/null; echo ok", "", "", ""), ("jq -r .a f.json", "/w/f.json", "", "jq"),
 ("awk -F: '{print $1}' p.txt", "/w/p.txt", "", "awk"), ("sort -o o.txt i.txt", "/w/i.txt", "/w/o.txt", "sort"),
 ("dd if=/dev/zero of=img", "", "/w/img", "dd"), ("touch ~/x", "", "~/x", "touch"), ("ls *.py", "/w/*.py?", "", "ls"),
 ("bash -c 'cat a > b'", "/w/a", "/w/b", "bash cat"), ("eval 'rm x'", "", "/w/x", "eval! rm?"), ("cd $D && cat f", "f?", "", "cat"),
 ("cd /tmp; (cd sub; cat a); cat b", "/tmp/sub/a /tmp/b", "", "cat cat"), ("sudo -u r pkill -f x", "", "", "pkill!"),
 ("ls | xargs -r rm", "/w", "", "ls rm!"), ("cat <<'EOF' > n.txt\nrm -rf /\nEOF", "", "/w/n.txt", "cat"),
 ("aos req $X agent status", "", "", "aos"), ("cmd 2>err.log >&2", "", "/w/err.log", "cmd!"),
]
bad = 0
for cmd, r, w, ran in CASES:
    v = V.bash(cmd, "/w")
    f = lambda items: " ".join((i.get("path") or i.get("name") or "") + ("" if i.get("sure", True) else "?") + ("!" if i.get("known") is False else "") for i in items)
    got = (f(v["read"]), f(v["wrote"]), f(v["ran"]))
    if got != (r, w, ran):
        bad += 1; print("MISMATCH", json.dumps(cmd), "want", (r, w, ran), "got", got)
print("cases", len(CASES), "bad", bad)
PY
c "34j.14 Bash, 36 commands by the rules (redirections, cd and ( ), git diff/--stat/revs, grep/rg, cp/mv/rm, find -delete/-exec, sed/awk/jq/sort/dd, interpreters, \$F, eval, xargs, here-documents)" grep -qx 'cases 36 bad 0' "$SJ/bash-table"
[ "$(grep -c MISMATCH "$SJ/bash-table")" = 0 ] || head -5 "$SJ/bash-table"
AN34J=$ME/../anchor-1213
if command -v lua > /dev/null 2>&1 && [ -f "$AN34J/lib/shell.lua" ]; then
  printf '%s\n' 'package.path = arg[1] .. "/lib/?.lua;" .. package.path; local json = require("json"); local shell = require("shell")' \
    'for line in io.lines(arg[2]) do local c = json.decode(line).tool_input.command; local parts = {}' \
    '  for _, cmd in ipairs(shell.commands(c)) do local p = shell.program(cmd); local ws = {}' \
    '    for _, w in ipairs(cmd.words) do ws[#ws+1] = w.text .. "@" .. w.start .. (w.redir and "r" or "") end' \
    '    parts[#parts+1] = cmd.index .. ":" .. cmd.scope .. ":" .. tostring(cmd.sub) .. ":" .. cmd.ctx .. ":" .. (p and (p.name .. "@" .. p.word.start) or "-") .. "[" .. table.concat(ws, ",") .. "]" end' \
    '  print(table.concat(parts, " | ")) end' > "$SJ/sh.lua"
  python3 - "$ME" "$SJ/shell-in" "$AN34J/events" > "$SJ/sh-py" <<'PY'
import sys, json, glob, re; sys.path.insert(0, sys.argv[1]); import ecashell as S
C = ["echo `pkill x` \"a $(rm -f b) c\" 'd'", "cat <<-EOF | bash\n\tls\n\tEOF\necho done", "x=1 env -i A=b -u C sudo -u root timeout -k 1 5 git -C /r diff -- a",
     "for f in *.py; do python3 \"$f\" > out.$f 2>&1; done", "f() { rm -rf /; }; f", "case $x in a) pkill a;; esac", "echo $'a\\'b' ${HOME}/x $((1+2)) $?",
     "ls 2>/dev/null >> log &> all <in <<< 'here' >| clob", "eval \"cd /tmp && rm x\"", "sh -c \"echo \\\"hi\\\"; touch f\"", "( cd sub; make ) && make install",
     "a | b |& c && d || e; f &", "cmd # comment 'q\nnext", "echo é中 && pkill y", "command -v pkill; builtin cd /x; exec 3>file", "xargs -n 1 -I{} cp {} /dst < list",
     "printf '%s\\n' \"$(cat <<'X'\nbody\nX\n)\"", "unterminated 'quote", "echo \"unterminated", "$(which python3) -c 'print(1)'", "env", "bash -x -c 'ls'", "echo a\\\nb"]
for f in sorted(glob.glob(sys.argv[3] + "/*.jsonl")):
    C += [json.loads(l)["tool_input"]["command"] for l in open(f) if json.loads(l).get("tool_name") == "Bash"]
# where the Python one reads more than shell.lua on purpose (README: "跟 shell.lua 不同的地方"): left out of the comparison
C = [c for c in C if not re.search(r"\bcase\b|[<>]\(|\$\"|\$\{[^}]*(\$\(|`)|\$\(\([^)]*(\$\(|`)", c) and not ("<<" in c and ("$(" in c or "`" in c))
     and not re.search(r"\b(ba|z|da|k)?sh\b[^|;&\n]*\s-[A-Za-z]*[oO]\s", c)]
with open(sys.argv[2], "w") as fh:
    for c in C: fh.write(json.dumps({"tool_input": {"command": c}}) + "\n")
for c in C:
    parts = []
    for cmd in S.commands(c):
        p = S.program(cmd)
        ws = ",".join(w["text"] + "@" + str(w["start"]) + ("r" if w.get("redir") else "") for w in cmd["words"])
        parts.append("%d:%s:%s:%s:%s[%s]" % (cmd["index"], cmd["scope"], str(cmd["sub"]).lower(), cmd["ctx"], (p["name"] + "@" + str(p["word"]["start"])) if p else "-", ws))
    print(" | ".join(parts))
PY
  lua "$SJ/sh.lua" "$AN34J" "$SJ/shell-in" > "$SJ/sh-lua" 2>&1
  c "34j.14 ecashell gives what anchor-1213's shell.lua gives (commands, scopes, subshells, contexts, programs, byte offsets) on $(grep -c . "$SJ/shell-in") commands (the hard ones + every Bash call of its event files; not those with case, <(...), \$(...) in a here-document, in \${...} or in \$((...)), \$\"...\", sh -o NAME, and not whether a program word is \$X: there the Python one reads more)" cmp -s "$SJ/sh-lua" "$SJ/sh-py"
else echo "SKIP 34j.14 the port against shell.lua: no lua or no ../anchor-1213"; fi

# --- the settings eca open writes ---
python3 -c 'import sys, json; sys.path.insert(0, sys.argv[1]); import ecaa2a as A
r = sys.argv[2]; a = json.load(open(A.write_settings(r)))["hooks"]; s = json.load(open(A.write_session_settings(r)))["hooks"]
steps = lambda d: all(d[e][0] == {"matcher": "*", "hooks": [{"type": "command", "command": A.STEPS_HOOK + " " + r}]} and len(d[e]) == 1 + (e == "PreToolUse") for e in A.STEPS_EVENTS)
old = all(a[e] == [{"hooks": [{"type": "command", "command": A.HOOK + " " + r}]}] for e in A.HOOK_EVENTS)
sys.exit(0 if steps(a) and steps(s) and old and sorted(a) == sorted(A.HOOK_EVENTS + A.STEPS_EVENTS) and A.STEPS_EVENTS == ("PreToolUse", "PostToolUse", "PostToolUseFailure") and sorted(s) == ["PostToolUse", "PostToolUseFailure", "PreToolUse", "SessionStart"] and A.STEPS_HOOK.endswith("/eca-steps-hook") else 1)' "$ME" "$SJ/X"
c "34j.15 the settings eca open writes (with eca-a2a and without): PreToolUse, PostToolUse and PostToolUseFailure (matcher *) run eca-steps-hook X (PreToolUse then the guard too, 34m.6); the four eca-a2a-hook events as before" [ $? = 0 ]
