# refs_args.sh: part of refs.sh: an option value that is empty or starts with "-" is refused (exit 2), never replaced by a default.
# HOME is a made-up one whose ~/aos/run/root is the default tree: a fallback to the default would change its link.
FH=$W/fakehome; mkdir -p "$FH/aos/run/root/kernel/procs/"{x,y} "$FH/aos/run/root/kernel/srv"
D=$FH/aos/run/root; ln -s ../procs/x "$D/kernel/srv/role"
args() {   # args NAME WANT-REGEX [ENV=VALUE...] -- WORD...: --do on the default tree with these words more
  local name=$1 want=$2 e=() out rc; shift 2
  while [ "$1" != -- ]; do e+=("$1"); shift; done; shift
  out=$(env HOME="$FH" "${e[@]}" "$REFS" --to "$D/kernel/procs/y" --do --only link "$@" "$D/kernel/procs/x" 2>&1); rc=$?
  eq "args-$name-rc" 2 "$rc"
  chk "args-$name-why" "^aos-refs: error: .*$want" "$out"
  eq "args-$name-unchanged" ../procs/x "$(readlink "$D/kernel/srv/role")"
}
for o in --root --outside --also --repo-history --only --to; do
  args "empty$o" "$o needs a value" -- --outside none "$o" ''
  args "empty-eq$o" "$o needs a value" -- --outside none "$o="
  args "dash$o" "$o needs a value" -- --outside none "$o" --allow-stopped
done
args outside-hole 'an empty place' -- --outside "$W::$W"
for v in AOS_REFS_ROOT AOS_REFS_OUTSIDE AOS_HOME; do args "env-$v" "$v is set but empty" "$v=" --; done
env HOME="$FH" "$REFS" --to "$D/kernel/procs/y" --do --only link --outside none "$D/kernel/procs/x" >/dev/null 2>&1
eq args-control-default-tree-used ../procs/y "$(readlink "$D/kernel/srv/role")"
