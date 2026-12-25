#!/usr/bin/env bash
# proc.sh: harness ns-proc: rest hidden has its own /proc; `kernel kill` takes a setsid child; rest ro hides the session bus; the temp folder is emptied.
# Boots a kernel of its own at <work>/r. Sleepers carry a name made for this run and are only ever stopped by the pid they wrote.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-proc "$1" "$2"
rm -rf "$W"; mkdir -p "$W/out"
O=$W/out; FS="\"ro\":[\"sys\"],\"rw\":[\"$O\"]"      # what a box needs to run bash: the system folders, and one folder to write in
R=$W/r
TAG=aossectest-$RANDOM$RANDOM
trap 'for f in "$O"/*.pid; do [ -f "$f" ] && kill -9 "$(cat "$f")" 2>/dev/null; done; aos-shutdown "$R" >/dev/null 2>&1' EXIT
if ! out=$(aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; echo "$NAME: 0 pass, 1 fail"; exit 1; fi

mk() {   # mk NAME BODY: a source folder whose .exec is BODY (bash)
  mkdir -p "$W/$1"; printf '#!/usr/bin/env bash\n%s\n' "$2" > "$W/$1/.exec"; chmod +x "$W/$1/.exec"
}
run() {   # run NAME LIST: start the folder NAME shut in by LIST; waits for its `done` file (or `up`)
  echo "$2" > "$W/$1.json"
  aos req "$R" kernel exec --log "$1.log" --ns "$W/$1.json" "$W/$1" 2>&1
}
waitfor() { local i; for i in $(seq 80); do [ -e "$1" ] && return 0; sleep 0.1; done; return 1; }
ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; [ -n "$3" ] && printf '%s\n' "$3" | sed 's/^/  | /'; fi; }

# 1. rest hidden, no ps: /proc is the box's own
mk own "ls /proc | grep -c '^[0-9]' > \"$O/own.count\"; kill -0 $$ 2>/dev/null; echo \$? > \"$O/own.kill\"; echo y > \"$O/own.done\""
run own "{\"fs\":{$FS},\"net\":\"off\"}" >/dev/null
if waitfor "$O/own.done"; then
  host=$(ls /proc | grep -c '^[0-9]'); c=$(cat "$O/own.count"); k=$(cat "$O/own.kill")
  ok "hidden-no-ps-few-pids (box $c, host $host)" $([ "$c" -lt 10 ] && echo 1 || echo 0)
  ok "hidden-no-ps-cannot-signal-outside" $([ "$k" != 0 ] && echo 1 || echo 0)
else ok hidden-no-ps-ran 0 "$(cat "$R/kernel/procs/own/own.log" 2>/dev/null)"; fi
aos req "$R" kernel kill own >/dev/null 2>&1

# 2. setsid child: gone after kernel kill, for every list
n=0
for list in "{\"fs\":{$FS}}" "{\"fs\":{\"rest\":\"open\"}}" "{\"fs\":{\"rest\":\"ro\",\"rw\":[\"$O\"]}}" '{}'; do
  n=$((n+1)); nm=ss$n
  mk $nm "setsid bash -c 'echo \$\$ > \"$O/$nm.pid\"; exec -a $TAG-$nm sleep 300' </dev/null >/dev/null 2>&1 &
echo up > \"$O/$nm.up\"; exec sleep 300"
  run $nm "$list" >/dev/null
  if waitfor "$O/$nm.up" && waitfor "$O/$nm.pid"; then
    sleep 0.3; pid=$(pgrep -f "$TAG-$nm 300" | head -1); echo "$pid" > "$O/$nm.pid"      # the pid out here (a box with its own pids wrote another)
    alive=$(cat /proc/${pid:-0}/cmdline 2>/dev/null | tr '\0' ' ' | grep -c "$TAG-$nm")
    [ "$alive" = 1 ] || ok "setsid-$list-started" 0
    aos req "$R" kernel kill $nm >/dev/null 2>&1; sleep 0.7
    still=$(cat /proc/${pid:-0}/cmdline 2>/dev/null | tr '\0' ' ' | grep -c "$TAG-$nm")
    ok "setsid-gone-after-kill $list" $([ "$still" = 0 ] && echo 1 || echo 0)
  else ok "setsid-$list-ran" 0 "$(cat "$R/kernel/procs/$nm/$nm.log" 2>/dev/null)"; fi
