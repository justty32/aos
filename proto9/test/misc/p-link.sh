#!/usr/bin/env bash
# p-link.sh checks that aos-link, alone and run by aos-boot, makes the symbolic links that each kernel's kernel/links.json names, and no other change.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init link "$1" "$2"
rm -rf "$W"; mkdir -p "$W/s/kernel/srv" "$W/out" "$W/work"
R=$W/r; S=$W/s; C=$S/kernel/links.json      # S: a root that is never booted: the cases of aos-link alone
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT

tree() { find "$S" -mindepth 1 ! -name links.json -printf '%P %y %l\n' | sort; }      # all in S: place, type, link text
links() { local p; for p; do echo "$p $(readlink "$p")"; done; }
via() { timeout 20 aos req "$1" state 2>&1 | grep -o 'takes no requests now\|^running$'; }
up() { local i; for i in $(seq 100); do [ "$(via "$1")" = running ] && return; sleep 0.1; done; return 1; }
boot() { timeout 60 aos-boot "$R" >"$W/boot.out" 2>"$W/boot.err"; echo "rc=$?"; grep -v '^aos-boot: up: ' "$W/boot.out"; cat "$W/boot.err"; }
must() { "$@" >"$W/setup" 2>&1 || { fail=$((fail+1)); echo "FAIL setup: $*"; sed 's/^/  | /' "$W/setup"; finish; exit 1; }; }

# No links.json: a link made by hand stays. With one: made (folders too), repointed, never removed.
ln -s ../procs/hand "$S/kernel/srv/hand"
mkdir -p "$S/kernel/procs/one" "$S/kernel/procs/two" "$W/elsewhere"      # real targets: a missing one is warned of (below)
t none-silent 0 '' '' aos-link "$S"
printf '{"kernel/srv/a": "kernel/procs/one", "shared/x": "kernel/procs/one", "%s/abs/y": "%s/elsewhere"}' "$S" "$W" >"$C"
t made 0 "$S/kernel/srv/a -> ../procs/one
$S/shared/x -> ../kernel/procs/one
$S/abs/y -> $W/elsewhere" '' aos-link "$S"
t hand-link-stays 0 '../procs/hand' '' readlink "$S/kernel/srv/hand"
t second-run-silent 0 '' '' aos-link "$S"
echo '{"kernel/srv/a": "kernel/procs/two"}' >"$C"
t repointed 0 "$S/kernel/srv/a -> ../procs/two (it was -> ../procs/one)" '' aos-link "$S"
t entry-out-link-stays 0 "$S/shared/x ../kernel/procs/one
$S/abs/y $W/elsewhere" '' links "$S/shared/x" "$S/abs/y"

# Places that may not be: each is said, nothing is written there, the other entries are done.
ln -s "$W/out" "$S/via"; echo mine >"$S/plain"; mkdir "$S/dir"
before=$(tree)
python3 -I -c 'import json, sys
json.dump({p: "kernel/procs/two" for p in sys.argv[1:]}, sys.stdout)' ../x "$W/out/abs" . kernel/./procs/a kernel/procs/a/y \
    via/x plain dir good >"$C"
cut_why() { "$@" 2> >(sed 's/, not a folder: .*/, not a folder: <why>/' >&2); local rc=$?; wait $!; return $rc; }      # kernfd's advice is long
no() { echo "aos-link: $1: a place is inside $S and not in its kernel/procs/"; }
t refused 1 "$S/good -> kernel/procs/two" "$(no ../x; no ../out/abs; no .; no kernel/procs/a; no kernel/procs/a/y)
aos-link: $S/via is a symbolic link (to $W/out), not a folder: <why>
aos-link: $S/plain is there and is not a symbolic link: left alone
aos-link: $S/dir is there and is not a symbolic link: left alone" cut_why aos-link "$S"
t refused-writes-nothing 0 "$(printf '%s\ngood l kernel/procs/two\n' "$before" | sort)" '' tree
t refused-outside-empty 0 '' '' find "$W" -path "$W/x" -o -path "$W/out/*"
t plain-file-kept 0 'mine' '' cat "$S/plain"

# Nested, three levels, one place text; an added proc and a "kernel" folder that is a link are not entered.
K1=$S/kernel/procs/k; K2=$K1/kernel/procs/j
for d in "$K1" "$K2" "$W/added" "$W/far"; do mkdir -p "$d/kernel"; echo '{"shared/api": "t"}' >"$d/kernel/links.json"; done
echo '{"shared/api": "t"}' >"$C"; mkdir -p "$S/kernel/procs/l" "$S/t" "$K1/t" "$K2/t"
ln -s "$W/added" "$S/kernel/procs/added"; ln -s "$W/far/kernel" "$S/kernel/procs/l/kernel"
t nested 0 "$S/shared/api -> ../t
$K1/shared/api -> ../t
$K2/shared/api -> ../t" '' aos-link "$S"
t not-entered 0 '' '' find "$W/added" "$W/far" -name api

