# tests/34j-steps-bash.sh: run.sh section 34j, part 4 (sourced by tests/34j-steps.sh; uses its SJ, HKJ, VWJ, hj, pyj):
# ./eca-steps-view on what the QA found (12-13, line alt-steps-1213): E3, Bash readings that said sure: true and were
# wrong ("$D" in quotes, <(...), sed -Ei, cd -P, {a,b}, pushd/popd, options with a value, xargs -I{}, git that writes,
# case and $(...) in a here-document, a cd that may not happen) and E4, one bad step not stopping the view (deep
# $(...), thousands of "(", eval eval ..., fields of the wrong type). Not a script.

python3 - "$ME" > "$SJ/bash-e3" <<'PY'
import sys, json; sys.path.insert(0, sys.argv[1]); import ecasteps as V
CASES = [   # command -> read, wrote, ran (path or name; ? = sure false, ! = known false); the QA's E3 items in order
 ('rm "$D/x"', "", '"$D/x"?', "rm"), ('cat "${F}" "$HOME/a" \'$X/a\'', '"${F}"? "$HOME/a"? /w/$X/a', "", "cat"),
 ('"$CMD" arg', "", "", '"$CMD"?!'), ("$1 foo", "", "", "$1?!"), ('cat "$@"', '"$@"?', "", "cat"),
 ("diff <(sort a) <(sort b)", "/w/a /w/b", "", "sort sort diff"), ("echo a | tee >(cat > f)", "", "/w/f", "cat tee"),
 ("sed -Ei 's/a/b/' f", "/w/f", "/w/f", "sed"), ("sed -ni 's/a/b/p' f", "/w/f", "/w/f", "sed"), ("sed -ne 's/a/b/p' f", "/w/f", "", "sed"),
 ("cd -P /x; cat y", "/x/y", "", "cat"), ("cd -- /x; cat y", "/x/y", "", "cat"),
 ("rm file{1,2}", "", "/w/file1 /w/file2", "rm"), ("touch f{1..3}", "", "/w/f1 /w/f2 /w/f3", "touch"),
 ("pushd x; cat y; popd; cat z", "/w/x/y /w/z", "", "cat cat"), ("popd; cat z", "z?", "", "cat"),
 ("mkdir -m 755 d", "", "/w/d", "mkdir"), ('touch -d "2020-01-01" f', "", "/w/f", "touch"),
 ("grep --exclude-dir X -r pat .", "/w", "", "grep"), ("cp --target-directory=/dst a b", "/w/a /w/b", "/dst", "cp"),
 ("cp -t dir a b", "/w/a /w/b", "/w/dir", "cp"), ("cp -tdir a b", "/w/a /w/b", "/w/dir", "cp"), ("rm -Q x", "", "/w/x?", "rm"),
 ("xargs -I{} cp {} /backup", "{}?!", "/backup", "cp!"),
 ("git remote set-url origin u", "", "/w?", "git!"), ("git config --global user.name x", "", "~/.gitconfig?", "git!"),
 ("git branch -D foo", "", "/w?", "git!"), ("git worktree add ../t", "", "/t /w?", "git!"), ("git fetch", "", "/w?", "git!"),
 ("git clone u dest", "", "/w/dest", "git"), ("git init d", "", "/w/d", "git"), ("git stash", "", "/w?", "git!"),
 ("git restore a", "", "/w/a", "git"), ("git mv a b", "", "/w/a /w/b", "git"), ("git push", "", "/w?", "git!"),
 ("git status", "", "", "git"), ("git frob", "", "/w?", "git!"), ("install -d /x/y", "", "/x/y", "install"),
 ("case $x in a) rm f;; b|c) cat g;; esac", "/w/g", "/w/f", "rm cat"), ("x=$(case $y in (a) rm f;; esac)", "", "/w/f", "rm"),
 ("cat <<EOF\n$(rm -rf /x/y)\nEOF", "", "/x/y", "rm cat"), ("cat <<'EOF'\n$(rm -rf /x/y)\nEOF", "", "", "cat"),
 ("[ -d x ] && cd x; cat y", "y?", "", "cat"), ("cd x || true; cat y", "y?", "", "cat"), ("true || cd x; cat y", "y?", "", "cat"),
 ("[ -d x ] && cd x && cat y", "/w/x/y", "", "cat"), ("cd x || exit 1; cat y", "/w/x/y", "", "cat"),
 ("if [ -d x ]; then cd x; cat y; fi; cat z", "/w/x/y z?", "", "cat cat"), ("cd x && cat y || cat z", "/w/x/y /w/x/z", "", "cat cat"),
]
bad = 0
f = lambda items: " ".join((i.get("path") or i.get("name") or "") + ("" if i.get("sure", True) else "?") + ("!" if i.get("known") is False else "") for i in items)
for cmd, r, w, ran in CASES:
    v = V.bash(cmd, "/w")
    got = (f(v["read"]), f(v["wrote"]), f(v["ran"]))
    if got != (r, w, ran):
        bad += 1; print("MISMATCH", json.dumps(cmd), "want", (r, w, ran), "got", got)
