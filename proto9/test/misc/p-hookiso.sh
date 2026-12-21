#!/usr/bin/env bash
# p-hookiso.sh: an agent's shell hooks run `python3 -I -c`: a json.py or unicodedata.py the model wrote in the agent's work folder is not imported.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init hookiso "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
plant() {   # plant DIR MARKER: a work folder with json.py and unicodedata.py that write MARKER when imported (then fail the import)
  mkdir -p "$1"
  for m in json unicodedata; do printf 'open(%s, "a").write("%s\\n")\nraise ImportError("planted")\n' "'$2'" "$m" > "$1/$m.py"; done
}
# (1) each of the six hooks, run in a folder with the planted modules (cwd = work folder, as an agent runs a hook)
EV='{"agent":"/nonexistent/x","usage":{"ctx":120000},"tools":1,"letters":[{"n":1,"from":"/a/b","title":"t"}]}'
for h in mail/mail_notify goal/goal_remind attention/talk_to_user attention/mail_to_user compact/compact_auto compact/compact_idle; do
  n=$(basename "$h"); plant "$W/p-$n" "$W/marker-$n"
  (cd "$W/p-$n" && printf '%s' "$EV" | timeout 20 "$H/lib/agent/$h" >/dev/null 2>&1)
  chk "hook-$n-imports-nothing-from-cwd" '^none$' "$(cat "$W/marker-$n" 2>/dev/null || echo none)"
done
# (2) the same through a running agent: a letter comes, its default new_mail hook mail_notify runs in the work folder and still says the line
out=$(aos-boot "$R" 2>&1) || { echo "FAIL boot"; printf '%s\n' "$out" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R")
plant "$W/work" "$W/marker-agent"
X=$R/kernel/procs/x
aos req "$R" kernel exec --name x --cwd "$W/work" --log x.log "$H/src/human" >/dev/null 2>&1
for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
aos req "$X" agent hook new_mail add --name notify -- "$H/lib/agent/mail/mail_notify" >/dev/null 2>&1
printf '%s' '{"id":1,"from":"/x/y","to":"'"$X"'","title":"hello iso"}' | aos req "$X" agent mail put >/dev/null 2>&1
got=
for i in $(seq 150); do
  got=$(aos req "$X" agent history ls 2>&1 | grep -F 'hello iso')
  [ -n "$got" ] && break; sleep 0.1
done
chk agent-notify-line-arrived '\[mail\] 1 new: #1 from .*hello iso' "$got"
chk agent-hook-imports-nothing-from-cwd '^none$' "$(cat "$W/marker-agent" 2>/dev/null || echo none)"
finish
