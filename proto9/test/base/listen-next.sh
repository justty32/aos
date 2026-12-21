#!/usr/bin/env bash
# listen-next.sh: harness listen-next: bare listen returns unread replies in order or waits, and heard replies stay heard across restart.
# Boots a root of its own at <work>/r with one agent from src/fsm-text on the fake llm.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init listen-next "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
chk() {   # chk NAME CMD...: CMD must exit 0
  local name=$1 out; shift
  if out=$("$@" 2>&1); then pass=$((pass+1)); echo "PASS $name"
  else fail=$((fail+1)); echo "FAIL $name"; printf '%s\n' "$out" | sed 's/^/  | /'; return 1; fi
}
req() { timeout 30 aos req "$@" </dev/null; }
K() { req "$R" kernel "$@"; }
A() { req "$X" agent "$@"; }
waitfor() {   # poll agent status until a line matches; show the last status on failure
  local i s
  for i in $(seq 150); do
    if s=$(A status 2>&1) && printf '%s\n' "$s" | grep -Eq -- "$1"; then return 0; fi
    sleep 0.1
  done
  printf '%s\n' "$s"
  return 1
}
want() {   # want RC STDOUT WORD...: also require empty stderr
  local wrc=$1 wout=$2 out rc; shift 2
  out=$(A "$@" 2>"$W/.err"); rc=$?
  if [ "$rc" = "$wrc" ] && [ "$out" = "$wout" ] && [ ! -s "$W/.err" ]; then return 0; fi
  printf 'want rc=%s stdout: %s\n got rc=%s stdout: %s\n' "$wrc" "$wout" "$rc" "$out"
  if [ -s "$W/.err" ]; then printf 'stderr:\n'; cat "$W/.err"; fi
  return 1
}
has_line() {   # has_line REGEX TEXT
  printf '%s\n' "$2" | grep -Eq -- "$1" && return 0
  printf 'want /%s/ in:\n%s\n' "$1" "$2"
  return 1
}
empty='error: usage: agent listen [<id>]: nothing to listen for (no reply unheard, no message waiting)'

chk boot aos-boot "$R" || { finish; exit 1; }
R=$(realpath "$R")
X=$R/kernel/procs/a1
chk exec-a1 K exec --name a1 --log log.txt "$H/src/fsm-text" || { finish; exit 1; }
chk ready waitfor '^idle$' || { finish; exit 1; }
chk fake-llm A llm set "$H/lib/llm/fake-llm" fake || { finish; exit 1; }

# Finish the first round before saying the second so the two replies are distinct.
chk say-first want 0 m1 say first
chk first-idle waitfor '^idle$'
chk say-second want 0 m2 say second
chk both-idle waitfor '^idle$'
history=$(A history ls -a)
chk first-in-history has_line $'^[0-9]+\tassistant\techo: first$' "$history"
chk second-in-history has_line $'^[0-9]+\tassistant\techo: second$' "$history"
chk listen-first want 0 'echo: first' listen
chk listen-second want 0 'echo: second' listen
chk listen-empty want 2 "$empty" listen

chk ask want 0 'echo: asked' ask -t 20 asked
chk empty-after-ask want 2 "$empty" listen
chk say-explicit want 0 m4 say explicit
chk listen-explicit want 0 'echo: explicit' listen m4
chk empty-after-explicit want 2 "$empty" listen

# Call bare listen while the slow reply is pending, before listening by id.
chk say-slow want 0 m5 say slow 3
chk listen-waits want 0 'echo: slow 3' listen
chk listen-slow-by-id want 0 'echo: slow 3' listen m5

chk say-failing want 0 m6 say llmfail
chk stalled waitfor '^waiting: m6 \(their round stopped: llm failed'
chk cancel A ctl cancel
chk listen-cancelled want 1 'error: cancelled' listen

chk stop K kill a1 || { finish; exit 1; }
chk start K start a1 || { finish; exit 1; }
chk restarted waitfor '^idle$' || { finish; exit 1; }
chk empty-after-restart want 2 "$empty" listen
chk saved-reply-by-id want 0 'echo: first' listen m1
finish