# A file refused whole: nothing changes for that kernel, the kernel below is still done. A FIFO does not hang.
whole() {      # whole NAME WHY-REGEX: the file at $C is as the caller left it
  rm -f "$K1/shared/api"; before=$(links "$S/shared/api")
  timeout 20 aos-link "$S" >"$W/o" 2>"$W/e"; local rc=$?
  t "$1" 0 "1 $K1/shared/api -> ../t 1 1" '' echo "$rc $(cat "$W/o") $(grep -c '' "$W/e") $(grep -c "^aos-link: $C$2" "$W/e")"
  t "$1-unchanged" 0 "$before" '' links "$S/shared/api"
}
echo '{"shared/api": "u",' >"$C";              whole not-json ': '
echo '["shared/api", "u"]' >"$C";              whole an-array ' is not an object of '
echo '{"shared/api": "u", "new": 1}' >"$C";    whole not-a-string ' is not an object of '
echo '{"shared/api": "u", "shared/api": "v"}' >"$C"; whole place-twice ': the place shared/api is there twice$'
echo '{"shared/api": "u", "./shared//api": "v"}' >"$C"; whole place-two-ways ': the place shared/api is there twice$'
python3 -c 'print("[" * 200000)' >"$C";        whole deep ': '
rm "$C"; echo '{"shared/api": "u"}' >"$W/far.json"; ln -s "$W/far.json" "$C"; whole file-is-a-link ' is a symbolic link '
rm "$C"; mkfifo "$C";                          whole fifo ' is a FIFO, '
# A sub-tree whose kernel/procs is a link back up: not entered, and no endless walk. A line break in a place forges no line.
rm "$C"; mv "$K1/kernel/procs" "$W/kept"; ln -s ../.. "$K1/kernel/procs"; echo '{"n\naos-boot: up: x": "t"}' >"$K1/kernel/links.json"
t procs-link-not-entered 0 "$K1/n?aos-boot: up: x -> t" '' timeout 10 aos-link "$S"
t no-root 2 '' "aos-link: no kernel at $W/nope, or bad use; see aos-link --help" aos-link --check "$W/nope"

# A target that is not there: the link is made and warned of, exit 0; so at a second run, which changes nothing.
F=$W/f; G=$F/kernel/links.json; mkdir -p "$F/kernel/procs/one" "$F/kernel/srv"
echo '{"kernel/srv/a": "kernel/procs/none"}' >"$G"
warn="aos-link: warning: $F/kernel/srv/a: its target kernel/procs/none is not there"
t dangling-made 0 "$F/kernel/srv/a -> ../procs/none" "$warn" aos-link "$F"
t dangling-again 0 '' "$warn" aos-link "$F"

# An absolute place may spell the root another way than it is given; a place behind a link stays refused; two spellings are one place.
ln -s "$F" "$W/fl"; ln -s "$W/out" "$F/via"
printf '{"%s/abs/real": "kernel/procs/one"}' "$F" >"$G"
t real-place-linked-root 0 "$W/fl/abs/real -> ../kernel/procs/one" '' aos-link "$W/fl"
printf '{"%s/abs/linked": "kernel/procs/one"}' "$W/fl" >"$G"
t linked-place-real-root 0 "$F/abs/linked -> ../kernel/procs/one" '' aos-link "$F"
printf '{"%s/via/x": "kernel/procs/one"}' "$W/fl" >"$G"
t linked-place-behind-link 1 '' "aos-link: $F/via is a symbolic link (to $W/out), not a folder: <why>" cut_why aos-link "$F"
printf '{"%s/abs/real": "kernel/procs/one", "abs/real": "kernel/procs/one"}' "$W/fl" >"$G"
t two-spellings 1 '' "aos-link: $G: the place abs/real is there twice" aos-link "$F"
t outside-both-still-refused 0 '' '' find "$W/out" -mindepth 1

# What cannot be read or written is named by its real path, not by an fd.
chmod 000 "$G"; t unreadable-file 1 '' "aos-link: $G: Permission denied" aos-link "$F"; chmod 600 "$G"
echo '{"ro/x": "kernel/procs/one"}' >"$G"; mkdir "$F/ro"; chmod 500 "$F/ro"
t unwritable-folder 1 '' "aos-link: $F/ro/x: Permission denied" aos-link "$F"; chmod 700 "$F/ro"

