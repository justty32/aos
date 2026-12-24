#!/usr/bin/env bash
# p-srv-near.sh checks that a role used as seen from a kernel leads to its nearest holder (own, else above, else the top), and never to another while that one is down.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init srv-near "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
case "$W" in "$HOME/aos/scratch/"?*) ;; *) echo 'srv-near: work must be below ~/aos/scratch/' >&2; exit 1;; esac
rm -rf "$W"; mkdir -p "$W"
R=$W/r
P=$R/kernel/procs
LLMS=$P/llms             # a sub-kernel as in today's tree
TEAM=$P/team             # a sub-kernel with a holder of its own
DEEP=$TEAM/kernel/procs/deep
SIB=$P/sib               # a sub-kernel without a holder
BOX=$P/box               # a kernel shut in
roots=()      # instances this test starts processes on

on_root() {   # on_root PID DIR
  [[ $1 =~ ^[1-9][0-9]*$ ]] &&
    tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -Fxq -- "AOS_PROC_SELF=$2"
}

pids_on() {
  local d line state
  for d in /proc/[0-9]*; do
    line=$(cat "$d/stat" 2>/dev/null) || continue
    state=${line##*) }
    [[ -n $state && ${state%% *} != Z ]] || continue
    if on_root "${d##*/}" "$1"; then printf '%s\n' "${d##*/}"; fi
  done
}

cleanup() {
  local root pid
  chmod u+w "$R/kernel/srv" "$TEAM/kernel/srv" 2>/dev/null
  aos-shutdown "$R" >/dev/null 2>&1
  for root in "${roots[@]}"; do
    for pid in $(pids_on "$root"); do kill -9 "$pid" 2>/dev/null; done
  done
}
trap cleanup EXIT

chk() {   # chk NAME MATCHED GOT (MATCHED is the exit code of the condition)
  if [ "$2" -eq 0 ]; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    printf '  got: %s\n' "$3" | sed 's/^/  | /'
  fi
}

bad_setup() {   # bad_setup LABEL TEXT
  fail=$((fail+1)); echo "FAIL setup-$1"
  printf '%s\n' "$2" | sed 's/^/  | /'
  cleanup
  trap - EXIT
  finish
  exit 1
}

must() {   # must LABEL ROOT WORDS...: a request that has to succeed
  local label=$1 out; shift
  out=$(timeout 60 aos req "$@" 2>&1) || bad_setup "$label" "$out"
}

wait_for() {
  local end=$((SECONDS + 8))
  until "$@"; do
    (( SECONDS < end )) || return 1
    sleep 0.1
  done
}

answers() { timeout 10 aos req "$1" state >/dev/null 2>&1; }
no_link() { [[ ! -e $1 && ! -L $1 ]]; }
leads() {   # leads PATH: where the link at PATH leads; "-" when nothing is there, "file" when not a link
  if [[ -L $1 ]]; then
    local text; text=$(readlink -- "$1")
    [[ $text = /* ]] || text=${1%/*}/$text
    realpath -m -s -- "$text"
  elif [[ -e $1 ]]; then echo file
  else echo -; fi
}
link_is() { [[ $(leads "$1") = "$2" ]]; }
relative_to() { [[ -L $1 && $(readlink -- "$1") != /* && $(leads "$1") = "$2" ]]; }

call() {   # call PATH: one llm call to the endpoint at PATH; sets OUT and RC
  OUT=$(printf '{"history":[{"role":"user","text":"x"}]}' | timeout 60 aos req "$1" llm call work 2>&1); RC=$?
}
says() {   # says NAME KERNEL ROLE TAG: a call through KERNEL's path of ROLE is answered by the service with TAG
  call "$2/kernel/srv/$3"
  [[ $RC = 0 && $OUT = *"answer from $4\""* ]]
  chk "$1" "$?" "rc=$RC $OUT"
}
fails() {   # fails NAME KERNEL ROLE: 127, as to a stopped service, and nobody answered
  call "$2/kernel/srv/$3"
  [[ $RC = 127 && $OUT = *"takes no requests now"* && $OUT != *"answer from"* ]]
  chk "$1" "$?" "rc=$RC $OUT"
}
count() { if [[ -e $W/$1/calls ]]; then wc -l <"$W/$1/calls"; else echo 0; fi; }

model() {   # model TAG: the fake model behind the service TAG (counts its calls), and one for the agent's own rounds
  local dir=$W/$1
  mkdir -p "$dir"
  cat >"$dir/fake" <<SH
#!/bin/sh
cat >/dev/null
echo call >>"$dir/calls"
echo '{"text":"answer from $1","calls":[]}'
SH
  printf '#!/bin/sh\ncat >/dev/null\necho %s\n' "'{\"text\":\"ok\",\"calls\":[]}'" >"$dir/own"
  chmod +x "$dir/fake" "$dir/own"
  printf '{"models":[{"name":"fake","llm":["%s"],"flags":[]}],"presets":[{"name":"work","model":"fake"}]}\n' "$dir/fake" >"$dir/conf.json"
}

kern() {   # kern K ID [exec flags...]: a kernel under K
  local k=$1 id=$2; shift 2
  roots+=("$k/kernel/procs/$id")
  must "exec-$id" "$k" kernel exec --name "$id" --log log.txt "$@" "$H/src/kernel"
  wait_for test -S "$k/kernel/procs/$id/kernel/.sock" || bad_setup "$id-up" "$(cat "$k/kernel/procs/$id/log.txt" 2>&1)"
}

agent() {   # agent K ID: a running agent under K
  local k=$1 id=$2
  roots+=("$k/kernel/procs/$id")
  must "exec-$id" "$k" kernel exec --name "$id" --log log "$H/src/fsm-text"
  wait_for answers "$k/kernel/procs/$id" || bad_setup "$id-up" "$(cat "$k/kernel/procs/$id/log" 2>&1)"
}

svc() {   # svc K ID TAG: an llm service under K that answers with TAG (it is an agent too: letters reach it)
  local at=$1/kernel/procs/$2
  model "$3"
  agent "$1" "$2"
  mkdir -p "$at/llm"; ln -sfn "$W/$3/conf.json" "$at/llm/conf.json"
  must "ext-llm-$2" "$at" ext add llm
  must "own-llm-$2" "$at" agent llm set "$W/$3/own"
}

give() {   # give NAME K WORDS...: `kernel srv WORDS` on the kernel K succeeds and prints nothing
  local name=$1 k=$2; shift 2
  OUT=$(timeout 30 aos req "$k" kernel srv "$@" 2>&1); RC=$?
  [[ $RC = 0 && -z $OUT ]]
  chk "$name" "$?" "rc=$RC $OUT"
}

links() { find "$R" -path '*/kernel/srv/*' -printf '%P>%l\n' 2>/dev/null | sort; }

# refused NAME WORD K WORDS...: exit 1, the text holds WORD, and neither K's registry rows nor any link or mark changed
refused() {
  local name=$1 word=$2 k=$3 before after disk disk2; shift 3
  before=$(aos req "$k" kernel ls -j); disk=$(links)
  OUT=$(timeout 30 aos req "$k" kernel srv "$@" 2>&1); RC=$?
  after=$(aos req "$k" kernel ls -j); disk2=$(links)
  [[ $RC = 1 && $OUT = *"$word"* && $before = "$after" && $disk = "$disk2" ]]
  chk "$name" "$?" "rc=$RC $OUT; rows before=$before after=$after; links before=$disk after=$disk2"
}

row() {   # row K ID KEY: the value of KEY in K's `ls -j` row of ID, "-" when there is no such key
  timeout 10 aos req "$1" kernel ls -j | python3 -I -c '
import json, sys
rows = [json.loads(line) for line in sys.stdin]
print(next((r.get(sys.argv[2], "-") for r in rows if r["id"] == sys.argv[1]), "no row"))' "$2" "$3"
}

aos-boot --log log.txt "$R" >"$W/boot" 2>&1 || bad_setup boot "$(cat "$W/boot")"
roots+=("$R")

# ----- A. today's tree: a service two kernels down, no --under: the top's folder only, no mark -----
role=api-proxy
kern "$R" llms
svc "$LLMS" x x
X=$LLMS/kernel/procs/x
give A-srv "$LLMS" x $role
relative_to "$R/kernel/srv/$role" "$X"
chk A-link-at-top "$?" "$(ls -la "$R/kernel/srv" 2>&1)"
marks=$(find "$R" -path '*/kernel/srv/.*')
[[ -z $marks ]]
chk A-no-dot-file "$?" "$marks"
no_link "$LLMS/kernel/srv"
chk A-no-folder-below "$?" "$(ls -la "$LLMS/kernel/srv" 2>&1)"
[[ $(row "$LLMS" x srv) = "$role" && $(row "$LLMS" x srv_under) = - ]]
chk A-ls-j "$?" "$(aos req "$LLMS" kernel ls -j)"
says A-call "$R" $role x
must kill-x "$LLMS" kernel kill x
wait_for no_link "$R/kernel/srv/$role"
call "$R/kernel/srv/$role"
[[ $RC = 127 && $OUT = "aos: $R/kernel/srv/$role takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests" ]]
chk A-stopped-same-text "$?" "rc=$RC $OUT"
must start-x "$LLMS" kernel start x
wait_for link_is "$R/kernel/srv/$role" "$X"
says A-call-again "$R" $role x
must rm-role-x "$LLMS" kernel srv --rm x

# ----- B. a role name of our own -----
role=my-search.v2
svc "$R" own own
give B-srv "$R" own $role
relative_to "$R/kernel/srv/$role" "$P/own"
chk B-link "$?" "$(ls -la "$R/kernel/srv" 2>&1)"
[[ $(row "$R" own srv) = "$role" ]]
chk B-ls-j "$?" "$(aos req "$R" kernel ls -j)"
says B-call "$R" $role own
says B-call-from-below "$LLMS" $role own
must kill-own "$R" kernel kill own
wait_for no_link "$R/kernel/srv/$role"
fails B-stopped "$R" $role
must start-own "$R" kernel start own
wait_for link_is "$R/kernel/srv/$role" "$P/own"
says B-call-again "$R" $role own
give B-rm "$R" --rm own
no_link "$R/kernel/srv/$role"
chk B-link-gone "$?" "$(ls -la "$R/kernel/srv" 2>&1)"

# ----- C. two levels, the same role (and G: what is on the registry list) -----
role=api-local
kern "$R" team
kern "$TEAM" deep
kern "$R" sib
svc "$R" top top
svc "$TEAM" near near
NEAR=$TEAM/kernel/procs/near
give C-srv-top "$R" top $role
give C-srv-under "$TEAM" --under "$TEAM" near $role
relative_to "$TEAM/kernel/srv/$role" "$NEAR"
chk C-link-at-team "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"
relative_to "$TEAM/kernel/srv/.$role" "$NEAR"
chk C-mark-at-team "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"
link_is "$R/kernel/srv/$role" "$P/top" && no_link "$R/kernel/srv/.$role"
chk C-top-untouched "$?" "$(ls -la "$R/kernel/srv" 2>&1)"
[[ $(row "$TEAM" near srv) = "$role" && $(row "$TEAM" near srv_under) = "$TEAM" && $(row "$R" top srv_under) = - ]]
chk C-ls-j "$?" "team: $(aos req "$TEAM" kernel ls -j); top: $(aos req "$R" kernel ls -j)"
reg=$(python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1]))["near"]; print("srv_local" in e, "srv" in e, json.dumps(e.get("srv_local")))' \
  "$TEAM/kernel/registry.json" 2>&1)
[[ $reg = 'True False '* && $reg = *"\"role\": \"$role\""* && $reg = *'"up": 0'* ]]
chk G-registry-srv_local-only "$?" "srv_local there, srv there, value: $reg"
says C-from-top "$R" $role top
says C-from-team "$TEAM" $role near
says C-from-deep "$DEEP" $role near
says C-from-sibling "$SIB" $role top

agent "$DEEP" me
ME=$DEEP/kernel/procs/me
must llm-set-me "$ME" agent llm set '$AOS_HOME/bin/aos' req "$DEEP/kernel/srv/$role" llm call work
OUT=$(timeout 60 aos req "$ME" agent ask -t 30 hi 2>&1); RC=$?
[[ $RC = 0 && $OUT = *"answer from near"* ]]
chk C-agent-under-deep "$?" "rc=$RC $OUT"

mails() { timeout 20 aos req "$1" agent mail ls -a 2>&1; }
has_mail() { [[ $(mails "$1") = *"$2"* ]]; }
OUT=$(echo body | timeout 60 aos req "$ME" agent mail send --to "$DEEP/kernel/srv/$role" near-letter 2>&1); RC=$?
[[ $RC = 0 ]] && wait_for has_mail "$NEAR" near-letter && ! has_mail "$P/top" near-letter
chk C-letter-to-near "$?" "rc=$RC $OUT; near: $(mails "$NEAR"); top: $(mails "$P/top")"

# ----- D. the near holder away -----
must kill-near "$TEAM" kernel kill near
wait_for no_link "$TEAM/kernel/srv/$role"
[[ -L $TEAM/kernel/srv/.$role ]]
chk D-stopped-mark-stays "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"
before=$(count top)
fails D-stopped-team "$TEAM" $role
fails D-stopped-deep "$DEEP" $role
[[ $(count top) = "$before" ]]
chk D-top-not-called "$?" "calls of top: before=$before after=$(count top)"
says D-stopped-top-still "$R" $role top
must start-near "$TEAM" kernel start near
wait_for link_is "$TEAM/kernel/srv/$role" "$NEAR"
says D-started-team "$TEAM" $role near
says D-started-deep "$DEEP" $role near

give D-rm-role "$TEAM" --rm near
no_link "$TEAM/kernel/srv/$role" && no_link "$TEAM/kernel/srv/.$role"
chk D-rm-role-nothing-left "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"
says D-rm-role-team "$TEAM" $role top
says D-rm-role-deep "$DEEP" $role top

give D-srv-again "$TEAM" --under "$TEAM" near $role
must rm-near "$TEAM" kernel rm --kill near
no_link "$TEAM/kernel/srv/$role" && no_link "$TEAM/kernel/srv/.$role"
chk D-removed-nothing-left "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"
says D-removed-team "$TEAM" $role top
says D-removed-deep "$DEEP" $role top

svc "$TEAM" near near
give D-srv-new "$TEAM" --under "$TEAM" near $role
must kill-near2 "$TEAM" kernel kill near
must rename "$TEAM" kernel rename near near2
NEAR=$TEAM/kernel/procs/near2
roots+=("$NEAR")
before=$(count top)
fails D-renamed-stopped "$DEEP" $role
[[ $(count top) = "$before" ]]
chk D-renamed-top-not-called "$?" "calls of top: before=$before after=$(count top)"
must start-near2 "$TEAM" kernel start near2
wait_for link_is "$TEAM/kernel/srv/$role" "$NEAR"
says D-renamed-started "$DEEP" $role near
relative_to "$TEAM/kernel/srv/.$role" "$NEAR"
chk D-renamed-mark "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"

must kill-team "$R" kernel kill team
wait_for no_link "$TEAM/kernel/srv/$role"
before=$(count top)
fails D-kernel-down "$DEEP" $role
[[ $(count top) = "$before" ]]
chk D-kernel-down-top-not-called "$?" "calls of top: before=$before after=$(count top)"
must start-team "$R" kernel start team
wait_for test -S "$TEAM/kernel/.sock" || bad_setup team-back "$(cat "$TEAM/log.txt" 2>&1)"
wait_for link_is "$TEAM/kernel/srv/$role" "$NEAR"
wait_for answers "$NEAR"
says D-kernel-back-team "$TEAM" $role near
wait_for test -S "$DEEP/kernel/.sock"
says D-kernel-back-deep "$DEEP" $role near

# ----- E. refusals, and a change of S -----
wait_for test -S "$DEEP/kernel/.sock" || bad_setup deep-back "$(cat "$DEEP/log.txt" 2>&1)"
svc "$DEEP" other other
refused E-second-holder near2 "$DEEP" --under "$TEAM" other $role
refused E-not-above-sibling "$SIB" "$DEEP" --under "$SIB" other free-role
refused E-not-above-below "$DEEP/kernel/procs/other" "$DEEP" --under "$DEEP/kernel/procs/other" other free-role
refused E-both-at-top "$P/top" "$DEEP" other $role
refused E-move-to-top-held "$P/top" "$TEAM" near2 $role
give E-rm-top "$R" --rm top
says E-near-still "$DEEP" $role near
give E-move-to-top "$TEAM" near2 $role
relative_to "$R/kernel/srv/$role" "$NEAR" && no_link "$TEAM/kernel/srv/$role" && no_link "$TEAM/kernel/srv/.$role"
chk E-moved-links "$?" "top: $(ls -la "$R/kernel/srv" 2>&1); team: $(ls -la "$TEAM/kernel/srv" 2>&1)"
[[ $(row "$TEAM" near2 srv) = "$role" && $(row "$TEAM" near2 srv_under) = - ]]
chk E-moved-ls-j "$?" "$(aos req "$TEAM" kernel ls -j)"
says E-moved-from-sibling "$SIB" $role near

# ----- F. a kernel shut in: the top's folder is out of its reach -----
role=api-proxy
model boxed
printf '{"fs":{"rest":"hidden","ro":["sys"],"rw":["%s"]},"env":["PATH","LANG","AOS_HOME"]}\n' "$W/boxed" >"$W/box.json"
kern "$R" box --ns "$W/box.json"
svc "$BOX" bsvc boxed
before=$(links)
OUT=$(timeout 30 aos req "$BOX" kernel srv bsvc $role 2>&1); RC=$?
[[ $RC = 1 && $OUT = *"--under $BOX"* ]]
chk F-refused-with-call "$?" "rc=$RC $OUT"
[[ $(links) = "$before" ]]
chk F-refused-nothing-changed "$?" "before=$before after=$(links)"
printed=$(grep -oE 'aos req [^ ]+ kernel srv --under [^ ]+ [^ ]+ [A-Za-z0-9_][A-Za-z0-9._-]*' <<<"$OUT" | head -n 1)
printed=${printed%.}
read -r -a words <<<"$printed"
if [[ ${#words[@]} -gt 0 ]]; then
  OUT=$(timeout 30 "${words[@]}" 2>&1); RC=$?
else
  OUT="no call of the form 'aos req <kernel> kernel srv --under <kernel> <id> <role>' in the reason"; RC=1
fi
[[ $RC = 0 && -z $OUT ]]
chk F-printed-call-works "$?" "printed: $printed; rc=$RC $OUT"
relative_to "$BOX/kernel/srv/$role" "$BOX/kernel/procs/bsvc"
chk F-link-in-box "$?" "$(ls -la "$BOX/kernel/srv" 2>&1)"
agent "$BOX" bme
BME=$BOX/kernel/procs/bme
must llm-set-bme "$BME" agent llm set '$AOS_HOME/bin/aos' req "$BOX/kernel/srv/$role" llm call work
OUT=$(timeout 60 aos req "$BME" agent ask -t 30 hi 2>&1); RC=$?
[[ $RC = 0 && $OUT = *"answer from boxed"* ]]
chk F-caller-inside "$?" "rc=$RC $OUT"
outside=$(find "$R/kernel/srv" -name "*$role" 2>/dev/null)
[[ -z $outside ]]
chk F-nothing-at-top "$?" "$outside"

# ----- H. found by the cold review -----
role=spot
svc "$TEAM" n1 n1
svc "$TEAM" n2 n2
N1=$TEAM/kernel/procs/n1; N2=$TEAM/kernel/procs/n2
give H-top "$R" top $role

# the caller's side (a program attached to the holder) is chosen at the nearest holder too
mkdir -p "$P/top/eca"
printf '#!/bin/sh\necho exec-side "$@"\n' >"$P/top/eca/.exec"; chmod +x "$P/top/eca/.exec"
OUT=$(timeout 20 aos call "$DEEP/kernel/srv/$role" eca open 2>&1 </dev/null)
[[ $OUT = *'exec-side open'* ]]
chk H-call-attached "$?" "$OUT"

# giving another role takes the old one's link and mark away
give H-first "$TEAM" --under "$TEAM" n1 $role
give H-second "$TEAM" --under "$TEAM" n1 spot2
no_link "$TEAM/kernel/srv/$role" && no_link "$TEAM/kernel/srv/.$role" && relative_to "$TEAM/kernel/srv/spot2" "$N1"
chk H-changed-role "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"
give H-second-rm "$TEAM" --rm n1

# two hold the role while one is written: the new one keeps its mark when the old one goes
give H-old "$TEAM" --under "$TEAM" n1 $role
must H-staging "$TEAM" kernel exec --stopped --staging --name n1.mv --log log "$H/src/fsm-text"
give H-staging-role "$TEAM" --under "$TEAM" n1.mv $role
must H-publish "$TEAM" kernel rename n1.mv n3
must H-kill-old "$TEAM" kernel kill n1
must H-rm-old "$TEAM" kernel rm --kill n1
relative_to "$TEAM/kernel/srv/.$role" "$TEAM/kernel/procs/n3"
chk H-new-has-mark "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"
fails H-new-stopped "$DEEP" $role
give H-new-rm "$TEAM" --rm n3
says H-after-rm "$DEEP" $role top

# a mark of a role nobody holds there (a call cut half-way) goes when the kernel starts; a link made by hand stays
ln -s ../procs/n2 "$TEAM/kernel/srv/.$role"
ln -s ../procs/n2 "$TEAM/kernel/srv/by-hand"
fails H-left-mark-blocks "$DEEP" $role
must H-kill-team "$R" kernel kill team
must H-start-team "$R" kernel start team
wait_for no_link "$TEAM/kernel/srv/.$role"
chk H-left-mark-gone "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"
relative_to "$TEAM/kernel/srv/by-hand" "$N2"
chk H-hand-link-stays "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"
says H-left-mark-freed "$TEAM" $role top

# a folder that stays shut (the top's) does not hold up a link in another one
wait_for answers "$N2"
wait_for answers "$NEAR"
give H-n2 "$TEAM" --under "$TEAM" n2 spot3
must H-kill-n2 "$TEAM" kernel kill n2
must H-kill-near2 "$TEAM" kernel kill near2
chmod a-w "$R/kernel/srv" "$TEAM/kernel/srv"
must H-start-near2 "$TEAM" kernel start near2
must H-start-n2 "$TEAM" kernel start n2
chmod u+w "$TEAM/kernel/srv"
wait_for link_is "$TEAM/kernel/srv/spot3" "$N2"
chk H-other-folder-not-held-up "$?" "$(ls -la "$TEAM/kernel/srv" 2>&1)"
chmod u+w "$R/kernel/srv"
wait_for link_is "$R/kernel/srv/api-local" "$NEAR"
chk H-top-link-back "$?" "$(ls -la "$R/kernel/srv" 2>&1)"

cleanup
trap - EXIT
finish