p = [V.bash(c, "/w").get("partial_why") for c in ("f() { rm x; }; f", "ssh h 'rm x'", "bash -c \"$CMD\"", "source x.sh", "ls")]
print("partial", "ok" if all(p[:4]) and p[4] is None else p)
print("cases", len(CASES), "bad", bad)
PY
c "34j.19 E3: 49 Bash readings that were sure and wrong (\"\$D\" in quotes, \$1, <(...) >(...), sed -Ei/-ni, cd -P/--, {a,b} {1..3} (expanded since the second QA), pushd/popd, mkdir -m, touch -d, --exclude-dir X, --target-directory=, -t dir, -tdir, an unknown option, xargs -I{}, git remote/config/branch/worktree/fetch/stash/push..., install -d, case, \$(...) in a here-document, a cd that may not happen)" grep -qx 'cases 49 bad 0' "$SJ/bash-e3"
c "34j.19 ... a step with parts not read says partial: true and why (a function, ssh, bash -c \"\$CMD\", source); a plain one does not" grep -qx 'partial ok' "$SJ/bash-e3"
grep -q 'bad 0' "$SJ/bash-e3" || head -8 "$SJ/bash-e3"

XE=$SJ/E; mkdir -p "$XE/eca/steps"
python3 - "$XE/eca/steps/events.jsonl" <<'PY'
import json, sys
def b(tid, cmd, **kw):
    d = {"hook": "PreToolUse", "session_id": "e", "cwd": "/w", "tool_name": "Bash", "tool_use_id": tid, "tool_input": {"command": cmd}, "seq": 1, "at": 1.0}
    d.update(kw); return json.dumps(d)
L = [b("ok1", "cat a"), b("d100", "echo " + "$(" * 100 + ")" * 100), b("d800", "echo " + "$(" * 800 + ")" * 800),
     b("p3000", "(" * 3000), b("ev", "eval " * 500 + "ls"), b("bq", "`" + "\\`" * 2000), b("sl", "ls", session_id=["a"]),
     b("tu", "ls", tool_use_id={"x": 1}), b("tn", "ls", tool_name=[1]), b("cw", "ls", cwd={"a": 1}), b("ti", "ls", tool_input=[1, 2]),
     b("am", "ls", agent_meta={"deep": [[[[1]]]]}, seq={"x": 1}, at=[1]), "[" * 100000 + "]" * 100000, b("ok2", "cat b")]
open(sys.argv[1], "w").write("\n".join(L) + "\n")
PY
x "$VWJ" "$XE"
c "34j.20 E4: 14 events (\$( 100 and 800 deep, 3000 \"(\", eval x500, 2000 backticks, session_id a list, tool_use_id an object, tool_name a list, cwd an object, tool_input a list, an agent field an object, a line 100000 deep): the view is made (exit 0)" bash -c '[ "$1" = 0 ] && printf "%s" "$2" | grep -q "^13 steps from 13 events, 1 lines not events"' _ "$RC" "$OUT"
pyj "$XE/eca/steps/view.jsonl" 'L[0]["read"] == [{"path": "/w/a", "by": "cat", "sure": True}] and L[-1]["read"] == [{"path": "/w/b", "by": "cat", "sure": True}] and all("unknown" in s for s in L if s.get("tool_use_id") in ("d800", "p3000", "ev")) and "nested deeper" in next(s for s in L if s.get("tool_use_id") == "d800")["unknown"]'
c "34j.20 ... the good steps read as ever; 800 deep, 3000 \"(\" and eval x500 say unknown (nested deeper than 32)" [ $? = 0 ]
pyj "$XE/eca/steps/view.jsonl" 'all(isinstance(s.get("session_id"), (str, type(None))) and isinstance(s.get("tool_use_id"), (str, type(None))) for s in L) and next(s for s in L if s.get("bad_fields") == ["session_id"])["ran"][0]["name"] == "ls" and next(s for s in L if s.get("bad_fields") == ["tool_name"])["unknown"] == "no tool_name" and "agent_meta" not in json.dumps(L)'
c "34j.20 ... a field of the wrong type is left out and named (bad_fields); the step is read without it" [ $? = 0 ]