# The fixed links of a role (an older kernel's registry): told in one line with what to write, until links.json names them.
O=$W/o2; OC=$O/kernel/links.json; N=$O/kernel/procs/llms; A=$N/kernel/procs/api
mkdir -p "$O/kernel/procs/web" "$A" "$O/kernel/procs/llms"
echo '{"web": {"srv": "webchat", "status": "running"}, "llms": {}, "odd": {"srv": "a/b"}, "n": {"srv": 3}}' >"$O/kernel/registry.json"
echo '{"api": {"srv": "api-proxy"}}' >"$N/kernel/registry.json"
who="aos-link: the proc $O/kernel/procs/web had the fixed link kernel/srv/webchat and the proc $A had the fixed link kernel/srv/api-proxy from an older kernel, and nothing makes them now:"
a='"kernel/srv/webchat": "kernel/procs/web"'; b='"kernel/srv/api-proxy": "kernel/procs/llms/kernel/procs/api"'
t old-role-no-file 0 '' "$who put this into $OC and run aos-link: {$a, $b}" aos-link "$O"
t old-role-check 1 '' "$who put this into $OC and run aos-link: {$a, $b}" aos-link --check "$O"
t old-role-writes-nothing 0 '' '' find "$O" -name links.json
echo '{"shared/x": "kernel/procs/web"}' >"$OC"
t old-role-other-entry 0 "$O/shared/x -> ../kernel/procs/web" "$who add this to $OC and run aos-link: $a, $b" aos-link "$O"
echo "{$a}" >"$OC"
one="aos-link: the proc $A had the fixed link kernel/srv/api-proxy from an older kernel, and nothing makes it now:"
t old-role-nested-only 0 "$O/kernel/srv/webchat -> ../procs/web" "$one add this to $OC and run aos-link: $b" aos-link "$O"
echo "{$a, $b}" >"$OC"
t old-role-named 0 "$O/kernel/srv/api-proxy -> ../procs/llms/kernel/procs/api" '' aos-link "$O"
rm "$OC" "$O/kernel/srv/webchat" "$O/kernel/srv/api-proxy"; echo 'nope' >"$N/kernel/registry.json"; echo '[1]' >"$O/kernel/registry.json"
t odd-registry-silent 0 '' '' aos-link "$O"

