#!/usr/bin/env bash
# limits.sh: harness ns-limits: a list of only mem/cpu is no box -- the cgroup caps the whole tree and nothing else changes; any other list still shuts in, a record that cannot be read too.
# Boots kernels of its own at <work>/r (without XDG_RUNTIME_DIR), <work>/r2 (no bwrap on its PATH) and <work>/r3 (a list goes bad). Needs a systemd user session. No PYTHONSAFEPATH (fake-llm).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-limits "$1" "$2"
rm -rf "$W"; mkdir -p "$W/out" "$W/work" "$W/outside" "$W/nobw"
W=$(realpath "$W"); R=$W/r; R2=$W/r2; R3=$W/r3
RUNTIME=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
command -v systemd-run >/dev/null && XDG_RUNTIME_DIR=$RUNTIME systemd-run --user --scope --quiet --collect -p MemoryMax=64M -- true >/dev/null 2>&1 || {
  echo "NOTE ns-limits skipped: no systemd user session here (no PASS counted)"; finish; exit; }
SRV=
trap '[ -n "$SRV" ] && kill "$SRV" 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; aos-shutdown "$R2" >/dev/null 2>&1; aos-shutdown "$R3" >/dev/null 2>&1' EXIT
ok() { if [ "$2" = 0 ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; [ -n "$3" ] && printf '%s\n' "$3" | sed 's/^/  | /'; fi; }
eq() { [ "$2" = "$3" ]; ok "$1" $? "want: $2
got: $3"; }
has() { printf '%s' "$3" | grep -Eq -- "$2"; ok "$1" $? "want /$2/
got: $3"; }
waitfor() { local i; for i in $(seq ${2:-100}); do eval "$1" >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }

echo secret > "$W/outside/file"
python3 -I -c '
import socket, sys
s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(50)
open(sys.argv[1], "w").write(str(s.getsockname()[1]))
while True:
    s.accept()[0].close()' "$W/port" >/dev/null 2>&1 &
SRV=$!
waitfor '[ -s "$W/port" ]'

# the probe: writes what it sees to P/facts, leaves a program under P, then waits; SIGTERM is noted
mkprobe() {   # mkprobe DIR
  mkdir -p "$1"
  cat > "$1/.exec" <<SH
#!/bin/bash
P=\$AOS_PROC_SELF
cg=\$(sed -n 's/^0:://p' /proc/self/cgroup)
big='x=b"x"*(200<<20); print(len(x))'
{
  echo "cg=\$cg"
  echo "memmax=\$(cat /sys/fs/cgroup\$cg/memory.max 2>/dev/null)"
  echo "cpumax=\$(cat /sys/fs/cgroup\$cg/cpu.max 2>/dev/null)"
  echo "net=\$(readlink /proc/self/ns/net)"
  echo "mnt=\$(readlink /proc/self/ns/mnt)"
  echo "home=\$(ls "\$HOME" >/dev/null 2>&1 && echo ok)"
  echo "outside=\$(cat "$W/outside/file" 2>&1)"
  echo "myvar=\${MYVAR-unset}"
  echo "xdg=\${XDG_RUNTIME_DIR-unset}"
  python3 -c "\$big" >/dev/null 2>&1; echo "big=\$?"
  setsid -w python3 -c "\$big" >/dev/null 2>&1; echo "sbig=\$?"
  echo "scg=\$(setsid -w sed -n 's/^0:://p' /proc/self/cgroup)"
  python3 -c 'import socket; socket.create_connection(("127.0.0.1", $(cat "$W/port")), 3)' >/dev/null 2>&1 && echo connect=ok || echo connect=no
  echo done=1
} > "\$P/facts" 2>/dev/null
mkdir -p "\$P/sub"; printf '#!/bin/sh\necho inner-ran\n' > "\$P/sub/.exec"; chmod +x "\$P/sub/.exec"
trap 'echo term > "\$P/term"; exit 0' TERM
while :; do sleep 0.1; done
SH
  chmod +x "$1/.exec"
}
mkprobe "$W/probe"; mkprobe "$W/d\$HOME"
if ! out=$(MYVAR=kept env -u XDG_RUNTIME_DIR aos-boot --log log.txt "$R" 2>&1); then ok boot 1 "$out"; finish; exit 1; fi
R=$(realpath "$R")

fact() { sed -n "s/^$2=//p" "$R/kernel/procs/$1/facts" 2>/dev/null; }
start() {   # start NAME [LIST]... [-- TARGET]: each LIST is JSON text, one --ns file apiece; waits for the facts
  local n=$1 i=0 a=() target=$W/probe; shift
  while [ $# -gt 0 ]; do
    if [ "$1" = -- ]; then target=$2; break; fi
    i=$((i+1)); printf '%s' "$1" > "$W/$n.$i.json"; a+=(--ns "$W/$n.$i.json"); shift
  done
  STARTED=$(aos req "$R" kernel exec --name "$n" --log log "${a[@]}" "$target" 2>&1)
  waitfor "grep -q ^done=1 '$R/kernel/procs/$n/facts'" 150
}
stop() { aos req "$R" kernel kill "$1" >/dev/null 2>&1; }
lsj() { aos req "$R" kernel ls -j 2>/dev/null | grep -F "\"id\": \"$1\""; }
inner() { INNER=$(aos exec "$R/kernel/procs/$1/sub" 2>&1); IRC=$?; }

MNT=$(readlink /proc/self/ns/mnt); NET=$(readlink /proc/self/ns/net)
# ---- limits only ----
start mem '{"mem":"64M"}' || ok mem-start 1 "$STARTED $(cat "$R/kernel/procs/mem/log" 2>/dev/null)"
eq mem-max 67108864 "$(fact mem memmax)"
has mem-scope 'run-.*\.scope$' "$(fact mem cg)"
eq mem-big-child-killed 137 "$(fact mem big)"
eq mem-big-setsid-killed 137 "$(fact mem sbig)"
eq mem-setsid-same-cgroup "$(fact mem cg)" "$(fact mem scg)"
eq mem-mnt-is-kernels "$MNT" "$(fact mem mnt)"
eq mem-net-is-kernels "$NET" "$(fact mem net)"
eq mem-home-readable ok "$(fact mem home)"
eq mem-outside-readable secret "$(fact mem outside)"
eq mem-env-passes kept "$(fact mem myvar)"
eq mem-no-xdg unset "$(fact mem xdg)"
eq mem-network ok "$(fact mem connect)"
P=$R/kernel/procs/mem
eq mem-record '{"mem": "64M"}' "$(cat "$P/ns/list.json" 2>/dev/null)"
row=$(lsj mem); [ -n "$row" ] && ! printf '%s' "$row" | grep -q '"ns"'; ok mem-ls-no-ns $? "$row"
has mem-log-limited "mem started: .*limited by " "$(grep "mem started:" "$R/log.txt" 2>&1)"
inner mem; eq mem-outside-exec-rc 0 "$IRC"; eq mem-outside-exec-out inner-ran "$INNER"
got=$(aos call "$P/sub" 2>&1); rc=$?; eq mem-outside-call "0 inner-ran" "$rc $got"
got=$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1] + "/lib/base"); import aos_path, aos_box; print(aos_box.place(sys.argv[2]))' "$H" "$P" 2>&1)
eq mem-reply-not-filtered None "$got"
stop mem
eq mem-kill-sigterm term "$(cat "$P/term" 2>/dev/null)"
rm -f "$P/facts"
got=$(aos req "$R" kernel start mem 2>&1); waitfor "grep -q ^done=1 '$P/facts'" 150 || ok mem-restart 1 "$got"
eq mem-start-again-keeps-cap 67108864 "$(fact mem memmax)"
stop mem

start both '{"mem":"64M","cpu":0.5}' || ok both-start 1 "$STARTED"
eq both-mem 67108864 "$(fact both memmax)"; eq both-cpu "50000 100000" "$(fact both cpumax)"; eq both-mnt "$MNT" "$(fact both mnt)"
stop both
start two '{"mem":"64M"}' '{"cpu":0.5}' || ok two-start 1 "$STARTED"
eq two-mem 67108864 "$(fact two memmax)"; eq two-cpu "50000 100000" "$(fact two cpumax)"; eq two-mnt "$MNT" "$(fact two mnt)"
stop two
# a very small cpu (1.25% of one CPU): a program of shell words only, so that it is soon done; below 0.01 is refused
mkdir -p "$W/tiny"; cat > "$W/tiny/.exec" <<'SH'
#!/bin/bash
read -r cg < /proc/self/cgroup; read -r max < "/sys/fs/cgroup${cg#0::}/cpu.max"
printf 'cpumax=%s\ndone=1\n' "$max" > "$AOS_PROC_SELF/facts"
exec sleep 60
SH
chmod +x "$W/tiny/.exec"
start tiny '{"cpu":0.0125}' -- "$W/tiny" || ok tiny-start 1 "$STARTED $(cat "$R/kernel/procs/tiny/log" 2>/dev/null)"
eq tiny-cpu "1250 100000" "$(fact tiny cpumax)"
eq tiny-record '{"cpu": 0.0125}' "$(cat "$R/kernel/procs/tiny/ns/list.json" 2>/dev/null)"
stop tiny
echo '{"cpu":0.001}' > "$W/under.json"
got=$(aos req "$R" kernel exec --name under --log log --ns "$W/under.json" "$W/tiny" 2>&1); rc=$?
[ $rc != 0 ] && printf '%s' "$got" | grep -qF "$W/under.json: \"cpu\"" && [ -z "$(lsj under)" ]; ok cpu-under-the-smallest-refused $? "rc=$rc $got"
echo '{"mem":"64M"}' > "$R/kernel/ns.json"
start shmem || ok shmem-start 1 "$STARTED"
eq shared-mem 67108864 "$(fact shmem memmax)"; eq shared-mnt "$MNT" "$(fact shmem mnt)"; eq shared-record '{"mem": "64M"}' "$(cat "$R/kernel/procs/shmem/ns/list.json" 2>/dev/null)"
stop shmem; rm -f "$R/kernel/ns.json"

start dollar '{"mem":"64M"}' -- "$W/d\$HOME" || ok dollar-start 1 "$STARTED $(cat "$R/kernel/procs/dollar/log" 2>/dev/null)"
eq dollar-path-not-expanded 67108864 "$(fact dollar memmax)"
stop dollar
mkdir -p "$W/seven"; printf '#!/bin/sh\nexit 7\n' > "$W/seven/.exec"; chmod +x "$W/seven/.exec"
echo '{"mem":"64M"}' > "$W/seven.json"
got=$(aos req "$R" kernel exec --name seven --log log --ns "$W/seven.json" "$W/seven" 2>&1)
has exit-code 'exit 7' "$got"

# ---- still a box: a program under it is refused from outside ----
boxed() {   # boxed NAME LIST...: starts, is refused from outside (126), is "ns" in ls -j
  local n=$1; shift
  start "$n" "$@" || { ok "$n-start" 1 "$STARTED $(cat "$R/kernel/procs/$n/log" 2>/dev/null)"; return; }
  inner "$n"; eq "box-$n-refused" 126 "$IRC"
  has "box-$n-ls-ns" '"ns"' "$(lsj "$n")"
}
boxed netoff '{"net":"off"}'
eq box-netoff-no-network no "$(fact netoff connect)"
boxed netmem '{"net":"off","mem":"64M"}'
eq box-netmem-capped 67108864 "$(fact netmem memmax)"
boxed psown '{"ps":"own"}'
boxed noenv '{"env":[]}'
boxed empty '{}'
boxed fsopen '{"fs":{"rest":"open"}}'
for n in netoff netmem psown noenv empty fsopen; do stop $n; done
echo '{}' > "$R/kernel/ns.json"
start shempty '{"mem":"64M"}' || ok shempty-start 1 "$STARTED"
inner shempty; eq "box-shared-empty-plus-mem-refused (needs the merge rule of nslist for {} + mem)" 126 "$IRC"
stop shempty; rm -f "$R/kernel/ns.json"

# ---- a start that shuts nothing in changes the record only once its program runs: a refused one leaves the box ----
refusedthen() {   # refusedthen NAME: NAME is stopped and was shut in; its next start, refused by a link at its --log name, then one that succeeds
  local P=$R/kernel/procs/$1 got rc
  rm -f "$P/log"; ln -s /dev/null "$P/log"
  got=$(aos req "$R" kernel start "$1" 2>&1); rc=$?
  [ $rc != 0 ]; ok "$1-start-refused" $? "$got"
  inner "$1"; eq "$1-refused-start-leaves-the-box" 126 "$IRC"
  rm -f "$P/log" "$P/facts"
  got=$(aos req "$R" kernel start "$1" 2>&1); waitfor "grep -q ^done=1 '$P/facts'" 150 || ok "$1-start-again" 1 "$got"
  inner "$1"; eq "$1-runs-after-a-start" 0 "$IRC"
  stop "$1"
}
start tomem '{"net":"off"}' || ok tomem-start 1 "$STARTED"
stop tomem; echo '{"mem":"64M"}' > "$W/tomem.1.json"
refusedthen tomem
eq tomem-record '{"mem": "64M"}' "$(cat "$R/kernel/procs/tomem/ns/list.json" 2>/dev/null)"
echo '{"net":"off"}' > "$R/kernel/ns.json"
start tonone || ok tonone-start 1 "$STARTED"
stop tonone; rm -f "$R/kernel/ns.json"
refusedthen tonone
[ ! -e "$R/kernel/procs/tonone/ns/list.json" ]; ok tonone-record-gone $?

# ---- systemd refuses the value: the program never ran, so the box stays; the word on the pipe decides, not the start of systemd-run
start badcpu '{"net":"off"}' || ok badcpu-start 1 "$STARTED"
stop badcpu; echo '{"cpu":1e12}' > "$W/badcpu.1.json"
got=$(aos req "$R" kernel start badcpu 2>&1); [ $? != 0 ]; ok badcpu-start-refused $? "$got"
inner badcpu; eq badcpu-leaves-the-box 126 "$IRC"
got=$(python3 -I - "$H" "$W/word" <<'PY'
import json, os, sys
sys.path.insert(0, os.path.join(sys.argv[1], 'lib', 'base'))
import aos_path, kernns
kernns.WORD_WAIT = 0.5
P = sys.argv[2] + '/kernel/procs/1'
os.makedirs(P + '/ns')
def case(word, close=True):
    open(P + '/ns/list.json', 'w').write('{}')
    r, w = os.pipe()
    os.write(w, word)
    if close:
        os.close(w)
    why = kernns.record_unboxed(sys.argv[2], P, ({'cpu': 1}, os.fdopen(r, 'rb', buffering=0)))
    return f"{json.load(open(P + '/ns/list.json'))} {bool(why)}"
print(case(b''), case(b'xF'), case(b'x', False), case(b'x'), sep='; ')
PY
)
eq record-only-after-the-word "{} True; {} True; {} True; {'cpu': 1} False" "$got"

# ---- the record decides, fail closed (a fake tree: no kernel) ----
T=$W/fake/kernel/procs
fake() {   # fake NAME: an instance with a program under it; the caller writes NAME/ns/list.json
  mkdir -p "$T/$1/ns" "$T/$1/sub"; printf '#!/bin/sh\necho inner-ran\n' > "$T/$1/sub/.exec"; chmod +x "$T/$1/sub/.exec"
}
rec() {   # rec NAME WANT-RC
  got=$(aos exec "$T/$1/sub" 2>&1); eq "record-$1" "$2" "$?"
}
fake broken; echo '{"mem":' > "$T/broken/ns/list.json"; rec broken 126
fake blank; : > "$T/blank/ns/list.json"; rec blank 126
fake array; echo '["mem"]' > "$T/array/ns/list.json"; rec array 126
fake none; echo '{}' > "$T/none/ns/list.json"; rec none 126
fake huge; python3 -I -c 'import sys; open(sys.argv[1], "w").write("{\"mem\": 1" + " " * (2 << 20) + "}")' "$T/huge/ns/list.json"; rec huge 126
fake deep; python3 -I -c 'import sys; open(sys.argv[1], "w").write("[" * 100000)' "$T/deep/ns/list.json"; rec deep 126
fake link; echo '{"mem":1}' > "$W/fake/limits.json"; ln -s "$W/fake/limits.json" "$T/link/ns/list.json"; rec link 126
fake fifo; mkfifo "$T/fifo/ns/list.json"; rec fifo 126
fake folder; mkdir "$T/folder/ns/list.json"; rec folder 126
fake limits; echo '{"mem":"64M","cpu":1}' > "$T/limits/ns/list.json"; rec limits 0
# one only limited inside one shut in: the outer box still holds it
fake outer; echo '{"net":"off"}' > "$T/outer/ns/list.json"
T=$T/outer/kernel/procs; fake nested; echo '{"mem":1}' > "$T/nested/ns/list.json"; rec nested 126

# ---- a mail to a limited agent arrives; its shell tool is not boxed ----
FAKE=$H/lib/llm/fake-llm
echo '{"mem":"768M"}' > "$W/agent.json"; echo '{"mem":"768M","ps":"own"}' > "$W/agentbox.json"
agent() {   # agent NAME SRC [--ns FILE]
  local n=$1 src=$2 i; shift 2
  got=$(aos req "$R" kernel exec --name "$n" --log log --cwd "$W/work" "$@" "$src" 2>&1)
  for i in $(seq 150); do aos req "$R/kernel/procs/$n" agent status >/dev/null 2>&1 && return 0; sleep 0.1; done
  ok "start-$n" 1 "$got"; return 1
}
agent human "$H/src/human" && agent limited "$H/src/human" --ns "$W/agent.json" && {
  got=$(echo body | aos req "$R/kernel/procs/human" agent mail send --to "$R/kernel/procs/limited" hello-limited 2>&1); rc=$?
  ok letter-sent $rc "$got"
  waitfor "aos req '$R/kernel/procs/limited' agent mail ls -a | grep -q hello-limited" 150
  ok letter-arrives $? "$(aos req "$R/kernel/procs/limited" agent mail ls -a 2>&1)"
}
cp -a "$H/src/fsm-text" "$W/fsm-text"
agent sh "$W/fsm-text" --ns "$W/agent.json" && {
  X=$R/kernel/procs/sh
  aos req "$X" agent llm set "$FAKE" fake >/dev/null 2>&1; aos req "$X" agent tools add "$H/tool/base/shell" >/dev/null 2>&1
  id=$(aos req "$X" agent say "use shell {\"command\":\"cat $W/outside/file\"}")
  has shell-not-boxed secret "$(aos req "$X" agent listen "$id" 2>&1)"
}
for n in human limited sh; do stop $n; done

# ---- the kernel killed: a limited proc lives on and is taken back, like one not shut in ----
aos req "$R" kernel exec --name k1 --log log.txt "$H/src/kernel" >/dev/null 2>&1
K1=$R/kernel/procs/k1
if waitfor "test -S '$K1/.sock'" 150; then
  echo '{"mem":"64M"}' > "$W/k.json"
  aos req "$K1" kernel exec --name low --log log --ns "$W/k.json" "$W/probe" >/dev/null 2>&1
  waitfor "grep -q ^done=1 '$K1/kernel/procs/low/facts'" 150
  lowpid=$(aos req "$K1" kernel ls -j | sed -n 's/.*"pid": \([0-9]*\).*/\1/p')
  kpid=$(cat "$K1/kernel/pid")
  if tr '\0' '\n' < "/proc/$kpid/environ" 2>/dev/null | grep -qxF "AOS_PROC_SELF=$K1"; then
    kill -9 "$kpid"; sleep 1
    [ -d "/proc/$lowpid" ]; ok limited-lives-without-kernel $?
    waitfor "aos req '$R' kernel ls -j | grep -F '\"id\": \"k1\"' | grep -q stopped"
    aos req "$R" kernel start k1 >/dev/null 2>&1
    waitfor "test -S '$K1/.sock' && aos req '$K1' kernel ls -j" 150
    has limited-taken-back 'low was running .*taken back as running' "$(cat "$K1/log.txt" 2>/dev/null)"
    eq limited-same-pid "$lowpid" "$(aos req "$K1" kernel ls -j | sed -n 's/.*"pid": \([0-9]*\).*/\1/p')"
    aos req "$K1" kernel kill low >/dev/null 2>&1
    waitfor "test ! -d '/proc/$lowpid'"; ok limited-taken-back-killed $?
  else ok k1-pid 1 "pid $kpid is not k1's"; fi
else ok k1-start 1; fi
stop k1

# ---- no bwrap on the kernel's PATH ----
for d in /usr/bin /bin; do for f in "$d"/*; do n=${f##*/}; [ "$n" = bwrap ] || [ -e "$W/nobw/$n" ] || ln -s "$f" "$W/nobw/$n"; done; done 2>/dev/null
if out=$(env PATH="$H/bin:$W/nobw" aos-boot "$R2" 2>&1); then
  R2=$(realpath "$R2")
  echo '{"mem":"64M"}' > "$W/nb.json"; echo '{"ps":"own"}' > "$W/nbbox.json"
  got=$(aos req "$R2" kernel exec --name m --log log --ns "$W/nb.json" "$W/probe" 2>&1); rc=$?
  ok nobwrap-limited-starts $rc "$got"
  waitfor "grep -q ^done=1 '$R2/kernel/procs/m/facts'" 150
  eq nobwrap-limited-capped 67108864 "$(sed -n 's/^memmax=//p' "$R2/kernel/procs/m/facts" 2>/dev/null)"
  got=$(aos req "$R2" kernel exec --name b --log log --ns "$W/nbbox.json" "$W/probe" 2>&1); rc=$?
  [ $rc != 0 ] && printf '%s' "$got" | grep -q 'no bwrap'; ok nobwrap-boxed-says-why $? "rc=$rc $got"
  aos req "$R2" kernel kill m >/dev/null 2>&1
else ok boot-nobwrap 1 "$out"; fi

# ---- the kernel's own list a fifo: nobody waits on it (old code does: a writer lets it go, so that the harness goes on) ----
rm -f "$R/kernel/ns.json"; mkfifo "$R/kernel/ns.json"
timeout 10 aos req "$R" kernel exec --name pipe --log log "$W/tiny" > "$W/pipe.out" 2>&1 & ask=$!
sleep 1
timeout 10 aos req "$R" kernel ls -j >/dev/null 2>&1; ok fifo-list-kernel-answers $?
wait $ask; rc=$?
[ $rc != 0 ] && [ $rc != 124 ] && grep -q 'not a regular file' "$W/pipe.out"; ok fifo-list-exec-refused $? "rc=$rc $(cat "$W/pipe.out")"
timeout 5 sh -c ': > "$1"' sh "$R/kernel/ns.json" 2>/dev/null; rm -f "$R/kernel/ns.json"

# ---- a list goes bad while the kernel is down: only its proc is not started ----
mkdir -p "$W/nap"; printf '#!/bin/sh\nexec sleep 60\n' > "$W/nap/.exec"; chmod +x "$W/nap/.exec"
state() { aos req "$R3" kernel ls -j 2>/dev/null | grep -F "\"id\": \"$1\"" | sed -n 's/.*"status": "\([a-z]*\)".*/\1/p'; }
if out=$(aos-boot --log log.txt "$R3" 2>&1); then
  R3=$(realpath "$R3"); echo '{"cpu":1}' > "$W/bad.json"
  got=$(aos req "$R3" kernel exec --name bad --log log --ns "$W/bad.json" "$W/nap" 2>&1) || ok bad-list-first-start 1 "$got"
  for n in one two; do aos req "$R3" kernel exec --name $n --log log "$W/nap" >/dev/null 2>&1; done
  aos-shutdown "$R3" >/dev/null 2>&1; echo '{"cpu":1e999}' > "$W/bad.json"
  got=$(timeout 60 aos-boot --log log.txt "$R3" 2>&1); ok bad-list-kernel-boots $? "$got"
  waitfor '[ "$(state one) $(state two) $(state bad)" = "running running sleeping" ]'
  eq bad-list-states "running running sleeping" "$(state one) $(state two) $(state bad)"
  has bad-list-log-names-it "$W/bad.json" "$(cat "$R3/log.txt" 2>/dev/null)"
  got=$(aos req "$R3" kernel exec --name no --log log --ns "$W/bad.json" "$W/nap" 2>&1); rc=$?
  [ $rc != 0 ] && printf '%s' "$got" | grep -qF "$W/bad.json: \"cpu\"" && ! printf '%s' "$got" | grep -q 'internal error'; ok bad-list-exec-says-why $? "rc=$rc $got"
  rows=$(aos req "$R3" kernel ls -j 2>&1); printf '%s' "$rows" | grep -qF '"id": "one"' && ! printf '%s' "$rows" | grep -qF '"id": "no"'; ok bad-list-exec-leaves-nothing $? "$rows"
else ok boot-r3 1 "$out"; fi
finish
