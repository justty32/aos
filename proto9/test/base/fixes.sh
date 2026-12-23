#!/usr/bin/env bash
# fixes.sh: harness base-fixes: six missed points: bin/ names, proclib X/state, prochook -b only on before_, stat with no path, aos-eca-usage usage errors, aos-shutdown warning of a busy webchat.
# Boots a root of its own at <work>/r with one proclib proc "hp" (a holder with the hook mixin that never calls set_state itself).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init base-fixes "$1" "$2"
rm -rf "$W"; mkdir -p "$W/hp"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}

# (a) every name in bin/ is aos or aos-*  ("home" in aos-spec/base/home)
bad=$(ls "$H/bin" | grep -Ev '^(aos|aos-.+)$' | tr '\n' ' ')
chk bin-names '^$' "$bad"
chk bin-has-aos-kernel 'aos-kernel' "$(ls "$H/bin")"

cat > "$W/hp/.exec" <<PY
#!/usr/bin/env python3
import os, sys
sys.path.insert(0, "$H/lib/base"); sys.path.insert(0, "$H/lib/proc/hook"); sys.path.insert(0, "$H/lib/proc")
import aos_path  # noqa: F401
import aos_lib as L
import proclib as P
from prochook import HookMixin
class Holder(HookMixin, P.Proc):
    DOMAIN = 'holder'
    def __init__(self, root):
        super().__init__(root)
        self.children = set()
        self.hook_setup('holder', ['before_go', 'after_go'], os.path.join(self.dir, 'hooks.json'), 'holder proc')
        self.hooks_load()
    def fail_text(self, msg):
        return f'holder {self.root}: {msg}'
    def dom(self, argv, stdin, out):
        if argv and argv[0] == 'hook':
            return self.h_hook(argv[1:], out)
        return P.reply(out, 2, 'holder: only hook here')
sys.exit(Holder(os.environ['AOS_PROC_SELF']).run())
PY
chmod +x "$W/hp/.exec"
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
out=$(aos req "$R" kernel exec --name hp --log hp.log "$W/hp" 2>&1) || die exec-hp "$out"
X=$R/kernel/procs/hp
for i in $(seq 100); do aos req "$X/holder" hook ls >/dev/null 2>&1 && break; sleep 0.1; done

# (b) X/state is a file, and "X state" prints it ("state" in aos-spec/proc)
for i in $(seq 50); do [ -f "$X/state" ] && break; sleep 0.1; done
chk state-file '^running$' "$(cat "$X/state" 2>&1)"
chk state-req-equals-file '^running$' "$(aos req "$X" state 2>&1)"
chk status-same "^$(cat "$X/state" 2>/dev/null)\$" "$(aos req "$X" status 2>&1)"

# (c) a blockable hook only on before_ events ("Blocking hooks" in aos-spec/proc/hook)
out=$(aos req "$X/holder" hook after_go add -b -- /bin/true 2>&1); rc=$?
chk after-b-refused-rc '^1$' "$rc"
chk after-b-refused-text 'only before_ events can take a blockable hook' "$out"
chk after-b-added-nothing '^$' "$(aos req "$X/holder" hook after_go ls 2>&1)"
out=$(aos req "$X/holder" hook after_go add -- /bin/true 2>&1); rc=$?
chk after-notify-ok '^0$' "$rc"
out=$(aos req "$X/holder" hook before_go add -b -- /bin/true 2>&1); rc=$?
chk before-b-ok '^0$' "$rc"
chk before-b-listed 'blockable' "$(aos req "$X/holder" hook before_go ls 2>&1)"

# (d) stat with no path means cwd, as ls does ("How arguments are split" in aos-spec/base/cmd)
mkdir -p "$W/sd"; touch "$W/sd/f"
a=$(cd "$W/sd" && aos stat 2>&1); ra=$?
b=$(cd "$W/sd" && aos stat . 2>&1); rb=$?
chk stat-nopath-rc '^0 0$' "$ra $rb"
chk stat-nopath-same '.' "$a"
if [ "$a" = "$b" ]; then pass=$((pass+1)); echo "PASS stat-nopath-equals-dot"
else fail=$((fail+1)); echo "FAIL stat-nopath-equals-dot"; printf '  stat: %s\n  stat .: %s\n' "$a" "$b" | sed 's/^/  | /'; fi
chk ls-nopath-same "^$(cd "$W/sd" && aos ls . 2>&1)\$" "$(cd "$W/sd" && aos ls 2>&1)"
# (e) aos-eca-usage: every usage error is one "error: " line on stderr, empty stdout, exit 2 ("Exit codes of eca-usage"); needs no running eca
for c in "no-X:" "t-abc:-t abc X" "t-zero:-t 0 X" "t-neg:-t -1 X" "unknown-flag:--nope X" "extra-arg:X Y"; do
  n=${c%%:*}; args=${c#*:}
  err=$(aos-eca-usage $args 2>&1 >"$W/usage.out"); rc=$?
  chk "usage-$n-rc" '^2$' "$rc"
  chk "usage-$n-error-line" '^error: .' "$err"
  chk "usage-$n-one-line" '^1$' "$(printf '%s\n' "$err" | wc -l)"
  chk "usage-$n-stdout-empty" '^$' "$(cat "$W/usage.out")"
done
chk usage-empty-x '^2 0 1$' "$(cd "$W" && aos-eca-usage '' 2>"$W/usage.err" >"$W/usage.out"; echo "$? $(wc -c <"$W/usage.out") $(grep -c '^error: .*X is empty' "$W/usage.err")")"
chk usage-help-rc '^0$' "$(aos-eca-usage -h >/dev/null 2>&1; echo $?)"
chk usage-help-stdout 'usage:' "$(aos-eca-usage --help 2>/dev/null)"
# (f) aos-shutdown warns on stderr about a webchat that is busy (W/webchat/status), stops anyway, exit as before
for n in wb wi; do      # wb is made busy below, wi stays offline (no page)
  mkdir -p "$W/$n/webchat"; ln -s "$H/bin/aos-webchat" "$W/$n/.exec"; echo '{"port": 0}' > "$W/$n/webchat/conf.json"
  out=$(aos req "$R" kernel exec --name "$n" --log "$n.log" "$W/$n" 2>&1) || die "exec-$n" "$out"
done
for i in 1 2 3 4 5 6 7 8 9 10; do [ -f "$R/kernel/procs/wb/webchat/status" ] && [ -f "$R/kernel/procs/wi/webchat/status" ] && break; sleep 1; done
printf 'busy\n' > "$R/kernel/procs/wb/webchat/status"      # no page or browser here: stand in for a send in flight
err=$(aos-shutdown "$R" 2>&1 >"$W/sd.out"); rc=$?
chk shutdown-webchat-rc '^0$' "$rc"
chk shutdown-webchat-down '^aos-shutdown: down: ' "$(cat "$W/sd.out")"
chk shutdown-webchat-warning "^warning: aos-shutdown: $R/kernel/procs/wb is a webchat sending or being answered; stopping it anyway\$" "$err"
chk shutdown-webchat-one-line '^1$' "$(printf '%s\n' "$err" | grep -c .)"
finish
