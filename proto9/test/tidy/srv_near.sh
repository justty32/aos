# srv_near.sh: part of srv.sh: a role held for a sub-tree (`kernel srv --under`) beside the same role at the top: aos-srv, aos-refs, aos-mv.
new "$R" near kernel; G=$P/near; new "$G" s fsm-text; new "$G" s2 fsm-text
W1=$G/kernel/procs/s; W2=$G/kernel/procs/s2; GS=$G/$PLACE
eq near-top-role '' "$(A "$R" kernel srv coder helper)"
eq near-role '' "$(A "$G" kernel srv --under "$G" s helper)"
up "$GS/helper"
both="ok	helper	$C	service
ok	helper	$W1	service	under $G"
t near-check 0 "$both" '' "$TOOL" --root "$R" check helper
t near-check-sub 0 "ok	helper	$W1	service" '' "$TOOL" --root "$G" check helper
out=$(SR check); eq near-all-exit 0 "$?"
eq near-all "$both" "$(printf '%s\n' "$out" | grep -P '^\w+\thelper\t')"
chk near-all-own "^ok	api-local	$N/api-local	by hand\$" "$out"
eq near-ls-dots 0 "$("$TOOL" --root "$G" ls | grep -c '^\.')"

# aos-refs: the link and the mark of the sub-tree are its kernel's
out=$(timeout 90 "$REPO/wf/tools/aos-refs" --root "$R" --outside none --only link "$W1" --to "$W2" --do 2>&1)
for x in helper .helper; do
  chk "near-refs-$x" "^link	no	$G	$PLACE/$x#	.*helper is held by $W1 " "$out"
  eq "near-refs-$x-kept" "$(text s)" "$(readlink "$GS/$x")"
done
chk near-refs-call "then aos req $G kernel srv --under $G s2 helper; the new path is $W2\$" "$out"

A "$G" kernel kill s >/dev/null || die kill-near failed
downline="bad	helper	held by $W1 (stopped), no link: its proc is down: start it: aos req $G kernel start s"
t near-down 1 "ok	helper	$C	service
$downline	under $G" '' "$TOOL" --root "$R" check helper
t near-down-sub 1 "$downline" '' "$TOOL" --root "$G" check helper
out=$(timeout 90 "$TOOL" --root "$G" set helper "$W2" 2>&1); eq near-set-exit 2 "$?"
chk near-set-says "helper is held by $W1 .*, then aos req $G kernel srv --under $G s2 helper; nothing changed\$" "$out"
out=$(timeout 90 "$TOOL" --root "$G" rm helper 2>&1); eq near-rm-exit 1 "$?"
chk near-rm-says "is kept: helper is held by $W1 .*; to take it away: aos req $G kernel srv --rm s\$" "$out"
eq near-mark-kept "$(text s)" "$(readlink "$GS/.helper")"
x=${downline##*start it: }; eval "$x" </dev/null >/dev/null 2>&1; up "$GS/helper"
t near-mended 0 "$both" '' "$TOOL" --root "$R" check helper

# a mark left with no holder: set takes no notice of it, rm takes it away, with or without a link
ln -s "$(text gone)" "$GS/.ghost"
chk near-left-rm "^removed $GS/.ghost: a mark left behind" "$("$TOOL" --root "$G" rm ghost 2>&1)"
eq near-left-gone gone "$([ -L "$GS/.ghost" ] && echo there || echo gone)"
ln -s "$(text gone)" "$GS/.ghost"
chk near-left-set '^set ' "$("$TOOL" --root "$G" set ghost "$W2" 2>&1)"
out=$("$TOOL" --root "$G" rm ghost 2>&1); eq near-left-both-exit 0 "$?"
chk near-left-both "^removed $GS/.ghost: a mark left behind" "$out"
eq near-left-both-gone 'gone gone' "$([ -L "$GS/ghost" ] && echo there || echo gone) $([ -L "$GS/.ghost" ] && echo there || echo gone)"

# aos-mv: the holder alone, or a kernel holding one that serves a kernel above what moves, is refused; the whole sub-tree keeps it
new "$G" h kernel; H2=$G/kernel/procs/h; new "$H2" d fsm-text
eq near-deep-role '' "$(A "$H2" kernel srv --under "$G" d deeper)"
state() { cat "$R/kernel/registry.json" "$G/kernel/registry.json" "$H2/kernel/registry.json"; ls -A "$P" "$G/kernel/procs" "$GS"; }
M() { timeout 300 "$MV" --root "$R" --outside "$W/outside" --stop "$@" 2>&1; }
before=$(state); out=$(M "$W1" "$P/s-out"); eq near-mv-one-exit 2 "$?"
chk near-mv-one "refused: $W1 has the role helper for the sub-tree of $G only.*kernel srv --rm s; .*kernel srv --under $G s helper" "$out"
eq near-mv-one-unchanged "$before" "$(state)"
out=$(M "$H2" "$P/h-out"); eq near-mv-deep-exit 2 "$?"
chk near-mv-deep "refused: $H2/kernel/procs/d has the role deeper for the sub-tree of $G only" "$out"
eq near-mv-deep-unchanged "$before" "$(state)"
out=$(M "$G" "$P/near2"); rc=$?
eq near-mv-all-exit 0 "$rc"; [ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
G2=$P/near2; up "$G2/$PLACE/helper"; up "$G2/$PLACE/deeper"
out=$(SR check helper deeper); eq near-moved-exit 0 "$?"
eq near-moved "ok	helper	$C	service
ok	deeper	$G2/kernel/procs/h/kernel/procs/d	service	under $G2
ok	helper	$G2/kernel/procs/s	service	under $G2" "$out"
A "$R" kernel srv --rm coder >/dev/null || die role-rm-coder failed