done

# 2b. the program ignores SIGTERM, so `kernel kill` escalates to SIGKILL on ns-run's group (ns-run dies at once): the setsid child is still taken, and no watcher is left
nm=ssk
mk $nm "trap '' TERM
setsid bash -c 'echo \$\$ > \"$O/$nm.pid\"; exec -a $TAG-$nm sleep 300' </dev/null >/dev/null 2>&1 &
echo up > \"$O/$nm.up\"; while :; do sleep 1; done"
run $nm "{\"fs\":{\"rest\":\"ro\",\"rw\":[\"$O\"]}}" >/dev/null      # no pid namespace (rest not hidden, no ps)
if waitfor "$O/$nm.up" && waitfor "$O/$nm.pid"; then
  sleep 0.3; pid=$(pgrep -f "$TAG-$nm 300" | head -1); echo "$pid" > "$O/$nm.pid"
  alive=$(cat /proc/${pid:-0}/cmdline 2>/dev/null | tr '\0' ' ' | grep -c "$TAG-$nm")
  [ "$alive" = 1 ] || ok "setsid-sigkill-started" 0
  t0=$(date +%s.%N); aos req "$R" kernel kill $nm >/dev/null 2>&1; t1=$(date +%s.%N)
  took=$(awk "BEGIN{printf \"%.1f\", $t1-$t0}")
  ok "setsid-sigkill-kill-waited-for-term (took ${took}s)" $(awk "BEGIN{print ($t1-$t0 >= 4) ? 1 : 0}")
  for _ in $(seq 30); do still=$(cat /proc/${pid:-0}/cmdline 2>/dev/null | tr '\0' ' ' | grep -c "$TAG-$nm"); [ "$still" = 0 ] && break; sleep 0.1; done
  ok "setsid-gone-after-sigkill-escalation" $([ "$still" = 0 ] && echo 1 || echo 0)
  for _ in $(seq 30); do left=$(pgrep -f "ns-run.*$W/$nm" | wc -l); [ "$left" = 0 ] && break; sleep 0.1; done
  ok "no-watcher-left-after-sigkill-escalation ($left left)" $([ "$left" = 0 ] && echo 1 || echo 0)
else ok "setsid-sigkill-ran" 0 "$(cat "$R/kernel/procs/$nm/$nm.log" 2>/dev/null)"; fi

# 3. rest ro: the session bus is not a way out
if [ ! -S "/run/user/$(id -u)/bus" ]; then echo "NOTE bus case skipped: no /run/user/$(id -u)/bus on this machine (no PASS counted)"
else
  mk bus "export XDG_RUNTIME_DIR=/run/user/\$(id -u); systemd-run --user --collect --wait -- /bin/sh -c 'echo x > \"$O/MARK\"' >/dev/null 2>&1; echo \$? > \"$O/bus.rc\"; echo y > \"$O/bus.done\""
  run bus "{\"fs\":{\"rest\":\"ro\",\"rw\":[\"$O\"]},\"net\":\"off\",\"ps\":\"own\",\"env\":[\"PATH\"]}" >/dev/null
  if waitfor "$O/bus.done"; then ok "ro-session-bus-no-run-outside" $([ ! -e "$O/MARK" ] && echo 1 || echo 0)
  else ok bus-ran 0 "$(cat "$R/kernel/procs/bus/bus.log" 2>/dev/null)"; fi
  aos req "$R" kernel kill bus >/dev/null 2>&1
  systemctl --user list-units --all --no-legend 2>/dev/null | grep -Ec 'run-[ur][0-9a-f]+\.' | sed 's/^/  (transient units left: /;s/$/)/'
fi

