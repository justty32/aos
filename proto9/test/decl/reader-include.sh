#!/usr/bin/env bash
# reader-include.sh: the .decl v1 reader's fixtures for include, at, addresses, unresolved includes, loops and the same key twice.
# usage: reader-include.sh <scratch home> <work folder>   (the runner calls it; aos is already on PATH with a clean environment)
here=$(cd "$(dirname "$0")" && pwd)
. "$here/lib.sh"
init reader-include "${1:?usage: reader-include.sh <home> <work>}" "${2:?usage: reader-include.sh <home> <work>}"
"$here/reader-build.sh" "$W" || exit 2
O=$W/o; L=$W/lib; S=$W/spec
REQ="req help$T{\"usage\": \"help [word...]\", \"help\": \"spec req\"}"
EXT_AT() { printf '%s\n%s\n%s\n%s' "req $1$T{\"help\": \"what this level carries\"}" "req $1 add$T{\"usage\": \"add <name>\"}" \
  "req $1 help$T{\"usage\": \"help [word...]\", \"help\": \"spec req\"}" "req $1 ls$T{\"help\": \"list\"}"; }

# include by string, by object (unknown keys ignored), at, nested at, the "." entry and from/version/spec not coming in
t include-string 0 "$REQ" '' A decl "$O/str"
t include-object-at 0 "$(EXT_AT agent)" '' A decl "$O/obj"
t nested-at 0 "$(EXT_AT 'x agent')"$'\n'"req x say$T{\"help\": \"say\"}" '' A decl "$O/nest"
# addresses: relative, absolute, $AOS_HOME/, aos-spec/ through AOS_IFACE_DEFS and through the home's iface/, folder -> decl.json, keys in a JSON file
t relative 0 "req rel$T{\"help\": \"relative\"}" '' A decl "$O/rel"
t absolute-folder 0 "req rel$T{\"help\": \"relative\"}" '' A decl "$O/abs"
t aos-home 0 "req onlyhome$T{\"help\": \"only in the home\"}" '' A decl "$O/home"
t spec-defs-first 0 "$REQ"$'\n'"req onlyhome$T{\"help\": \"only in the home\"}" '' A decl "$O/specorder"
t spec-home-iface 0 "req help$T{\"help\": \"home req\"}"$'\n'"req onlyhome$T{\"help\": \"only in the home\"}" '' B decl "$O/specorder"
t spec-defs-only 0 "$REQ" "${WN}$O/specorder/.decl: the include \"aos-spec/onlyhome\" is not resolved (no aos-spec/onlyhome in $S); it declares nothing" D decl "$O/specorder"
t json-keys 0 "req ab$T{\"help\": \"from a/b\"}" '' A decl "$O/keys"
# unresolved: one line each, the rest still counts, exit code unchanged
U="${WN}$O/unres/.decl: the include"
t unresolved 0 "req onlyhome$T{\"help\": \"only in the home\"}"$'\n'"req own$T{\"help\": \"own\"}" \
"$U \"../../lib/none.json\" is not resolved (no such file or folder: $L/none.json); it declares nothing
$U \"../../lib/bad.json\" is not resolved ($L/bad.json cannot be read as JSON (Expecting value: line 1 column 1 (char 0))); it declares nothing
$U \"../../lib/common.json/a/zz\" is not resolved ($L/common.json/a has no key zz); it declares nothing
$U \"../../lib/common.json/n\" is not resolved ($L/common.json/n: not a JSON object); it declares nothing
$U \"aos-spec/nodecl\" is not resolved (no aos-spec/nodecl in $S, $W/home/iface); it declares nothing" A decl "$O/unres"
t unresolved-home-unset 1 '' "${WN}$O/home/.decl: the include \"\$AOS_HOME/iface/onlyhome\" is not resolved (AOS_HOME is not set); it declares nothing
aos: $O/home: nothing declared (no entry of $O/home/.decl answers for them)" N decl "$O/home"
t unresolved-nowhere 1 '' "${WN}$O/str/.decl: the include \"aos-spec/req\" is not resolved (nowhere to look: neither AOS_IFACE_DEFS nor AOS_HOME is set); it declares nothing
aos: $O/str: nothing declared (no entry of $O/str/.decl answers for them)" N decl "$O/str"
# loop, self-include, diamond, a mark
t loop 0 "req one$T{\"help\": \"1\"}"$'\n'"req two$T{\"help\": \"2\"}" \
  "${WN}$L/loop2.json: the include \"loop1.json\" is not expanded again ($L/loop1.json is already being expanded (a loop)); it declares nothing here" A decl "$O/loop"
t self-include 0 "req me$T{\"help\": \"me\"}" \
  "${WN}$O/self/.decl: the include \".decl\" is not expanded again ($O/self/.decl is already being expanded (a loop)); it declares nothing here" A decl "$O/self"
t diamond 0 "req b1$T{\"help\": \"b1\"}"$'\n'"req b2$T{\"help\": \"b2\"}"$'\n'"$REQ" '' A decl "$O/diamond"
t mark-no-entries 1 '' "aos: $O/mark: nothing declared (no entry of $O/mark/.decl answers for them)" A decl "$O/mark"
t mark-claims 0 'aos-spec/mark' '' A decl --claims "$O/mark"
# the same key twice
t equal-across-files 0 "req same$T{\"help\": \"s\", \"changes\": true}" '' A decl "$O/eqfiles"
t unequal-includes 0 "req eq$T{\"help\": \"same\", \"changes\": false}" \
  "${WN}$O/uneqinc/.decl: the key \"req k\" is included unequal from $L/u1.json and $L/u2.json; it is not declared" A decl "$O/uneqinc"
t unequal-includes-own 0 "req eq$T{\"help\": \"same\", \"changes\": false}"$'\n'"req k$T{\"help\": \"mine\"}" '' A decl "$O/uneqown"
t unequal-files 1 '' "${WN}the key \"req k\" is declared in $O/uneqfiles/.decl/a.json and $O/uneqfiles/.decl/b.json; it is not declared
aos: $O/uneqfiles: nothing declared (no entry of $O/uneqfiles/.decl answers for them)" A decl "$O/uneqfiles"
t own-overlay 0 "req agent$T{\"help\": \"replaced\", \"changes\": false}
req agent add$T{\"usage\": \"add <name>\", \"help\": \"own add\"}
req agent help$T{\"usage\": \"help [word...]\", \"help\": \"spec req\"}
req agent ls$T{\"help\": \"list\", \"usage\": \"ls [-j]\"}" '' A decl "$O/overlay"

finish
