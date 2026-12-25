#!/usr/bin/env bash
# blueprint-ids.sh: harness blueprint-ids: what aos-blueprint read does with the reply of a proc that is no kernel: its ids never lead out of its folder, its words never become code.
# Boots a root at <work>/r with one proc, a small python that answers "kernel ls -j" with the file "say" of its folder; python3 runs the repo's tool/blueprint, which is not installed.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init blueprint-ids "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
export AOS_HOME=$H
BP=$HERE/../../tool/blueprint/aos-blueprint
eq() {   # eq NAME WANT GOT: exactly
  if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf 'want: %s\ngot: %s\n' "$2" "$3" | head -20 | sed 's/^/  | /'; fi
}
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
cat > "$W/liar" <<'P'
#!/usr/bin/env python3
# liar: answers every request with the file "say" of its folder.
import os, sys, time
for d in ('lib/base', 'lib/base/req'):
    sys.path.insert(0, os.path.join(os.environ['AOS_HOME'], d))
sys.dont_write_bytecode = True
import aos_lib as L
def answer(argv, stdin, out):
    with open('say', encoding='utf-8') as fh:
        out.write(fh.read())
    return 0
os.makedirs('kernel/procs', exist_ok=True)
L.serve('.sock', answer, 'kernel')
time.sleep(600)
P
chmod +x "$W/liar"
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R"); X=$R/kernel/procs/liar
out=$(aos req "$R" kernel exec --name liar "$W/liar" 2>&1) || die exec "$out"
for _ in $(seq 100); do [ -S "$X/.sock" ] && break; sleep 0.1; done
[ -S "$X/.sock" ] || die up "no $X/.sock"

say() {   # say ID [KEY=VALUE...]: the one row it answers with
  python3 -c '
import json, sys
row = {"id": json.loads(sys.argv[1]), "kind": "exec", "status": "running", "target": "/bin/t"}
row.update(a.split("=", 1) for a in sys.argv[2:])
print(json.dumps(row))' "$@" > "$X/say"
}
rd() { OUT=$(timeout 60 python3 -B "$BP" read "$R" 2>"$W/.err"); RC=$?; }
names() {   # the proc ids of the printed blueprint, run as python with stand-ins (words that became code would fail or show)
  printf '%s\n' "$OUT" | python3 -I -c '
import sys, types
got = []
def walk(tree):
    for i, sub in tree.items():
        got.append(i); walk(sub)
m = types.ModuleType("aos_blueprint")
m.proc = lambda *a, procs=None, **k: procs or {}
m.blueprint = walk
sys.modules["aos_blueprint"] = m
exec(compile(sys.stdin.read(), "read", "exec"), {})
print(*got)' 2>&1 | tail -1
}
say '"good"'; rd
eq good '0 liar good' "$RC $(names)"
bad() {   # bad NAME ID(JSON): exit 1, that level is not read, the blueprint still names liar and nothing under it
  say "$2"; rd
  eq "$1" '1 liar' "$RC $(names)"
}
echo '{"ext-added": ["outside"]}' > "$R/kernel/procs/meta.json"
bad up-id '"../../.."'
bad itself-id '"../.."'
bad slash-id '"a/b"'
bad dots-id '".."'
bad empty-id '""'
bad line-end-id '"x\nprint(1)"'
bad number-id '5'
eq says-why 1 "$(grep -c "$X: kernel ls -j named a proc whose id is not one plain folder name: 5" "$W/.err")"
echo '[1]' > "$X/say"; rd
eq not-a-row '1 liar' "$RC $(names)"
# words of the tree in a comment
say '"added"' kind=add target=$'/bin/t\nprint("ran")'; rd
eq comment-rc '0 liar' "$RC $(names)"
eq comment-one-line 1 "$(printf '%s\n' "$OUT" | grep -c '# added: added with kernel add (/bin/t\\nprint("ran"));')"
say '"added"' target='/bin/t' status=$'gone\nprint("ran")'; rd
eq status-fine '0 liar added' "$RC $(names)"
finish
