#!/usr/bin/env bash
# link-fixtures.sh: `aos decl --check` as the linker of an include (unresolved, clash, operation keys, included entries, interface files).
# usage: link-fixtures.sh <scratch home> <work folder>   (the runner calls it; aos is already on PATH with a clean environment)
# Two tiny request takers (link-serve.py, the shipped serving library) answer help for o/live and o/liveok while the live
# checks run; their pids are recorded in <work>/pids and killed by the trap at the end.
here=$(cd "$(dirname "$0")" && pwd)
. "$here/lib.sh"
init link "${1:?usage: link-fixtures.sh <home> <work>}" "${2:?usage: link-fixtures.sh <home> <work>}"
"$here/link-build.sh" "$W" || exit 2
pids=()
stop() { [ "${#pids[@]}" -gt 0 ] && kill "${pids[@]}" 2>/dev/null; wait "${pids[@]}" 2>/dev/null; pids=(); true; }
trap stop EXIT
O=$W/o; L=$W/lib; S=$W/spec
sum() { printf 'summary\t%s entries, %s checked, %s skipped\t%s mismatch, %s not declared, %s unresolved, %s clash' "$@"; }
NOPE="no aos-spec/nope in $S, $W/home/iface"
U1U2="$S/u1/decl.json and $S/u2/decl.json"

# unresolved: the address as --claims prints it, with its at; with own entries, and with none
t unresolved 1 "unresolved${T}aos-spec/nope${T}included by $O/unres/.decl: $NOPE
unresolved${T}$L/none.json (at m)${T}included by $O/unres/.decl: no such file or folder: $L/none.json
$(sum 1 1 0 0 0 2 0)" "${WN}$O/unres/.decl: the include \"aos-spec/nope\" is not resolved ($NOPE); it declares nothing
${WN}$O/unres/.decl: the include \"../../lib/none.json\" is not resolved (no such file or folder: $L/none.json); it declares nothing" \
  A decl --check "$O/unres"
t unresolved-no-entry 1 "unresolved${T}aos-spec/nope${T}included by $O/unresonly/.decl: $NOPE
$(sum 0 0 0 0 0 1 0)" "${WN}$O/unresonly/.decl: the include \"aos-spec/nope\" is not resolved ($NOPE); it declares nothing" \
  A decl --check "$O/unresonly"
# clash: between two includes, the same under at (named as X has it), stood for by an own entry, between two files
t clash-includes 1 "clash${T}req k${T}$U1U2 disagree on it (met in $O/clashinc/.decl); it is not declared
$(sum 1 1 0 0 0 0 1)" "${WN}$O/clashinc/.decl: the key \"req k\" is included unequal from $U1U2; it is not declared" \
  A decl --check "$O/clashinc"
t clash-under-at 1 "clash${T}req m k${T}$U1U2 disagree on it (met in $S/clash/decl.json); it is not declared
$(sum 1 1 0 0 0 0 1)" "${WN}$S/clash/decl.json: the key \"req k\" is included unequal from $U1U2; it is not declared" \
  A decl --check "$O/clashat"
t clash-own-stands 0 "$(sum 1 1 0 0 0 0 0)" '' A decl --check "$O/clashown" stat
t clash-files 1 "clash${T}stat${T}$O/clashfiles/.decl/a.json and $O/clashfiles/.decl/b.json disagree on it (met in $O/clashfiles/.decl); it is not declared
$(sum 1 1 0 0 0 0 1)" "${WN}the key \"stat\" is declared in $O/clashfiles/.decl/a.json and $O/clashfiles/.decl/b.json; it is not declared" \
  A decl --check "$O/clashfiles"