# eca open says when the eca kernel's fixed link is not there, or leads to nothing.
E=$W/eca; mkdir -p "$E/kernel/srv" "$E/kernel/procs/k/kernel"; ln -s ../procs/gone "$E/kernel/srv/dead"
why() { python3 -I -c 'import sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1] + "/lib/base")
import aos_path, agentecaslot
for k in sys.argv[2:]:
    print(agentecaslot.unreachable_why(k, "SAID"))' "$H" "$@"; }
t eca-why 0 "the fixed link $E/kernel/srv/eca is not there; $E/kernel/links.json is the file that names it, and aos-link makes it
the fixed link $E/kernel/procs/k/kernel/srv/eca is not there; $E/kernel/procs/k/kernel/links.json is the file that names it, and aos-link makes it
the link $E/kernel/srv/dead leads to nothing: its target ../procs/gone is not there; $E/kernel/links.json is the file that names it
SAID
SAID
SAID" '' why "$E/kernel/srv/eca" "$E/kernel/procs/k/kernel/srv/eca" "$E/kernel/srv/dead" "$E/kernel/procs/nope" "$E/kernel/srv" "$W/no-root/x"

# aos-boot, on a root with a sub-kernel: a hand-made link and no links.json first.
K=$R/kernel/procs/k2; L=$R/kernel/srv/svc; KL=$K/kernel/srv/svc; H1=$R/kernel/srv/hand; H2=$K/kernel/srv/hand
must aos-boot "$R"
must aos req "$R" kernel exec --name svc --cwd "$W/work" "$H/src/fsm-text"
must aos req "$R" kernel exec --name k2 --cwd "$W/work" "$H/src/kernel"
must up "$K"
must aos req "$K" kernel exec --name own --cwd "$W/work" "$H/src/fsm-text"
must aos-shutdown "$R"
mkdir -p "$R/kernel/srv" "$K/kernel/srv"; ln -s ../procs/svc "$H1"; ln -s ../procs/own "$H2"
t boot-no-conf 0 'rc=0' '' boot
must aos-shutdown "$R"
echo '{"kernel/srv/svc": "kernel/procs/svc"}' >"$R/kernel/links.json"
echo '{"kernel/srv/svc": "kernel/procs/own"}' >"$K/kernel/links.json"
t boot-makes-links 0 "rc=0
$L -> ../procs/svc
$KL -> ../procs/own" '' boot
must up "$L"; must up "$KL"
t check-running 0 "$L	kernel/procs/svc	running
$KL	kernel/procs/own	running" '' aos-link --check "$R"

# A stopped service: its link stays and leads to it only, never to the one at the same place in the other kernel.
must aos req "$R" kernel kill svc
t stopped-link-fails 0 'takes no requests now' '' via "$L"
t stopped-other-answers 0 'running' '' via "$KL"
t stopped-link-stays 0 "$L ../procs/svc" '' links "$L"
out=$(aos-link --check "$R"); rc=$?
t check-stopped 0 '0 2 1' '' echo "$rc $(grep -c '' <<<"$out") $(head -1 <<<"$out" | grep -c 'takes no requests now')"
must aos req "$R" kernel start svc
must up "$L"
must aos req "$K" kernel kill own
t sub-own-stopped 0 'takes no requests now' '' via "$KL"
t started-same-link 0 'running' '' via "$L"

# --check: a plain folder answers nothing and is no fault; a link not as the file says and a target not there are. Nothing changes.
echo '{"kernel/srv/svc": "kernel/srv"}' >"$K/kernel/links.json"; ln -sfn . "$KL"
out=$(aos-link --check "$R" 2>&1); rc=$?
t check-plain-folder 0 "0 1" '' echo "$rc $(grep -c "^$KL	kernel/srv	" <<<"$out")"
ln -sfn ../procs/else "$L"
echo '{"kernel/srv/svc": "kernel/procs/nowhere"}' >"$K/kernel/links.json"; ln -sfn ../procs/nowhere "$KL"
t check-wrong 1 '' "aos-link: $L is not as the file says: run aos-link
aos-link: $KL: its target kernel/procs/nowhere is not there" aos-link --check "$R"
t check-changes-nothing 0 "$L ../procs/else
$KL ../procs/nowhere" '' links "$L" "$KL"

# A bad links.json does not stop the boot.
must aos-shutdown "$R"
echo nope >"$K/kernel/links.json"
boot >"$W/bad"
t boot-bad-file 0 "rc=0
$L -> ../procs/svc (it was -> ../procs/else)" '' head -2 "$W/bad"
t boot-bad-file-one-line 0 '3 1' '' echo "$(grep -c '' "$W/bad") $(sed -n 3p "$W/bad" | grep -c "^aos-link: $K/kernel/links.json: ")"

# A registry of before, with roles in it: the kernel comes up, says nothing of them and leaves every link alone.
must aos-shutdown "$R"
rm "$K/kernel/links.json"
before=$(links "$L" "$KL" "$H1" "$H2")
must python3 -I -c 'import json, sys
d = json.load(open(sys.argv[1]))
d["svc"]["srv"] = "svc"
d["k2"]["srv_local"] = {"role": "x", "up": 0}
json.dump(d, open(sys.argv[1], "w"))' "$R/kernel/registry.json"
t old-registry-boot 0 'rc=0' '' boot
must up "$L"
t old-registry-ls 0 '2 0' '' eval 'o=$(aos req "$R" kernel ls -j); echo "$(grep -c "\"id\"" <<<"$o") $(grep -c "\"srv" <<<"$o")"'
t old-registry-links 0 "$before" '' links "$L" "$KL" "$H1" "$H2"
must aos req "$R" kernel kill svc
t old-registry-kill-links 0 "$before" '' links "$L" "$KL" "$H1" "$H2"
aos req "$R" kernel srv a b >"$W/word" 2>&1; rc=$?
t kernel-srv-unknown 0 '2' '' echo "$rc"
must aos-shutdown "$R"
t shutdown-links 0 "$before" '' links "$L" "$KL" "$H1" "$H2"
# A boot on a registry with a role and no links.json says it, before the new kernel drops "srv".
rm "$R/kernel/links.json"
must python3 -I -c 'import json, sys
d = json.load(open(sys.argv[1]))
d["svc"]["srv"] = "svc"
json.dump(d, open(sys.argv[1], "w"))' "$R/kernel/registry.json"
boot >"$W/old"
said="aos-link: the proc $R/kernel/procs/svc had the fixed link kernel/srv/svc from an older kernel, and nothing makes it now:"
said="$said put this into $R/kernel/links.json and run aos-link: {\"kernel/srv/svc\": \"kernel/procs/svc\"}"
t boot-says-old-role 0 '1' '' grep -cF "$said" "$W/old"
must aos-shutdown "$R"
finish
