# srv_move.sh: part of srv.sh: aos-refs to a link and back; aos-mv repoints the links and leaves the llm lines; another $AOS_SRV.
REFS() { timeout 120 "$REPO/wf/tools/aos-refs" --root "$R" --outside none "$@" 2>&1; }
llmline "$U" "$N/api-proxy"; was=$(words "$U")
out=$(REFS "$N/api-proxy" --to "$S/api-proxy" --do)
chk refs-to-link "^changed $U: 1 word" "$out"
chk refs-link-alone 'NEW leads to OLD, left alone' "$out"
eq refs-link-text "$TA" "$(readlink "$S/api-proxy")"
eq refs-words "${was//$N\/api-proxy/$S\/api-proxy}" "$(words "$U")"
out=$(REFS "$N/api-proxy")
eq refs-no-llm 0 "$(printf '%s\n' "$out" | grep -c '^llm	')"
chk refs-ran '^aos-refs: [0-9]+ to change' "$out"
chk refs-back "^changed $U: 1 word" "$(REFS "$S/api-proxy" --to "$N/api-proxy" --do)"
eq refs-back-words "$was" "$(words "$U")"

llmline "$U" "$S/api-proxy"; was=$(words "$U"); coder=$(words "$C")
move() {   # move NAME OLD NEW
  local out rc; out=$(timeout 300 "$MV" --root "$R" --outside "$W/outside" --stop "$2" "$3" 2>&1); rc=$?
  eq "$1-exit" 0 "$rc"; [ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
}
held_at() { waitfor qhas "$1" "held	.*	$C	"; eq "$2-held" 0 "$?"; }
hold "$W/hold"; held_at "$N/eca-kernel" first
move eca-out "$N/eca-kernel" "$P/eca-kernel"
eq eca-out-link "$(text eca-kernel)" "$(readlink "$S/eca-kernel")"
up "$S/eca-kernel"; held_at "$P/eca-kernel" eca-out
move eca-in "$P/eca-kernel" "$N/eca-kernel"
eq eca-in-link "$TE" "$(readlink "$S/eca-kernel")"
up "$S/eca-kernel"; held_at "$N/eca-kernel" eca-in

K2=$P/llms-other
move kernel "$L" "$K2"
for r in eca-kernel api-proxy api-local; do
  eq "kernel-link-$r" "$(text llms-other/kernel/procs/$r)" "$(readlink "$S/$r")"
  up "$S/$r"
done
eq kernel-lines "$was $coder" "$(words "$U") $(words "$C")"
chk kernel-ask '^echo: moved' "$(A "$U" agent ask moved)"
held_at "$K2/kernel/procs/eca-kernel" kernel
rm "$W/hold"; wait "$HP"; eq moved-hold-exit 0 "$?"
waitfor qhas "$S/eca-kernel" '^running 0 '; eq moved-slot-back 0 "$?"
move kernel-back "$K2" "$L"
for r in eca-kernel api-proxy api-local; do up "$S/$r"; done
chk back-check '^0$' "$(SR check >/dev/null; echo $?)"

# another name (and depth) for the folder: set, check and aos-mv work there
OTHER=kernel/fixed/here
mv "$S" "$W/srv.away"
export AOS_SRV=$OTHER
chk other-set '^set ' "$(SR set api-local "$N/api-local")"
eq other-text "$(text llms/kernel/procs/api-local "$OTHER")" "$(readlink "$R/$OTHER/api-local")"
eq other-check "ok	api-local	$N/api-local	by hand" "$(SR check)"
eq other-default-untouched gone "$([ -e "$S" ] && echo there || echo gone)"
move other "$N/api-local" "$P/api-local"
eq other-repointed "$(text api-local "$OTHER")" "$(readlink "$R/$OTHER/api-local")"
up "$R/$OTHER/api-local"
move other-back "$P/api-local" "$N/api-local"
eq other-repointed-back "$(text llms/kernel/procs/api-local "$OTHER")" "$(readlink "$R/$OTHER/api-local")"
unset AOS_SRV
rm -r "$R/kernel/fixed"; mv "$W/srv.away" "$S"
