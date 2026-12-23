# srv_tool.sh: part of srv.sh: aos-srv itself (ls, check, set, refusals that change nothing, bad links, undo).
TE=$(text llms/kernel/procs/eca-kernel); TA=$(text llms/kernel/procs/api-proxy); TL=$(text llms/kernel/procs/api-local)
t none-check 1 '' "aos-srv: no links in $S; make one: $TOOL --root $R set ROLE PROC" "$TOOL" --root "$R" check
t none-ls 0 '' "aos-srv: no links in $S" "$TOOL" --root "$R" ls
eq none-no-folder gone "$([ -e "$S" ] && echo there || echo gone)"
t set-eca 0 "set $S/eca-kernel -> $TE"$'\n'"undo: $TOOL --root $R rm eca-kernel" '' "$TOOL" --root "$R" set eca-kernel "$N/eca-kernel"
chk set-proxy '^set ' "$(SR set api-proxy "$N/api-proxy")"
chk set-local '^set ' "$(SR set api-local "$N/api-local/")"
eq text-eca "$TE" "$(readlink "$S/eca-kernel")"
eq text-proxy "$TA" "$(readlink "$S/api-proxy")"
eq text-local "$TL" "$(readlink "$S/api-local")"
t ls 0 "api-local	$TL	$N/api-local
api-proxy	$TA	$N/api-proxy
eca-kernel	$TE	$N/eca-kernel" '' "$TOOL" --root "$R" ls
t check-all 0 "ok	api-local	$N/api-local	by hand
ok	api-proxy	$N/api-proxy	by hand
ok	eca-kernel	$N/eca-kernel	by hand" '' "$TOOL" --root "$R" check
t set-same 0 "$S/eca-kernel is already -> $TE; nothing changed" '' "$TOOL" --root "$R" set eca-kernel "$N/eca-kernel"

snap() { find -H "$S" -printf '%P %y %l\n' | sort; }
refused() {   # refused NAME WANT-TEXT CMD...: exit 2, the text, the links as they were
  local name=$1 want=$2 before out rc; shift 2
  before=$(snap); out=$(timeout 90 "$@" 2>&1); rc=$?
  eq "$name-exit" 2 "$rc"
  chk "$name-why" "error: .*$want" "$out"
  eq "$name-unchanged" "$before" "$(snap)"
}
T=("$TOOL" --root "$R")
refused outside 'is not under' "${T[@]}" set api-proxy "$W/outside"
refused not-procs 'is not under' "${T[@]}" set api-proxy "$R"
refused through 'goes through' "${T[@]}" set api-local "$S/api-proxy"
refused dotdot 'is not under' "${T[@]}" set api-local "$P/../../.."
refused stopped 'does not answer "state"' "${T[@]}" set api-local "$P/dead"
refused absent 'no proc at' "${T[@]}" set api-local "$P/never"
: >"$S/plain"
refused plain 'is not a link' "${T[@]}" set plain "$N/api-proxy"
refused plain-rm 'no link at' "${T[@]}" rm plain
t plain-check 1 "bad	plain	not a link" '' "${T[@]}" check plain
rm "$S/plain"
refused outside-empty 'an empty place' env AOS_REFS_OUTSIDE="$W/outside::" "${T[@]}" rm api-local
refused outside-unset 'AOS_REFS_OUTSIDE is set but empty' env AOS_REFS_OUTSIDE= "${T[@]}" rm api-local
: >"$P/afile"
refused proc-file 'is not a folder' "${T[@]}" set api-local "$P/afile"
rm "$P/afile"; ln -s "$W/outside" "$P/leak"
refused proc-leak 'leads out of' "${T[@]}" set api-local "$P/leak"
rm "$P/leak"
mv "$S" "$R/kernel/links.real"; ln -s links.real "$S"
refused folder-link 'symbolic link' "${T[@]}" set api-local "$N/api-proxy"
chk folder-link-check "^bad	api-local	$S is, or lies behind, a symbolic link	by hand$" "$(SR check api-local)"
rm "$S"; mv "$R/kernel/links.real" "$S"
ln -s . "$R/kernel/behind"
chk folder-behind '^aos-srv: error: .* lies behind, a symbolic link' "$(AOS_SRV=kernel/behind/x SR set api-local "$N/api-proxy")"
eq folder-behind-none gone "$([ -e "$R/kernel/x" ] && echo there || echo gone)"
rm "$R/kernel/behind"
refused role-slash 'not a role name' "${T[@]}" set a/b "$N/api-proxy"
refused role-dot 'not a role name' "${T[@]}" set .x "$N/api-proxy"
refused root-empty '--root needs a value' "$TOOL" --root '' set api-local "$N/api-proxy"
refused root-dash '--root needs a value' "$TOOL" --root --allow-stopped set api-local "$N/api-proxy"
refused root-no-kernel 'no kernel at' "$TOOL" --root "$W/outside" set api-local "$N/api-proxy"
# without --root: the top above $AOS_KERNEL, never the live tree for another install; HOME is made up
FH=$W/fakehome; I=$P/user/scratch/r; mkdir -p "$FH/aos/run/root/kernel/srv" "$FH/aos/home" "$I/kernel"
ND=(env -u AOS_HOME -u AOS_KERNEL HOME="$FH")
eq root-nested "$("${T[@]}" ls)" "$("${ND[@]}" AOS_HOME="$H" AOS_KERNEL="$N/api-proxy" "$TOOL" ls 2>&1)"
chk root-inside "no links in $I/$PLACE\$" "$("${ND[@]}" AOS_KERNEL="$I/kernel/procs/x" "$TOOL" ls 2>&1)"
refused root-nowhere 'no kernel/ folder.*nothing changed' "${ND[@]}" AOS_KERNEL="$W/nowhere" "$TOOL" rm api-local
refused root-other-home 'give --root' "${ND[@]}" AOS_HOME="$W/outside" "$TOOL" rm api-local
chk root-live "no links in $FH/aos/run/root/$PLACE\$" "$("${ND[@]}" "$TOOL" ls 2>&1)"
chk root-own-home "no links in $FH/aos/run/root/$PLACE\$" "$("${ND[@]}" AOS_HOME="$FH/aos/home" "$TOOL" ls 2>&1)"
rm -rf "$P/user/scratch" "$FH"
refused srv-empty 'AOS_SRV is' env AOS_SRV= "${T[@]}" set api-local "$N/api-proxy"
refused srv-up 'AOS_SRV is' env AOS_SRV=../x "${T[@]}" set api-local "$N/api-proxy"
refused refs-srv-up 'AOS_SRV is' env AOS_SRV=../x "$REPO/wf/tools/aos-refs" --root "$R" --outside none "$N/api-proxy"

