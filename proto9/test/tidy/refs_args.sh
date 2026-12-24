# refs_args.sh: part of refs.sh: an option value that is empty or starts with "-" is refused (exit 2), never replaced by a default.
# HOME is a made-up one whose ~/aos/run/root is the default tree and ~/aos/peer has a link: --do going on would repoint it.
FH=$W/fakehome; mkdir -p "$FH/aos/run/root/kernel/procs/"{x,y} "$FH/aos/run/root/kernel/srv" "$FH/aos/peer"
D=$FH/aos/run/root; ln -s ../procs/x "$D/kernel/srv/role"; Q=$FH/aos/peer; ln -s "$D/kernel/procs/x" "$Q/port"
args() {   # args NAME WANT-REGEX [ENV=VALUE...] -- WORD...: --do on the default tree with these words more
  local name=$1 want=$2 e=() out rc; shift 2
  while [ "$1" != -- ]; do e+=("$1"); shift; done; shift
  out=$(env -u AOS_HOME -u AOS_KERNEL HOME="$FH" "${e[@]}" "$REFS" --to "$D/kernel/procs/y" --do --only link "$@" "$D/kernel/procs/x" 2>&1); rc=$?
  eq "args-$name-rc" 2 "$rc"
  chk "args-$name-why" "^aos-refs: error: .*$want" "$out"
  eq "args-$name-unchanged" "$D/kernel/procs/x" "$(readlink "$Q/port")"
}
for o in --root --outside --also --repo-history --only --to; do
  args "empty$o" "$o needs a value" -- --outside "$Q" "$o" ''
  args "empty-eq$o" "$o needs a value" -- --outside "$Q" "$o="
  args "dash$o" "$o needs a value" -- --outside "$Q" "$o" --allow-stopped
done
args outside-hole 'an empty place' -- --outside "$W::$W"
for v in AOS_REFS_ROOT AOS_REFS_OUTSIDE AOS_HOME; do args "env-$v" "$v is set but empty" "$v=" --; done
out=$(env -u AOS_HOME -u AOS_KERNEL HOME="$FH" "$REFS" --to "$D/kernel/procs/y" --do --only link --only unknown --allow-stopped --outside "$Q" "$D/kernel/procs/x" 2>&1)
chk args-control-default-tree-used "\t$D\tkernel/srv/role#" "$out"
eq args-control-do "$D/kernel/procs/y" "$(readlink "$Q/port")"
# the tree taken without --root: a link to $X in each made-up tree, so the hit's path tells which tree was scanned
X=$FH/target; O=$FH/other; I=$O/kernel/procs/sub/scratch/r
mkdir -p "$X" "$FH/otherhome" "$FH/aos/home" "$O/kernel/procs/sub/kernel/procs/a" "$O/kernel/srv" "$I/kernel/srv"
for t in "$D" "$O" "$I"; do ln -s "$X" "$t/kernel/srv/t"; done; mkdir -p "$O/kernel/procs/b"
ln -s "$O/kernel/procs/b" "$O/kernel/srv/b"
def() {   # def NAME WANT-RC WANT-REGEX OLD [ENV=VALUE...]: aos-refs OLD from a shell with only these of AOS_HOME, AOS_KERNEL
  local name=$1 rc=$2 want=$3 old=$4 out; shift 4
  out=$(env -u AOS_HOME -u AOS_KERNEL HOME="$FH" "$@" "$REFS" --outside none --only unknown "$old" 2>&1); eq "root-$name-rc" "$rc" $?
  chk "root-$name" "$want" "$out"
}
def live 1 "\t$D\tkernel/srv/t#" "$X"
def own-home 1 "\t$D\tkernel/srv/t#" "$X" AOS_HOME="$FH/aos/home"
def nested 1 "\t$O\tkernel/srv/t#" "$X" AOS_KERNEL="$O/kernel/procs/sub/kernel/procs/a" AOS_HOME="$FH/otherhome"
def inside 1 "\t$I\tkernel/srv/t#" "$X" AOS_KERNEL="$I/kernel/procs/x"
def nowhere 2 '^aos-refs: error: .*no kernel/ folder.*nothing changed' "$X" AOS_KERNEL="$FH/nowhere"
def other-home 2 '^aos-refs: error: .*give --root' "$X" AOS_HOME="$FH/otherhome"
def old-names-it 1 "\t$O\tkernel/srv/b#" "$O/kernel/procs/b" AOS_HOME="$FH/otherhome"
def old-over-nowhere 1 "\t$O\tkernel/srv/b#" "$O/kernel/procs/b" AOS_KERNEL="$FH/nowhere"
def old-elsewhere 1 "\t$O\tkernel/srv/b#" "$O/kernel/procs/b"
