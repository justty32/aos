#!/usr/bin/env bash
# p-no-registry.sh checks that a proc started while the kernel's registry cannot be written is watched like any other, and that at a boot one that fails does not keep the others asleep.
# One root at <work>/r; the probe is a small bash program. A folder in the place of the registry's temp file makes every write fail (as a full disk would).
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init no-registry "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/probe" "$W/gone"
R=$W/r; PD=$R/kernel/procs; TMP=$R/kernel/registry.json.tmp
trap 'rmdir "$TMP" 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
k() { timeout 30 aos req "$R" kernel "$@"; }
call() { OUT=$(k "$@" 2>&1); RC=$?; }
st() { k ls -l | awk -F'\t' -v i="$1" '$1 == i { print $2 }'; }
is() { [ "$(st "$1")" = "$2" ]; }
kept() { python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1])).get(sys.argv[2], {}).get("status", "-"))' "$R/kernel/registry.json" "$1"; }
end() { kill -9 "$(cat "$PD/$1/ready")"; }      # end ID: the program ends by itself, no call on the kernel
printf '#!/bin/bash\ntrap "exit 0" TERM\necho $$ >"$AOS_PROC_SELF/ready"\nwhile :; do sleep 0.1; done\n' >"$W/probe/.exec"
printf '#!/bin/bash\nexit 7\n' >"$W/gone/.exec"; chmod +x "$W/probe/.exec" "$W/gone/.exec"

out=$(aos-boot --log log.txt "$R" 2>&1) || die boot "$out"
for n in a b c old; do call exec --name $n "$W/probe"; [ "$RC" = 0 ] || die "exec-$n" "$OUT"; upto 10 test -s "$PD/$n/ready"; done
call kill old; rm -f "$PD/old/ready"

mkdir "$TMP"
call exec --name new "$W/probe"
eq exec-answers '0 2 new' "$RC $(printf '%s\n' "$OUT" | grep -c .) $(printf '%s\n' "$OUT" | tail -1)"
eq exec-warns 1 "$(printf '%s\n' "$OUT" | grep -c '^warning: kernel exec: the registry cannot be written (.*): new runs, but this kernel will not know it after it starts again$')"
call start old; eq start-answers '0 ' "$RC $OUT"
upto 10 test -s "$PD/new/ready"; upto 10 test -s "$PD/old/ready"
eq both-run 'running running' "$(st new) $(st old)"
eq log-says-why 2 "$(grep -c 'started, but the registry cannot be written' "$R/log.txt")"
end new; end old; upto 5 is new stopped; upto 5 is old stopped
eq end-is-seen 'stopped stopped' "$(st new) $(st old)"
call exec "$W/gone"; eq exec-says-how-it-ended '1 1' "$RC $(printf '%s\n' "$OUT" | grep -c 'ended at once (exit 7)')"
eq not-in-the-file '-' "$(kept new)"
rmdir "$TMP"; call start old
eq in-the-file-again 'stopped running' "$(kept new) $(kept old)"

# At a boot: each is still tried, the kernel stays up and sees each of them end.
out=$(aos-shutdown "$R" 2>&1) || die down "$out"
rm -f "$PD"/*/ready; mkdir "$TMP"
out=$(aos-boot "$R" 2>&1); eq boot-answers 0 $?
for n in a b c; do upto 10 is $n running; done
eq all-woken 'running running running' "$(st a) $(st b) $(st c)"
upto 10 test -s "$PD/a/ready"; sleep 3; end a; upto 5 is a stopped      # sooner than 3 s it would count as not woken (p-wake-ends.sh)
eq woken-end-is-seen stopped "$(st a)"
rmdir "$TMP" 2>/dev/null

# Any other OSError at one of them (launch is a stand-in here): said in the log, and the next one is tried.
out=$(python3 -I - "$H/lib" 2>&1 <<'PY'
import contextlib, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1] + '/base')
import aos_path
import kernwake
class K(kernwake.WakeMixin):
    lock, closed = contextlib.nullcontext(), False
    procs = {i: {'kind': 'exec', 'status': 'sleeping'} for i in ('one', 'two')}
    log = staticmethod(print)
    def hold(self, i, status): return self.procs[i]
    def release(self, e): print('released')
    def launch(self, i, allowed, by='call'):
        if i == 'one': raise OSError('no way')
        return 0, ''
K().wake_all()
PY
)
eq next-one-tried 'one did not wake: no way|released|released|two woken|' "$(printf '%s\n' "$out" | tr '\n' '|')"
finish
