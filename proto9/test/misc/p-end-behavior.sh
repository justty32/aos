#!/usr/bin/env bash
# p-end-behavior.sh checks `kernel exec|set --end-behavior stay|on-failure|always`: what is started again after it ended by itself, how often, and what ls says.
# One root at <work>/r; one probe, its mode is its argument; it counts its runs in P/runs. The shut-in part needs bwrap.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init end-behavior "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/probe"
R=$W/r; PD=$R/kernel/procs; TAB=$(printf '\t')
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
k() { timeout 30 aos req "$R" kernel "$@"; }
call() { OUT=$(k "$@" 2>&1); RC=$?; }
line() { k ls -j | grep -F "\"id\": \"$1\","; }
row() {   # row ID KEY: a value of the proc's row in ls -j ("-": no such key)
  k ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]:
        v = d.get(sys.argv[2], "-"); print(v if isinstance(v, str) else json.dumps(v))' "$1" "$2"; }
rows() { local i=$1 key out=; shift; for key in "$@"; do out="$out${out:+ }$(row "$i" "$key")"; done; printf '%s' "$out"; }   # rows ID KEY...
long() { k ls -l | grep "^$1$TAB"; }      # long ID: its line in ls -l
want_long() { printf '%s\t%s\t%s\t%s' "$1" "$2" "$W/probe" "$3"; }      # want_long ID STATUS FOURTH
columns() { long "$1" | awk -F'\t' '{print NF}'; }
runs() { grep -c '' "$PD/$1/runs" 2>/dev/null; }
is() { [ "$(row "$1" status)" = "$2" ]; }
up() { is "$1" running && [ "$(runs "$1")" = "$2" ]; }      # up ID N: running, in its N-th run
waiting() { [ "$(rows "$1" status restarting)" = "sleeping true" ]; }
gaveup() { [ "$(rows "$1" status gave_up)" = "stopped 3" ]; }
kill9() {   # kill9 ID: SIGKILL from outside, once its TERM trap is set
  local pid; upto 10 test -f "$PD/$1/ready" || die "ready-$1" "$(k ls -j)"
  pid=$(row "$1" pid); [ "$pid" -gt 1 ] 2>/dev/null || die "pid-$1" "[$pid]"
  kill -9 "$pid"
}
conf() { printf '{"restart_tries": 3, "restart_window": 600, "restart_waits": [%s]}\n' "$1" >"$R/kernel/conf.json"; }
reboot() {   # reboot NAME: shut down, forget the ready files, boot
  out=$(aos-shutdown "$R" 2>&1) || die "down-$1" "$out"
  rm -f "$PD"/*/ready
  out=$(aos-boot "$R" 2>&1) || die "boot-$1" "$out"
}

# modes. now: exit 3 at once. stay: stays up, exit 7 on TERM. once3 / once0: the first run exits 3 / 0 after 1.5 s, later runs stay.
# crash: the first run exits 3 after 1.5 s, later ones at once; while <work>/fixed exists it stays.
cat >"$W/probe/.exec" <<SH
#!/bin/bash
P=\$AOS_PROC_SELF
echo \$\$ >>"\$P/runs"
mapfile -t all <"\$P/runs"; n=\${#all[@]}
case \$1 in
  now) exit 3 ;;
  once3) [ "\$n" = 1 ] && { sleep 1.5; exit 3; } ;;
  once0) [ "\$n" = 1 ] && { sleep 1.5; exit 0; } ;;
  crash) if [ ! -e "$W/fixed" ]; then [ "\$n" = 1 ] && sleep 1.5; exit 3; fi ;;
esac
trap 'exit 7' TERM
echo y >"\$P/ready"
while :; do sleep 0.1; done
SH
chmod +x "$W/probe/.exec"

out=$(aos-boot "$R" 2>&1) || die boot "$out"
conf 0.2

# stay (the default, and said): stays down, no key, three columns
call exec --name d -- "$W/probe" once3; [ "$RC" = 0 ] || die exec-d "$OUT"
call exec --name ds --end-behavior stay -- "$W/probe" once3; [ "$RC" = 0 ] || die exec-ds "$OUT"
upto 15 is d stopped; upto 15 is ds stopped; sleep 1
eq default-stay-stays-down 'stopped 3 - - 1' "$(rows d status exit end_behavior restarts) $(runs d)"
eq said-stay-stays-down 'stopped 3 - - 1' "$(rows ds status exit end_behavior restarts) $(runs ds)"
eq plain-proc-three-columns '3 3' "$(columns d) $(columns ds)"

# on-failure: after exit 3
call exec --name f --end-behavior on-failure -- "$W/probe" once3; eq exec-on-failure '0 f' "$RC $OUT"
upto 15 up f 2
eq on-failure-after-exit-3 'running 2 on-failure 1 3 600 - -' "$(row f status) $(runs f) $(rows f end_behavior restarts restart_tries restart_window restarting gave_up)"
eq on-failure-fourth-column "$(want_long f running 'on-failure: 1 of 3 restarts in 600 s')" "$(long f)"

# on-failure: after someone's kill -9 of its pid
call exec --name n9 --end-behavior on-failure -- "$W/probe" stay; [ "$RC" = 0 ] || die exec-n9 "$OUT"
kill9 n9
upto 15 up n9 2
eq on-failure-after-kill-9 'running 2 1' "$(row n9 status) $(runs n9) $(row n9 restarts)"

# on-failure: not after exit 0; always: also after exit 0
call exec --name z --end-behavior on-failure -- "$W/probe" once0; [ "$RC" = 0 ] || die exec-z "$OUT"
upto 15 is z stopped; sleep 1
eq on-failure-not-after-exit-0 'stopped 0 1 0 -' "$(rows z status exit) $(runs z) $(rows z restarts restarting)"
call exec --name a --end-behavior always -- "$W/probe" once0; [ "$RC" = 0 ] || die exec-a "$OUT"
upto 15 up a 2
eq always-after-exit-0 'running 2 always 1' "$(row a status) $(runs a) $(rows a end_behavior restarts)"

# the budget: the first run and 3 tries, then it is left stopped
call exec --name b --end-behavior on-failure -- "$W/probe" crash; [ "$RC" = 0 ] || die exec-b "$OUT"
upto 20 gaveup b; sleep 1
eq budget-gives-up 'stopped 4 3 3 - 3' "$(row b status) $(runs b) $(rows b gave_up restarts restarting exit)"
eq budget-gave-up-column "$(want_long b stopped 'on-failure: gave up after 3 restarts')" "$(long b)"

reboot gave-up
sleep 1
eq gave-up-kept-over-boot 'stopped 3 on-failure 4' "$(rows b status gave_up end_behavior) $(runs b)"
eq gave-up-column-after-boot "$(want_long b stopped 'on-failure: gave up after 3 restarts')" "$(long b)"

# a start clears it, and the tries are all there again
touch "$W/fixed"
call start b; upto 15 up b 5
eq start-after-giving-up-clears '0 running - 0 5' "$RC $(rows b status gave_up restarts) $(runs b)"
upto 10 test -f "$PD/b/ready"; rm -f "$W/fixed"
kill9 b
upto 20 gaveup b; sleep 1
eq start-gives-full-tries-again 'stopped 3 8' "$(rows b status gave_up) $(runs b)"

# stopped on purpose: never started again, though it exits 7 on TERM
call exec --name kl --end-behavior always -- "$W/probe" stay; [ "$RC" = 0 ] || die exec-kl "$OUT"
upto 10 test -f "$PD/kl/ready" || die ready-kl "$(k ls -j)"
call kill kl; sleep 1
eq kill-never-restarted '0 stopped 7 - 1' "$RC $(rows kl status exit restarting) $(runs kl)"
call exec --name sl --end-behavior always -- "$W/probe" stay; [ "$RC" = 0 ] || die exec-sl "$OUT"
upto 10 test -f "$PD/sl/ready" || die ready-sl "$(k ls -j)"
call sleep sl; sleep 1
eq sleep-never-restarted '0 sleeping sleep - 1' "$RC $(rows sl status by restarting) $(runs sl)"

# the kernel stopped while one waits for its next start: woken at the next boot
conf 30
call exec --name w --end-behavior on-failure -- "$W/probe" once3; [ "$RC" = 0 ] || die exec-w "$OUT"
upto 15 waiting w
eq waiting-is-sleeping-restarting 'sleeping self true 1' "$(rows w status by restarting) $(runs w)"
eq waiting-column "$(want_long w sleeping 'on-failure: 0 of 3 restarts in 600 s, starting again soon')" "$(long w)"
conf 0.2
reboot waiting
upto 20 up w 2
eq waiting-woken-at-boot 'running 2 -' "$(row w status) $(runs w) $(row w restarting)"

# killed while it waits: stopped, and the planned start does not come
conf 3
call exec --name kw --end-behavior on-failure -- "$W/probe" once3; [ "$RC" = 0 ] || die exec-kw "$OUT"
upto 15 waiting kw
call kill kw; said="$RC $OUT"
call exec --name sw --end-behavior on-failure -- "$W/probe" once3; [ "$RC" = 0 ] || die exec-sw "$OUT"
call exec --name tw --end-behavior on-failure -- "$W/probe" once3; [ "$RC" = 0 ] || die exec-tw "$OUT"
upto 15 waiting sw; call sleep sw; slept="$RC $OUT"
upto 15 waiting tw; call set tw --end-behavior stay; stayed="$RC $OUT"
sleep 4
eq sleep-while-waiting '0  sleeping sleep - 1' "$slept $(rows sw status by restarting) $(runs sw)"
eq set-stay-while-waiting '0  stopped - 1' "$stayed $(rows tw status restarting) $(runs tw)"
eq kill-while-waiting '0  stopped kill - 1' "$said $(rows kw status by restarting) $(runs kw)"
conf 0.2

# an explicit call that starts it and ends at once: told as a failure, not started again
call exec --name e --end-behavior always -- "$W/probe" now
eq exec-ending-at-once-refused '1 1' "$RC $(printf '%s\n' "$OUT" | grep -c 'e ended at once (exit 3)')"
sleep 1
eq exec-ending-at-once-leaves-nothing ' none' "$(row e status) $([ -e "$PD/e" ] && echo folder || echo none)"
call exec --stopped --name st --end-behavior on-failure -- "$W/probe" now; [ "$RC" = 0 ] || die exec-st "$OUT"
call start st; said=$RC
sleep 1
eq start-ending-at-once-not-again '1 stopped 1 -' "$said $(row st status) $(runs st) $(row st restarting)"

# set on a running proc: --end-behavior alone
call exec --name r -- "$W/probe" stay; [ "$RC" = 0 ] || die exec-r "$OUT"
upto 10 test -f "$PD/r/ready" || die ready-r "$(k ls -j)"
pid=$(row r pid)
call set r --end-behavior on-failure
eq set-on-running '0  running on-failure same 1' "$RC $OUT $(rows r status end_behavior) $([ "$(row r pid)" = "$pid" ] && echo same || echo other) $(runs r)"
refused() {   # refused NAME ID RC TEXT WORDS...: `kernel WORDS` exits RC, says TEXT, and the row of ID stays as it was
  local name=$1 id=$2 rc=$3 text=$4 b; shift 4; b=$(line "$id"); call "$@"
  eq "$name" "$rc said same" "$RC $(printf '%s' "$OUT" | grep -qF -- "$text" && echo said || echo "[$OUT]") $([ -n "$b" ] && [ "$(line "$id")" = "$b" ] && echo same || echo changed)"
}
refused set-combined-on-running-refused r 1 'r is running: stop it first' set r --end-behavior always --env PV_A=1
refused set-other-on-running-refused r 1 'r is running: stop it first' set r --env PV_A=1
refused set-bad-word r 2 '--end-behavior bad: it takes stay, on-failure, always' set r --end-behavior bad
ids=$(k ls)
call exec --name bw --end-behavior bad -- "$W/probe" stay
said=$(printf '%s\n' "$OUT" | grep -cF -- '--end-behavior bad: it takes stay, on-failure, always')
eq exec-bad-word '2 1 same none' "$RC $said $([ "$(k ls)" = "$ids" ] && echo same || echo changed) $([ -e "$PD/bw" ] && echo folder || echo none)"
kill9 r
upto 15 up r 2
eq set-on-running-takes-effect 'running 2 1' "$(row r status) $(runs r) $(row r restarts)"
call set r --end-behavior stay
eq set-stay-takes-it-away '0  - - 3' "$RC $OUT $(rows r end_behavior restarts) $(columns r)"
kill9 r
upto 15 is r stopped; sleep 1
eq set-stay-stays-down 'stopped 2' "$(row r status) $(runs r)"

# shut in: started again shut in
if ! command -v bwrap >/dev/null; then
  echo "NOTE end-behavior: no bwrap, the shut-in part is skipped"
else
  echo '{"fs":{"rest":"hidden","ro":["sys"]}}' >"$W/ns.json"
  call exec --name box --end-behavior on-failure --ns "$W/ns.json" -- "$W/probe" once3; [ "$RC" = 0 ] || die shut-exec "$OUT"
  eq shut-first-run "[\"$W/ns.json\"]" "$(row box ns)"
  upto 20 up box 2
  eq shut-in-again-after-crash "running 2 1 [\"$W/ns.json\"]" "$(row box status) $(runs box) $(rows box restarts ns)"
fi
finish
