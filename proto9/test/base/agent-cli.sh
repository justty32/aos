#!/usr/bin/env bash
# agent-cli.sh: harness agent-cli: a refused ext add leaves nothing behind, ask -t nan|inf takes nothing in, mail send never exits 124-127, tools <action> -- help, a request's stdin (f).
# Boots a root of its own at <work>/r with one agent from src/fsm-text on the fake llm.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init agent-cli "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
aos req "$R" kernel exec --name a1 --log log.txt "$H/src/fsm-text" >/dev/null 2>&1 || die exec-a1 "kernel exec failed"
X=$R/kernel/procs/a1
for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
aos req "$X" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null 2>&1

# (a) a refused "ext add kernel" leaves no kernel part ("Cannot be added" in aos-spec/base/ext/main-detail)
mkdir -p "$X/kernel/.sock/blocker"      # a folder where its socket goes: the add fails
aos req "$X" ext add kernel >/dev/null 2>&1; rc=$?
chk ext-kernel-refused '^1$' "$rc"
printf '#!/bin/sh\nexec sleep 30\n' > "$W/slow"; chmod +x "$W/slow"
aos req "$X" kernel exec --name inner "$W/slow" >/dev/null 2>&1; rc=$?
chk ext-kernel-refused-no-exec '^[1-9]' "$rc"
rm -rf "$X/kernel/.sock"
chk ext-kernel-then-added '^0$' "$(aos req "$X" ext add kernel >/dev/null 2>&1; echo $?)"
chk ext-kernel-then-sock '^yes$' "$([ -S "$X/kernel/.sock" ] && echo yes)"

# (b) a refused "ext add attention" leaves none of its hooks
before=$(aos req "$X" agent hook ls 2>&1 | tr "\n" "|")
mkdir -p "$X/attention/.sock/blocker"
aos req "$X" ext add attention >/dev/null 2>&1; rc=$?
chk ext-attention-refused '^1$' "$rc"
after=$(aos req "$X" agent hook ls 2>&1 | tr "\n" "|")
chk ext-attention-hooks-unchanged '^same$' "$([ "$before" = "$after" ] && echo same || echo "before $before after $after")"

# (c) ask -t nan|inf: a usage error, nothing taken in ("ask" in aos-spec/agent)
n0=$(aos req "$X" agent history ls 2>/dev/null | wc -l)
for t in nan inf; do
  aos req "$X" agent ask -t "$t" "hello $t" >/dev/null 2>&1; rc=$?
  chk "ask-t-$t-rc" '^2$' "$rc"
done
chk ask-t-nothing-taken "^$n0\$" "$(aos req "$X" agent history ls 2>/dev/null | wc -l)"

# (d) mail send: its delivery failing is never 124-127, the caller's side codes ("Common exit codes" in aos-spec/base/call)
aos req "$X" agent mail send --to /no/such/root hello </dev/null >/dev/null 2>&1; rc=$?
chk mail-send-nothing-there-rc '^1$' "$rc"

# (e) tools rm|get -- help: a tool named help is reached ("help followed by words" in aos-spec/base/call-help)
chk tools-add-help '^help$' "$(aos req "$X" agent tools add --name help -- "$H/src/fsm-text/agent/tools/list_dir" 2>&1)"
chk tools-get-dashdash-help-rc '^0$' "$(aos req "$X" agent tools get -- help >/dev/null 2>&1; echo $?)"
chk tools-rm-dashdash-help-rc '^0$' "$(aos req "$X" agent tools rm -- help >/dev/null 2>&1; echo $?)"
chk tools-rm-dashdash-help-gone '^0$' "$(aos req "$X" agent tools ls 2>&1 | grep -c '^help')"

# (f) stdin: the wait for its end is said; a caller gone or a stop before the end does nothing ("The end of the input" in aos-spec/base/req)
out=$(python3 "$HERE/agent-cli-stdin.py" "$X" "$R" 2>"$W/stdin.err"); rc=$?
chk stdin-helper-ran '^0$' "$rc"
while read -r n v; do chk "stdin-$n" '^yes$' "$v"; done <<<"$out"
sed 's/^/  | /' "$W/stdin.err"
chk stdin-closed '^running$' "$(aos req "$R" state 2>&1 <&-)"      # started without a stdin: as an empty one
finish