# 4. the temp folder is emptied before the next start, also what the program made read only; a link out of it is not followed
X=$W/outside; mkdir -p "$X"; echo keep > "$X/f"; chmod 555 "$X"
mk tmpro "if [ ! -e \"$O/tmp.first\" ]; then
  mkdir -p /tmp/cache/sub /tmp/cache/none/in && touch /tmp/cache/f /tmp/cache/sub/f /tmp/cache/none/in/f && ln -s '$X' /tmp/link && ln -s '$X' /tmp/cache/sub/link
  chmod 000 /tmp/cache/none && chmod 555 /tmp/cache/sub /tmp/cache && echo y > \"$O/tmp.first\"
else ls -A /tmp > \"$O/tmp.left\"; echo y > \"$O/tmp.second\"; fi
exec sleep 300"
run tmpro "{\"fs\":{$FS},\"net\":\"off\"}" >/dev/null
if waitfor "$O/tmp.first"; then
  aos req "$R" kernel kill tmpro >/dev/null 2>&1; out=$(aos req "$R" kernel start tmpro 2>&1)
  if waitfor "$O/tmp.second"; then ok tmp-read-only-emptied-at-start $([ -e "$O/tmp.left" ] && [ ! -s "$O/tmp.left" ] && echo 1 || echo 0) "$(cat "$O/tmp.left")"
  else ok tmp-read-only-emptied-at-start 0 "$out"; fi
  ok tmp-link-out-not-followed $([ "$(cat "$X/f")" = keep ] && [ "$(stat -c %a "$X")" = 555 ] && echo 1 || echo 0) "$(ls -ld "$X"; ls "$X")"
else ok tmp-read-only-ran 0 "$(cat "$R/kernel/procs/tmpro/tmpro.log" 2>/dev/null)"; fi
aos req "$R" kernel kill tmpro >/dev/null 2>&1; chmod 755 "$X"

# 5. kernfd.remove alone, with 64 fds: a deep tree, folders without any permission, links out, a missing name
mkdir -p "$W/unit"
while read -r st nm why; do if [ "$st" = PASS ]; then ok "$nm" 1; else ok "${nm:-$st}" 0 "$why"; fi
done < <(ulimit -n 64; PYTHONPATH="$H/lib/proc/kernel:$H/lib/base" python3 - "$W/unit" 2>&1 <<'PY' || echo "FAIL unit-script-ran"
import os, sys
import kernfd
W = sys.argv[1]
os.chdir(W)
os.mkdir('out'); open('out/f', 'w').write('keep'); os.chmod('out', 0o555)
os.mkdir('t'); os.chdir('t')
for i in range(3000):      # far deeper than the fds; now and then a file, a link out, closed side folders
    if i % 100 == 0:
        open('.rm1', 'w').close(); os.symlink(W + '/out', 'ln'); os.makedirs('side/x'); os.chmod('side/x', 0); os.chmod('side', 0)
    os.mkdir('d'); os.chdir('d')
    if i % 7 == 0:
        os.chmod('..', 0o500 if i % 2 else 0)
os.chdir(W)
os.symlink(W + '/out', 'top')

def say(name, good, why=''):
    print(('PASS ' if good else 'FAIL ') + name + ' ' + str(why)[:300].replace('\n', ' '))

before = len(os.listdir('/proc/self/fd'))
for n in ('t', 'top'):
    try:
        kernfd.remove(W, n)
        say(f'unit-remove-{n}', not os.path.lexists(n))
    except Exception as x:
        say(f'unit-remove-{n}', False, repr(x))
say('unit-remove-links-out-not-followed', open('out/f').read() == 'keep' and os.stat('out').st_mode & 0o777 == 0o555)
try:
    kernfd.remove(W, 'missing')
    say('unit-remove-missing', False, 'no error')
except Exception as x:
    say('unit-remove-missing', isinstance(x, FileNotFoundError), repr(x))
say('unit-remove-no-fd-left', len(os.listdir('/proc/self/fd')) == before)
os.chmod('out', 0o755)
PY
)
finish
