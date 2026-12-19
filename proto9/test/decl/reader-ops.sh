#!/usr/bin/env bash
# reader-ops.sh: the .decl v1 reader's fixtures for operation keys, wrong includes, --claims and a .json file as X.
# usage: reader-ops.sh <scratch home> <work folder>   (the runner calls it; aos is already on PATH with a clean environment)
here=$(cd "$(dirname "$0")" && pwd)
. "$here/lib.sh"
init reader-ops "${1:?usage: reader-ops.sh <home> <work>}" "${2:?usage: reader-ops.sh <home> <work>}"
"$here/reader-build.sh" "$W" || exit 2
O=$W/o; L=$W/lib; S=$W/spec
REQ="req help$T{\"usage\": \"help [word...]\", \"help\": \"spec req\"}"

# operation keys: listed, filtered by their first word, never answering a call; left out under at
OPS="read$T{\"help\": \"read me\"}
req read$T{\"help\": \"a word read\"}
stat x$T{\"help\": \"stat x\"}
wstat$T{\"help\": \"rename me\"}"
t ops-listed 0 "$OPS" '' A decl "$O/ops"
t ops-word-read 0 "read$T{\"help\": \"read me\"}"$'\n'"req read$T{\"help\": \"a word read\"}" '' A decl "$O/ops" read
t ops-word-stat-x 0 "stat x$T{\"help\": \"stat x\"}" '' A decl "$O/ops" stat x
t ops-word-req 0 "req read$T{\"help\": \"a word read\"}" '' A decl "$O/ops" req
t ops-not-after-side 1 '' "aos: $O/ops x: nothing declared (no entry of $O/ops/.decl answers for them)" A decl "$O/ops" x
t ops-which-call 1 "call $O/opsonly: nothing (no declaration answers, it takes no requests now, and there is nothing to run)" '' A which call "$O/opsonly" read
t ops-call 126 '' "aos: $O/opsonly takes no requests now and has no exec metatable: it is not running, and there is nothing to run" A call "$O/opsonly" read
t ops-cost 1 '' "aos: $O/opsonly read: no cost declared ($O/opsonly has no .cost, and no entry of its declaration $O/opsonly/.decl answers for them)" A cost "$O/opsonly" read
t ops-include-no-at 0 "read$T{\"help\": \"the procs\"}"$'\n'"req x$T{\"help\": \"x\"}" '' A decl "$O/opsnoat"
t ops-under-at-left-out 0 "req m x$T{\"help\": \"x\"}" '' A decl "$O/opsat"
t ops-under-outer-at 0 "req m x$T{\"help\": \"x\"}" '' A decl "$O/opsnest"
# include written wrong: one line each, own calls still count
t include-not-array 0 "req own$T{\"help\": \"own\"}" "${WN}$O/wrong1/.decl: \"include\" is not a JSON array; it includes nothing" A decl "$O/wrong1"
G="${WN}$O/wrong2/.decl: the include"
t include-items-wrong 0 "req own$T{\"help\": \"own\"}" "$G 5 is written wrong (neither an address nor an object); it declares nothing
$G {\"at\": \"x\"} is written wrong (an object without \"path\"); it declares nothing
$G {\"path\": \"aos-spec/req\", \"at\": \" bad\"} is written wrong (\"at\" is not words one blank apart); it declares nothing
$G \"\" is written wrong (the address is empty); it declares nothing
$G {\"path\": \"aos-spec/req\", \"at\": \"\"} is written wrong (\"at\" is not words one blank apart); it declares nothing" A decl "$O/wrong2"
# --claims: order met, (address, at) once, relative printed absolute, exit 0 / 1 / 2
t claims-order 0 "$L/b1.json
aos-spec/req
aos-spec/ext${T}agent
aos-spec/req${T}agent
aos-spec/mark
\$AOS_HOME/iface/onlyhome
$L/none.json" "${WN}$O/claims/.decl/b.json: the include \"../../../lib/none.json\" is not resolved (no such file or folder: $L/none.json); it declares nothing" A decl --claims "$O/claims"
t claims-nested-at 0 "aos-spec/agentif.json${T}x"$'\n'"aos-spec/ext${T}x agent"$'\n'"aos-spec/req${T}x agent" '' A decl --claims "$O/nest"
t claims-relative 0 "$L/rel" '' A decl --claims "$O/rel"
t claims-diamond 0 "$L/b1.json"$'\n'"aos-spec/req"$'\n'"$L/b2.json" '' A decl --claims "$O/diamond"
t claims-none 1 '' "aos: $O/none: includes nothing ($O/none/.decl writes no include)" A decl --claims "$O/none"
t claims-no-decl 1 '' "aos: $O/nodecl: includes nothing ($O/nodecl has no .decl)" A decl --claims "$O/nodecl"
t claims-words 2 '' 'aos: decl --claims takes X alone, no words after it (usage: aos decl [--check | --claims] X [WORDS...])' A decl --claims "$O/str" req
t claims-with-check 2 '' 'aos: decl: --check and --claims do not go together (usage: aos decl [--check | --claims] X [WORDS...])' A decl --claims --check "$O/str"
t check-with-claims 2 '' 'aos: decl: --check and --claims do not go together (usage: aos decl [--check | --claims] X [WORDS...])' A decl --check --claims "$O/str"
t claims-no-x 2 '' "aos: $O/nope: no such file or folder" A decl --claims "$O/nope"
# a .json file as X; any other file as before
t json-file-x 0 ".$T{\"help\": \"ext itself\"}
req$T{\"help\": \"what this level carries\"}
req add$T{\"usage\": \"add <name>\"}
$REQ
req ls$T{\"help\": \"list\"}" '' A decl "$S/ext/decl.json"
t json-file-words 0 "req ls$T{\"help\": \"list\"}" '' A decl "$S/ext/decl.json" req ls
t json-file-claims 0 'aos-spec/req' '' A decl --claims "$S/ext/decl.json"
t json-file-check 0 "summary${T}5 entries, 0 checked, 5 skipped${T}0 mismatch, 0 not declared, 0 unresolved, 0 clash" '' A decl --check "$S/ext/decl.json"      # nothing live is asked
t json-file-not-decl 1 '' "${WN}$L/common.json: \"decl\" is missing, not 1; nothing of it is declared
aos: $L/common.json: nothing declared (no entry of $L/common.json answers for them)" A decl "$L/common.json"
t other-file-x 1 '' "aos: $L/plain.txt: nothing declared ($L/plain.txt is a file, and only a folder has a .decl)" A decl "$L/plain.txt"

finish