# operation keys: the metatable file there and executable (read: .ls, else .read), missing, not executable, included
t ops-ok 0 "$(sum 6 6 0 0 0 0 0)" '' A decl --check "$O/opok"
t ops-missing 1 "mismatch${T}create x${T}declared, but $O/opmissing has no create metatable (looked for $O/opmissing/.create)
mismatch${T}read${T}declared, but $O/opmissing has no read metatable (looked for $O/opmissing/.ls, $O/opmissing/.read)
mismatch${T}remove${T}declared, but $O/opmissing has no remove metatable (looked for $O/opmissing/.remove)
$(sum 3 3 0 3 0 0 0)" '' A decl --check "$O/opmissing"
t ops-not-executable 1 "mismatch${T}read${T}declared, but its read metatable $O/opnoexec/.ls is not executable
mismatch${T}wstat${T}declared, but its wstat metatable $O/opnoexec/.wstat is not executable
$(sum 2 2 0 2 0 0 0)" '' A decl --check "$O/opnoexec"
t ops-word 1 "mismatch${T}wstat${T}declared, but its wstat metatable $O/opnoexec/.wstat is not executable
$(sum 1 1 0 1 0 0 0)" '' A decl --check "$O/opnoexec" wstat
t ops-included 1 "mismatch${T}stat${T}declared, but $O/opinc has no stat metatable (looked for $O/opinc/.stat); the entry comes from $S/opsif/decl.json
$(sum 1 1 0 1 0 0 0)" '' A decl --check "$O/opinc" stat
# the exec key alone: nothing to run is a mismatch; something to run, skipped as before
t exec-alone-none 1 "mismatch${T}exec${T}declared, but there is nothing to run for it (aos exec $O/execnone)
$(sum 1 1 0 1 0 0 0)" '' A decl --check "$O/execnone"
t exec-alone-ok 0 "skipped${T}exec${T}the whole exec side: no word to look for in a help
$(sum 1 0 1 0 0 0 0)" '' A decl --check "$O/execok"
# included req entries asked like own ones, the key as X has it (at words); X not running: 127 as before
t req-not-running 127 '' "aos: $O/nolive takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests (aos decl --check asks its help)" \
  A decl --check "$O/nolive"
for x in live liveok; do python3 "$here/link-serve.py" "$H" "$O/$x" & pids+=($!); done
printf '%s\n' "${pids[@]}" > "$W/pids"
for x in live liveok; do for _ in 1 2 3 4 5 6 7 8 9 10; do [ -S "$O/$x/.sock" ] && break; sleep 0.2; done; done
LS="lists no \"stats\"; the entry comes from $S/lvl/decl.json"
t req-included 1 "mismatch${T}req box stats${T}aos req $O/live help box $LS
mismatch${T}req stats${T}aos req $O/live help $LS
$(sum 5 5 0 2 0 0 0)" '' A decl --check "$O/live"
t req-included-at-words 1 "mismatch${T}req box stats${T}aos req $O/live help box $LS
$(sum 2 2 0 1 0 0 0)" '' A decl --check "$O/live" req box
t req-not-declared-only 0 "not declared${T}req box${T}aos req $O/liveok help lists \"box\"
not declared${T}req rm${T}aos req $O/liveok help lists \"rm <name>\"
$(sum 1 1 0 0 2 0 0)" '' A decl --check "$O/liveok"
stop
# interface files: nothing live is asked, every entry counted as skipped; unresolved and clash listed
t iface-fine 0 "$(sum 2 0 2 0 0 0 0)" '' A decl --check "$S/fine/decl.json"
t iface-fine-words 0 "$(sum 1 0 1 0 0 0 0)" '' A decl --check "$S/fine/decl.json" req ls
t iface-unresolved 1 "unresolved${T}aos-spec/nope (at a b)${T}included by $S/unres/decl.json: $NOPE
$(sum 2 0 2 0 0 1 0)" "${WN}$S/unres/decl.json: the include \"aos-spec/nope\" is not resolved ($NOPE); it declares nothing" \
  A decl --check "$S/unres/decl.json"
t iface-clash 1 "clash${T}req k${T}$U1U2 disagree on it (met in $S/clash/decl.json); it is not declared
$(sum 1 0 1 0 0 0 1)" "${WN}$S/clash/decl.json: the key \"req k\" is included unequal from $U1U2; it is not declared" \
  A decl --check "$S/clash/decl.json"
t iface-json-piece 1 "unresolved${T}aos-spec/common.json/a/zz${T}included by $S/piece/decl.json: $S/common.json/a has no key zz
$(sum 1 0 1 0 0 1 0)" "${WN}$S/piece/decl.json: the include \"aos-spec/common.json/a/zz\" is not resolved ($S/common.json/a has no key zz); it declares nothing" \
  A decl --check "$S/piece/decl.json"
t iface-ops-not-looked-for 0 "$(sum 2 0 2 0 0 0 0)" '' A decl --check "$S/opsif/decl.json"
t iface-no-entry-for-words 1 '' "aos: $S/fine/decl.json nosuch: nothing declared (no entry of $S/fine/decl.json answers for them)" \
  A decl --check "$S/fine/decl.json" nosuch


finish
