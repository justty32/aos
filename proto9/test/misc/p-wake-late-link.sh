#!/usr/bin/env bash
# p-wake-late-link.sh checks that the procs of a plain kernel with a shared kernel/ns.json wake by themselves after a boot when the link that list names is made only later.
# Tree: r (kernel; its kernel/links.json names kernel/srv/svc) / svc (the service) and k (plain kernel, shared list: only that link) / a (agent), see (a program), dead. Real bwrap, fake llm.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init wake-late-link "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/work" "$W/kwork"
R=$W/r; K=$R/kernel/procs/k; LINK=$R/kernel/srv/svc; CONF=$R/kernel/links.json
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
ok() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
must() { "$@" >"$W/setup" 2>&1 || { fail=$((fail+1)); echo "FAIL setup: $*"; sed 's/^/  | /' "$W/setup"; finish; exit 1; }; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
row() {   # row ID KEY: a value of the row of k's proc in ls -j ("-": no such key)
  aos req "$K" kernel ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]: print(d.get(sys.argv[2], "-"))' "$1" "$2"; }
is() { [ "$(row "$1" status)" = "$2" ]; }
all() { echo $(for p in a see dead; do row $p status; done); }
has() { [ -s "$K/kernel/procs/see/saw" ]; }

# see writes what it finds inside: the service's sock by the link's name, and whether the rest of the service's kernel is hidden.
printf '#!/bin/sh\n{ [ -S "%s/.sock" ] && echo sock; [ -e "%s/kernel/registry.json" ] || echo hidden; } >"$AOS_PROC_SELF/saw"\nexec sleep 600\n' "$LINK" "$R" >"$W/see"
chmod +x "$W/see"
must aos-boot "$R"
must aos req "$R" kernel exec --name svc --cwd "$W/work" "$H/src/fsm-text"
must aos req "$R" kernel exec --name k --cwd "$W/kwork" "$H/src/kernel"
must upto 20 aos req "$K" kernel ls
echo '{"kernel/srv/svc": "kernel/procs/svc"}' >"$W/links.json"
cp "$W/links.json" "$CONF"; must aos-link "$R"
printf '{"fs": {"rest": "hidden", "ro": ["sys", "%s"]}, "ps": "own"}\n' "$LINK" >"$K/kernel/ns.json"
for p in a dead; do must aos req "$K" kernel exec --name $p --cwd "$W/kwork" "$H/src/fsm-text"; done
must aos req "$K" kernel exec --name see --cwd "$W/kwork" "$W/see"
must upto 20 has
ok shut-in "sock hidden" "$(echo $(cat "$K/kernel/procs/see/saw"))"

# The link is there before any proc wakes (aos-boot makes it): all wake at the first try.
must aos-shutdown "$R"; rm "$LINK"
must aos-boot "$R"
for p in a dead see; do upto 20 is $p running; done; ok link-by-boot 'running running running' "$(all)"

# Neither link nor entry at boot; k's procs sleep and say why until someone makes the link.
must aos-shutdown "$R"; rm "$LINK" "$CONF" "$K/kernel/procs/see/saw"
must aos-boot "$R"
upto 20 aos req "$K" kernel ls
sleep 2
ok asleep-while-no-link 'sleeping sleeping sleeping' "$(all)"
ok says-why "1 1" "$(row a unwoken | grep -c "$LINK does not exist") $(row a unwoken | grep -c "$K/kernel/ns.json")"
must aos req "$K" kernel kill dead
cp "$W/links.json" "$CONF"; must aos-link "$R"
upto 30 is a running; upto 30 is see running
ok woken-by-itself 'running running stopped' "$(all)"
ok no-reason-left '- -' "$(row a unwoken) $(row see unwoken)"
upto 20 aos req "$K/kernel/procs/a" agent status; ok agent-answers 0 $?
upto 20 has; ok shut-in-again "sock hidden" "$(echo $(cat "$K/kernel/procs/see/saw"))"
finish
