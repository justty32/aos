#!/usr/bin/env bash
# p-user-node.sh: checks K/kernel/user.json (aos-spec/proc/kernel/user.md): the user node and who answers, as procs and an agent's tools get them.
# usage: p-user-node.sh <installed home> <work under ~/aos/scratch>. Boots <work>/r; the printing proc needs no model, the agents use the fake llm.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init user-node "$1" "$2"
rm -rf "$W"; mkdir -p "$W/srcagent" || exit 1
W=$(realpath "$W"); R=$W/r; P=$R/kernel/procs; U=$R/kernel/user.json
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
ok() { pass=$((pass+1)); echo "PASS $1"; }
no() { fail=$((fail+1)); echo "FAIL $1"; [ -z "$2" ] || printf '%s\n' "$2" | head -12 | sed 's/^/  | /'; }
die() { no "$1" "$2"; echo "$NAME: $pass pass, $fail fail"; exit 1; }
eq() { if [ "$2" = "$3" ]; then ok "$1"; else no "$1" "want: $2
got:  $3"; fi; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
k() { timeout 30 aos req "${K:-$R}" kernel "$@" 2>&1; }
a() { local x=$1; shift; timeout 45 aos req "$x" agent "$@" 2>&1; }

# the proc that prints what it got
cat > "$W/printer" <<'SH'
#!/bin/sh
printf 'node=%s answers=%s\n' "${AOS_USER_KERNEL-unset}" "${AOS_USER_ANSWERS-unset}" > "$AOS_PROC_SELF/env.tmp"
mv "$AOS_PROC_SELF/env.tmp" "$AOS_PROC_SELF/env.txt"
exec sleep 600
SH
chmod +x "$W/printer"
got() { upto 5 test -f "${K:-$R}/kernel/procs/$1/env.txt"; cat "${K:-$R}/kernel/procs/$1/env.txt" 2>/dev/null || echo "(none)"; }
run() {   # run NAME [exec flags...]: a printer NAME
  local n=$1; shift
  out=$(k exec --name "$n" "$@" "$W/printer"); rc=$?
}
again() {   # again NAME: kill + start of the same proc
  k kill "$1" >/dev/null; rm -f "${K:-$R}/kernel/procs/$1/env.txt"; out=$(k start "$1"); rc=$?
}
conf() { printf '%s\n' "$1" > "${2:-$U}"; }

out=$(AOS_USER_KERNEL=/inherited/node AOS_USER_ANSWERS=leak aos-boot "$R" 2>&1) || die boot "$out"

# 1. no user.json: as before
run p0; eq no-file-inherited 'node=/inherited/node answers=unset' "$(got p0)"
run p1 --env AOS_USER_KERNEL=/mine; eq no-file-env 'node=/mine answers=unset' "$(got p1)"

# 2. node: absolute, relative, another name; --env over it; procs over --env
conf '{"node": "/abs/x/../node"}'
run p2; eq node-absolute 'node=/abs/node answers=unset' "$(got p2)"
conf '{"node": "kernel/procs/ask-me"}'
run p3; eq node-relative-other-name "node=$P/ask-me answers=unset" "$(got p3)"
run p4 --env AOS_USER_KERNEL=/mine; eq env-over-file-node 'node=/mine answers=unset' "$(got p4)"
conf '{"node": "/file", "procs": {"p5": {"node": "kernel/procs/other"}, "p6": {}}}'
run p5 --env AOS_USER_KERNEL=/mine; eq procs-over-env "node=$P/other answers=unset" "$(got p5)"
run p6 --env AOS_USER_KERNEL=/mine; eq procs-entry-empty 'node=/mine answers=unset' "$(got p6)"

# 3. a changed file takes effect at kill + start of the same proc
conf '{"node": "/one"}'; run p7
conf '{"node": "/two"}'; eq running-proc-unchanged 'node=/one answers=unset' "$(got p7)"
again p7; eq restart-takes-new-node 'node=/two answers=unset' "$(got p7)"
conf '{"procs": {"p7": {"node": "/three", "answers": "Ann"}}}'
again p7; eq restart-takes-procs-entry 'node=/three answers=Ann' "$(got p7)"
rm -f "$U"; again p7; eq restart-without-file 'node=/inherited/node answers=unset' "$(got p7)"

# 4. answers
conf '{"answers": "the night desk", "procs": {"p9": {"answers": "user"}}}'
run p8; eq answers-from-file 'node=/inherited/node answers=the night desk' "$(got p8)"
run p9; eq answers-from-procs 'node=/inherited/node answers=user' "$(got p9)"
rm -f "$U"
run p10 --env AOS_USER_ANSWERS=x
if [ "$rc" != 0 ] && grep -q AOS_USER_ANSWERS <<< "$out" && [ ! -e "$P/p10" ] && ! k ls | grep -qw p10; then ok env-answers-refused; else no env-answers-refused "rc=$rc $out"; fi

# 5. written wrong: not started, one line naming the file and the key; fixed, start works
conf '{"node": "/good"}'; run bad1; got bad1 >/dev/null; k kill bad1 >/dev/null
bad() {   # bad CASE TEXT KEY: exec and start both refused
  conf "$2"
  run b
  if [ "$rc" != 0 ] && [ "$(wc -l <<< "$out")" = 1 ] && grep -qF -- "$U" <<< "$out" && grep -qF -- "$3" <<< "$out" && [ ! -e "$P/b" ]
  then ok "$1-exec"; else no "$1-exec" "rc=$rc $out"; fi
  rm -f "$P/bad1/env.txt"; out=$(k start bad1); rc=$?
  if [ "$rc" != 0 ] && [ "$(wc -l <<< "$out")" = 1 ] && grep -qF -- "$U" <<< "$out" && grep -qF -- "$3" <<< "$out" && sleep 0.5 && [ ! -e "$P/bad1/env.txt" ]
  then ok "$1-start"; else no "$1-start" "rc=$rc $out"; fi
  k kill bad1 >/dev/null
}
bad not-json '{"node": ' 'not JSON'
bad unknown-key '{"nodes": "/x"}' '"nodes"'
bad unknown-entry-key '{"procs": {"b": {"nod": "/x"}}}' '"procs"."b"."nod"'
bad wrong-type '{"node": 5}' '"node"'
bad wrong-type-procs '{"procs": []}' '"procs"'
bad control-char '{"answers": "a\nb"}' '"answers"'
bad too-long "{\"answers\": \"$(printf 'x%.0s' $(seq 101))\"}" '"answers"'
conf '{"node": "/fixed"}'
again bad1; eq fixed-start "0 node=/fixed answers=unset" "$rc $(got bad1)"

# 6. shut in by a list with an "env" key: still both (the inherited one is filtered as before)
if command -v bwrap >/dev/null; then
  printf '%s\n' '{"env": ["PATH"], "ps": "own"}' > "$W/env.json"
  conf '{"node": "/boxed/node", "answers": "Bo"}'
  run s1 --ns "$W/env.json"; eq shut-in-gets-both 'node=/boxed/node answers=Bo' "$(got s1)"
  rm -f "$U"
  run s2 --ns "$W/env.json"; eq shut-in-no-file 'node=unset answers=unset' "$(got s2)"
else
  echo "SKIP shut-in cases: no bwrap"
fi

# 7. agents
rm -f "$U"
cp -a "$H/src/fsm-text" "$W/srcagent/fsm-text"
FAKE=$H/lib/llm/fake-llm
mkdir -p "$W/envtool"      # a tool that prints the node it got (the shell tool gives its command a clean env)
printf '%s\n' '#!/bin/sh' 'echo "tool-node=$AOS_USER_KERNEL."' > "$W/envtool/.exec"; chmod +x "$W/envtool/.exec"
printf '%s\n' '{"name": "envtool", "description": "print the user node", "inputSchema": {"type": "object", "properties": {}}}' > "$W/envtool/tooldef.json"
agent() {   # agent NAME [exec flags...]: an fsm agent under R with the fake llm and the shell
  local n=$1 i; shift
  out=$(k exec --name "$n" --log log "$@" "$W/srcagent/fsm-text") || die "$n-exec" "$out"
  upto 20 a "$P/$n" status || die "$n-up" "$(cat "$P/$n/log" 2>/dev/null)"
  a "$P/$n" llm set "$FAKE" fake >/dev/null || die "$n-llm" ""
  a "$P/$n" tools add "$W/envtool" >/dev/null || die "$n-envtool" "$out"
}
call() {   # call X TOOL JSON -> what the tool printed, through one round of the fake llm
  local id; id=$(a "$1" say "use $2 $3") || { echo "$id"; return 1; }
  a "$1" listen "$id"
}
seen() { call "$1" envtool '{}' | grep -o 'tool-node=[^ ]*\.' | head -1; }
line() { a "$1" status | grep '^user-node ' ; }

agent c
C=$P/c
eq status-inherited 'user-node /inherited/node (AOS_USER_KERNEL)' "$(line "$C")"
agent n --env AOS_USER_KERNEL=
eq status-none '' "$(line "$P/n")"
out=$(k exec --name user --log log --env AOS_USER_KERNEL= "$W/srcagent/fsm-text") || die user-exec "$out"
upto 20 a "$P/user" status || die user-up "$(cat "$P/user/log" 2>/dev/null)"
eq status-nearest "user-node $P/user (nearest kernel/procs/user)" "$(line "$P/n")"
eq status-itself '' "$(line "$P/user")"

out=$(timeout 30 aos req "$C" ext add kernel 2>&1) || die c-ext-kernel "$out"
upto 10 test -S "$C/kernel/.sock"
conf '{"node": "kernel/procs/ask-me", "procs": {"c": {"node": "/not/for/tools"}}}' "$C/kernel/user.json"
eq tools-get-own-file-node "tool-node=$C/kernel/procs/ask-me." "$(seen "$C")"
eq status-own-file-node "user-node $C/kernel/procs/ask-me (AOS_USER_KERNEL)" "$(line "$C")"
K=$C run sub; eq agent-kernel-proc "node=$C/kernel/procs/ask-me answers=unset" "$(K=$C got sub)"
conf "{\"node\": \"$C\"}" "$C/kernel/user.json"
eq status-own-file-itself '' "$(line "$C")"
conf '{"node": ' "$C/kernel/user.json"
eq broken-file-tools-run 'tool-node=/inherited/node.' "$(seen "$C")"
seen "$C" >/dev/null
eq broken-file-one-warning 1 "$(grep -c 'warning: .*kernel/user.json' "$C/log")"

# 8. user_ask reaches a node not named "user"
out=$(k exec --name ask-me --log log "$H/src/human") || die node-exec "$out"
upto 20 a "$P/ask-me" status || die node-up "$(cat "$P/ask-me/log" 2>/dev/null)"
timeout 30 aos req "$P/ask-me" ext ls 2>&1 | grep -qx attention || out=$(timeout 30 aos req "$P/ask-me" ext add attention 2>&1) || die node-attention "$out"
conf "{\"node\": \"$P/ask-me\"}" "$C/kernel/user.json"
a "$C" tools add "$H/tool/base/user_ask" >/dev/null || die user-ask-add ""
out=$(call "$C" user_ask '{"item":{"title":"User node fixture question"}}')
list=$(timeout 30 aos req "$P/ask-me" attention ls --state all -j 2>&1)
if grep -qF 'User node fixture question' <<< "$list"; then ok user-ask-reaches-named-node; else no user-ask-reaches-named-node "$out
$list"; fi

finish