ln -s "$(text gone)" "$S/dang"
t dang-check 1 "bad	dang	leads nowhere: $(text gone)	by hand" '' "${T[@]}" check dang
chk dang-ls "^dang	$(text gone)	leads nowhere$" "$(SR ls)"
t miss-check 1 "bad	nobody	missing; make it: $TOOL --root $R set nobody <the proc's path>" '' "${T[@]}" check nobody
ln -s "$N/api-proxy" "$S/abs"; chk abs-check "^bad	abs	absolute link text" "$(SR check abs)"; rm "$S/abs"
ln -s "$(python3 -I -c 'import os,sys; print(os.path.relpath(*sys.argv[1:]))' "$W/outside" "$S")" "$S/out"
chk out-check "^bad	out	link text .* leaves $P" "$(SR check out)"; rm "$S/out"
ln -s "$(text dead)" "$S/asleep"; chk asleep-check '^bad	asleep	does not answer "state"' "$(SR check asleep)"; rm "$S/asleep"

out=$(SR set api-local "$N/api-proxy"); undo=$(printf '%s\n' "$out" | sed -n 's/^undo: //p')
eq repoint "$TA" "$(readlink "$S/api-local")"
chk undo-run '^set ' "$(eval "$undo" 2>&1)"
eq undo-back "$TL" "$(readlink "$S/api-local")"
out=$(SR set dang "$N/api-proxy"); undo=$(printf '%s\n' "$out" | sed -n 's/^undo: //p')
chk undo-dang-flag ' --allow-stopped set dang ' "$undo"
chk undo-dang-run '^set ' "$(eval "$undo" 2>&1)"
eq undo-dang-back "$(text gone)" "$(readlink "$S/dang")"
chk rm-dang '^removed ' "$(SR rm dang)"
eq no-temporaries 'api-local api-proxy eca-kernel' "$(ls -A "$S" | tr '\n' ' ' | sed 's/ $//')"
