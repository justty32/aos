#!/usr/bin/env bash
# test.sh: self-contained tests for workcopy; builds throwaway repos under /tmp and never touches a real repo.
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
WC="$HERE/workcopy"
for v in $(env | grep -o '^GIT_[A-Z_]*'); do unset "$v"; done
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t

T=$(mktemp -d /tmp/workcopy-test.XXXXXX) || exit 1
O=$(mktemp -d /var/tmp/workcopy-test.XXXXXX 2>/dev/null) || O=""
cleanup() {
  [ -n "$T" ] && case "$T" in /tmp/workcopy-test.*) chmod -R u+w "$T" 2>/dev/null; rm -rf "$T";; esac
  [ -n "$O" ] && case "$O" in /var/tmp/workcopy-test.*) chmod -R u+w "$O" 2>/dev/null; rm -rf "$O";; esac
}
trap cleanup EXIT

PASS=0
FAIL=0
good() { PASS=$((PASS + 1)); }
bad() { FAIL=$((FAIL + 1)); echo "FAIL: $1"; }
# t NAME CMD...: passes when CMD succeeds
t() { local n=$1; shift; if "$@" >/dev/null 2>&1; then good; else bad "$n"; fi; }
# rc WANT NAME CMD...: passes when CMD exits WANT; stdout/stderr kept in $T/out, $T/err
rc() {
  local want=$1 n=$2 got
  shift 2
  "$@" >"$T/out" 2>"$T/err"
  got=$?
  if [ "$got" = "$want" ]; then good; else bad "$n (rc $got, want $want)"; head -5 "$T/err"; fi
}
# rcn NAME CMD...: passes when CMD exits non-zero
rcn() { local n=$1; shift; if "$@" >/dev/null 2>&1; then bad "$n (succeeded)"; else good; fi; }
W() { python3 "$WC" "$@"; }

# sig DIR: modes, types and link targets of every file (ignoring .git and the marker)
# (only the owner-exec bit matters to git, so other permission bits are not compared)
sig() { (cd "$1" && find . \( -path ./.git -o -path ./.workcopy.json \) -prune -o \( -type f -o -type l \) -printf '%y %p -> %l\n' | LC_ALL=C sort; find . \( -path ./.git -o -path ./.workcopy.json \) -prune -o -type f -perm -u+x -printf 'exec %p\n' | LC_ALL=C sort); }
same() { [ "$(sig "$1")" = "$(sig "$2")" ] && diff -r -q -x .git -x .workcopy.json "$1" "$2"; }
gitsig() { (cd "$1" && find .git -type f -exec sha1sum {} + | LC_ALL=C sort); }
has() { grep -q -- "$2" "$1"; }
hasx() { grep -qx -- "$2" "$1"; }
clean_repo() { [ -z "$(git -C "$1" status --porcelain)" ]; }
head_of() { git -C "$1" rev-parse HEAD; }
commit() { git -C "$1" add -A && git -C "$1" commit -q -m "$2"; }

mksrc() {
  local d=$1
  mkdir -p "$d" && git init -q "$d" || return 1
  (
    cd "$d" || exit 1
    for f in a.txt b.txt other.txt del.txt; do
      i=1
      : >"$f"
      while [ $i -le 10 ]; do echo "$f line$i" >>"$f"; i=$((i + 1)); done
    done
    printf 'run\n' >run.sh
    printf 'old name content %s\n' 1 2 3 4 5 6 7 8 9 10 >old_name.txt
    printf 'sp\n' >"sp ace.txt"
    printf 'zh\n' >"中文.txt"
    printf 'dash\n' >./-dash.txt
    mkdir -p sub
    printf 'deep\n' >sub/deep.txt
    printf '\000\001\002\377abc\000' >bin.dat
    ln -s a.txt link
  ) || return 1
  commit "$d" init
}
# newcopy SRC DEST [extra args]
newcopy() { local s=$1 d=$2; shift 2; W new --repo "$s" --to "$d" "$@"; }
# settop FILE TEXT: replace the first line of FILE
settop() { { echo "$2"; tail -n +2 "$1"; } >"$1.tmp" && mv "$1.tmp" "$1"; }
# setbottom FILE TEXT: replace the last line of FILE
setbottom() { { head -n -1 "$1"; echo "$2"; } >"$1.tmp" && mv "$1.tmp" "$1"; }

# ---- 1. new: base == source, no remote, private .git
S=$T/s1; mksrc "$S"
CFG0=$(sha1sum <"$S/.git/config"); H0=$(head_of "$S")
rc 0 "new" newcopy "$S" "$T/w1"
t "new prints the path" has "$T/out" "workcopy: $T/w1"
t "copy tree equals source" same "$S" "$T/w1"
t "marker exists" test -f "$T/w1/.workcopy.json"
t "no remote" test -z "$(git -C "$T/w1" remote)"
t "one base commit" test "$(git -C "$T/w1" rev-list --count HEAD)" = 1
t "copy status clean (marker excluded)" clean_repo "$T/w1"
t "no alternates" test ! -e "$T/w1/.git/objects/info/alternates"
rcn "push from copy goes nowhere" git -C "$T/w1" push
rc 0 "second copy" newcopy "$S" "$T/w1b"
(cd "$T/w1b" && git gc -q --prune=now; printf 'junk\n' >.git/config; rm -rf .git/refs .git/objects .git/HEAD)
t "wrecking a copy's .git leaves source intact" git -C "$S" fsck --no-progress
t "source still clean" clean_repo "$S"
t "source HEAD unchanged" test "$(head_of "$S")" = "$H0"
t "source .git/config unchanged" test "$(sha1sum <"$S/.git/config")" = "$CFG0"
rc 0 "diff of untouched copy" W diff "$T/w1"
t "untouched copy has 0 files" has "$T/err" "0 files changed"
rc 0 "--rev" newcopy "$S" "$T/w1r" --rev HEAD
rc 2 "bad rev refused" newcopy "$S" "$T/w1x" --rev nosuchrev
t "bad rev leaves nothing" test ! -e "$T/w1x"

# ---- 2. every kind of change round-trips
S=$T/s2; mksrc "$S"
H0=$(head_of "$S"); CFG0=$(sha1sum <"$S/.git/config")
newcopy "$S" "$T/w2" >/dev/null
(
  cd "$T/w2" || exit 1
  echo changed >>a.txt
  echo new >new.txt
  rm del.txt
  mv old_name.txt renamed.txt
  echo extra >>renamed.txt
  chmod +x b.txt
  chmod +x run.sh
  printf '\000\377bin2\000' >newbin.dat
  printf '\000\001zzz\000' >>bin.dat
  echo x >>"sp ace.txt"
  echo y >>"中文.txt"
  echo z >>./-dash.txt
  mkdir -p "新/空"
  echo n >"新/空/new file.txt"
  ln -s b.txt newlink
  rm link
  ln -s b.txt link
)
GS0=$(gitsig "$T/w2")
rc 0 "diff -o" W diff "$T/w2" -o "$T/p2.diff"
t "diff did not modify the copy's .git" test "$(gitsig "$T/w2")" = "$GS0"
t "summary names files" has "$T/out" "renamed.txt"
t "summary counts files" has "$T/out" "files changed"
t "patch has rename" has "$T/p2.diff" "^rename from old_name.txt"
t "patch has binary" has "$T/p2.diff" "GIT binary patch"
t "patch has mode change" has "$T/p2.diff" "new mode 100755"
rc 0 "diff to stdout" bash -c "python3 '$WC' diff '$T/w2' >'$T/p2b.diff' 2>/dev/null"
t "stdout patch equals -o patch" cmp "$T/p2.diff" "$T/p2b.diff"
rc 2 "-o inside the copy refused" W diff "$T/w2" -o "$T/w2/x.diff"
rc 0 "check" W check "$T/w2" --repo "$S"
rc 0 "apply" W apply "$T/w2" --repo "$S"
cp "$T/out" "$T/apply2.out"
t "worktree equals copy" same "$S" "$T/w2"
t "nothing staged" git -C "$S" diff --cached --quiet
t "no new commit" test "$(head_of "$S")" = "$H0"
t "source config untouched" test "$(sha1sum <"$S/.git/config")" = "$CFG0"
t "apply lists new file" hasx "$T/apply2.out" "new.txt"
t "apply lists deleted file" hasx "$T/apply2.out" "del.txt"
t "apply lists rename source" hasx "$T/apply2.out" "old_name.txt"
t "apply lists rename target" hasx "$T/apply2.out" "renamed.txt"
t "apply lists dash file" hasx "$T/apply2.out" "-dash.txt"
t "apply lists chinese file" hasx "$T/apply2.out" "中文.txt"
t "apply lists spaced file" hasx "$T/apply2.out" "新/空/new file.txt"
t "worktree left uncommitted" test -n "$(git -C "$S" status --porcelain)"

# ---- 3. unrelated changes in the repo do not block
S=$T/s3; mksrc "$S"
newcopy "$S" "$T/w3" >/dev/null
settop "$T/w3/a.txt" "top changed by worker"
echo "other changed" >>"$S/other.txt"; commit "$S" "other"
echo "b dirty" >>"$S/b.txt"
rc 0 "check with unrelated repo changes" W check "$T/w3" --repo "$S"
rc 0 "apply with unrelated repo changes" W apply "$T/w3" --repo "$S"
t "a.txt carries worker change" test "$(head -n 1 "$S/a.txt")" = "top changed by worker"
t "unrelated dirty edit survives" has "$S/b.txt" "b dirty"
S=$T/s3b; mksrc "$S"
newcopy "$S" "$T/w3b" >/dev/null
settop "$T/w3b/a.txt" "top changed by worker"
setbottom "$S/a.txt" "bottom changed in repo"; commit "$S" "bottom"
rc 0 "check: same file, different region" W check "$T/w3b" --repo "$S"
t "overlap is reported" has "$T/out" "overlap (committed since base): a.txt"
rc 0 "apply: same file, different region" W apply "$T/w3b" --repo "$S"
t "both edits present" test "$(head -n 1 "$S/a.txt")" = "top changed by worker" -a "$(tail -n 1 "$S/a.txt")" = "bottom changed in repo"

# ---- 4. conflict: nothing is touched
S=$T/s4; mksrc "$S"
newcopy "$S" "$T/w4" >/dev/null
settop "$T/w4/a.txt" "worker top"
echo "b by worker" >>"$T/w4/b.txt"
settop "$S/a.txt" "repo top"; commit "$S" "conflicting"
H0=$(head_of "$S")
rc 1 "check conflict" W check "$T/w4" --repo "$S"
t "check says FAILED" has "$T/out" "FAILED"
rc 1 "apply conflict" W apply "$T/w4" --repo "$S"
t "conflict: repo still clean" clean_repo "$S"
t "conflict: other file in the patch not applied" test "$(tail -n 1 "$S/b.txt")" = "b.txt line10"
t "conflict: HEAD unchanged" test "$(head_of "$S")" = "$H0"

# ---- 5. uncommitted work in the repo on a touched file
S=$T/s5; mksrc "$S"
newcopy "$S" "$T/w5" >/dev/null
settop "$T/w5/a.txt" "worker top"
setbottom "$S/a.txt" "my uncommitted bottom"
BEFORE=$(cat "$S/a.txt")
rc 0 "check with dirty overlap" W check "$T/w5" --repo "$S"
t "check warns" has "$T/out" "overlap (uncommitted in repo):  a.txt"
rc 1 "apply refuses dirty file" W apply "$T/w5" --repo "$S"
t "refusal lists the file" has "$T/out" "a.txt"
t "refusal changed nothing" test "$(cat "$S/a.txt")" = "$BEFORE"
rc 0 "apply --force-dirty" W apply "$T/w5" --repo "$S" --force-dirty
t "force-dirty keeps both edits" test "$(head -n 1 "$S/a.txt")" = "worker top" -a "$(tail -n 1 "$S/a.txt")" = "my uncommitted bottom"

# ---- 6. --only
S=$T/s6; mksrc "$S"
newcopy "$S" "$T/w6" >/dev/null
echo w >>"$T/w6/a.txt"; echo w >>"$T/w6/b.txt"; echo w >>"$T/w6/-dash.txt"; mkdir -p "$T/w6/sub"; echo n >"$T/w6/sub/new.txt"
rc 0 "apply --only a.txt" W apply "$T/w6" --repo "$S" --only a.txt
t "only: lists a.txt" hasx "$T/out" "a.txt"
t "only: does not list b.txt" bash -c "! grep -qx b.txt '$T/out'"
t "only: b.txt untouched" test "$(tail -n 1 "$S/b.txt")" = "b.txt line10"
t "only: a.txt changed" test "$(tail -n 1 "$S/a.txt")" = "w"
rc 2 "only: unmatched path" W apply "$T/w6" --repo "$S" --only nothere.txt
rc 0 "only: directory" W apply "$T/w6" --repo "$S" --only sub
t "only dir: new file arrived" test -f "$S/sub/new.txt"
t "only dir: dash file untouched" test "$(tail -n 1 "$S/-dash.txt")" = "dash"
rc 0 "only: ./-dash.txt" W apply "$T/w6" --repo "$S" --only ./-dash.txt
t "only dash: applied" test "$(tail -n 1 "$S/-dash.txt")" = "w"
rc 0 "only with equals form" W check "$T/w6" --repo "$S" --only=b.txt

# ---- 7. --with-uncommitted
S=$T/s7; mksrc "$S"
echo "dirty edit" >>"$S/a.txt"; echo "b dirty" >>"$S/b.txt"
echo "untracked" >"$S/u.txt"; rm "$S/del.txt"
rc 2 "with-uncommitted: unmatched path" newcopy "$S" "$T/w7x" --with-uncommitted nosuchfile
t "unmatched leaves no dest" test ! -e "$T/w7x"
rc 0 "with-uncommitted" newcopy "$S" "$T/w7" --with-uncommitted a.txt u.txt del.txt
t "carries edited file" has "$T/w7/a.txt" "dirty edit"
t "carries untracked file" test -f "$T/w7/u.txt"
t "carries deletion" test ! -e "$T/w7/del.txt"
t "does not carry unlisted edit" bash -c "! grep -q 'b dirty' '$T/w7/b.txt'"
t "marker records the files" has "$T/w7/.workcopy.json" "u.txt"
rc 0 "diff is empty right after new" W diff "$T/w7"
t "base includes the uncommitted state" has "$T/err" "0 files changed"
rc 0 "plain copy" newcopy "$S" "$T/w7p"
t "plain copy lacks untracked file" test ! -e "$T/w7p/u.txt"
settop "$T/w7/a.txt" "worker top"; echo "more" >>"$T/w7/u.txt"
rc 1 "apply onto dirty files refused" W apply "$T/w7" --repo "$S"
rc 0 "apply onto dirty files with force" W apply "$T/w7" --repo "$S" --force-dirty
t "dirty edit and worker edit both there" test "$(head -n 1 "$S/a.txt")" = "worker top" -a "$(tail -n 1 "$S/a.txt")" = "dirty edit"
t "untracked file got worker edit" test "$(tail -n 1 "$S/u.txt")" = "more"
t "unlisted dirty edit still there" has "$S/b.txt" "b dirty"

# ---- 8. drop
S=$T/s8; mksrc "$S"
newcopy "$S" "$T/w8" >/dev/null
mkdir "$T/plain" && echo keep >"$T/plain/f"
rc 2 "drop without marker" W drop "$T/plain"
t "unmarked dir survives" test -f "$T/plain/f"
rc 2 "drop the repo" W drop "$S"
t "repo survives" test -d "$S/.git"
rc 2 "drop home" W drop "$HOME"
rc 2 "drop /" W drop /
OUT_OK=0
if [ -n "$O" ]; then
  case "$(realpath "$O")" in /tmp/*) ;; *) OUT_OK=1;; esac
fi
if [ "$OUT_OK" = 1 ]; then
  rc 0 "new outside the scratch roots" newcopy "$S" "$O/w8o"
  rc 2 "drop outside allowed roots" W drop "$O/w8o"
  t "outside copy survives" test -f "$O/w8o/.workcopy.json"
  ln -s "$O/w8o" "$T/lnk"
  rc 2 "drop via symlink pointing out" W drop "$T/lnk"
  t "symlink target survives" test -f "$O/w8o/.workcopy.json"
  rc 2 "drop via symlink pointing out, trailing slash" W drop "$T/lnk/"
  t "symlink target survives (slash)" test -f "$O/w8o/.workcopy.json"
fi
ln -s "$T/w8" "$T/lnk2"
rc 2 "drop through a symlink inside the roots" W drop "$T/lnk2"
t "linked copy survives" test -f "$T/w8/.workcopy.json"
chmod -R a-w "$T/w8"
rc 0 "drop a copy (even read-only)" W drop "$T/w8"
t "copy is gone" test ! -e "$T/w8"
t "repo survives drop" test -d "$S/.git"

# ---- 9. new refusals
S=$T/s9; mksrc "$S"
mkdir -p "$S/sub"
rc 2 "new inside repo" newcopy "$S" "$S/sub/w"
t "nothing created inside repo" test ! -e "$S/sub/w"
rc 2 "new directly in repo" newcopy "$S" "$S/newdir"
rc 2 "new onto the repo" newcopy "$S" "$S"
rc 2 "new onto the repo's parent" newcopy "$S" "$T"
rc 2 "new onto home" newcopy "$S" "$HOME"
rc 2 "new onto /" newcopy "$S" /
rc 2 "new onto existing dir" newcopy "$S" "$T/plain"
git init -q "$T/other"
rc 2 "new inside another git work tree" newcopy "$S" "$T/other/wc"
t "nothing created in other tree" test ! -e "$T/other/wc"
ln -s "$S" "$T/lnkrepo"
rc 2 "new through a symlink into the repo" newcopy "$S" "$T/lnkrepo/w"
t "nothing created via symlink" test ! -e "$S/w"
rc 2 "new from a non-repo" newcopy "$T/plain" "$T/w9"
rc 2 "new from a repo subdirectory" newcopy "$S/sub" "$T/w9"
rc 2 "new when parent missing" newcopy "$S" "$T/nodir/w9"
t "repo still clean" clean_repo "$S"

# ---- 10. usage errors and misuse
newcopy "$S" "$T/w10" >/dev/null
rc 2 "check without --repo" W check "$T/w10"
rc 2 "check on a non-copy" W check "$T/plain" --repo "$S"
rc 2 "diff on a non-copy" W diff "$T/plain"
rc 2 "apply with copy inside repo" W apply "$S" --repo "$S"
rc 0 "no changes: apply is a no-op" W apply "$T/w10" --repo "$S"
t "no-op says nothing to apply" has "$T/out" "nothing to apply"
echo "nested" >"$T/w10/n.txt"; git init -q "$T/w10/nested"; echo x >"$T/w10/nested/f"; git -C "$T/w10/nested" add f; git -C "$T/w10/nested" commit -q -m n
rc 2 "nested repo in copy refused" W diff "$T/w10"
rm -rf "$T/w10/nested"
rc 0 "diff after removing nested repo" W diff "$T/w10"

echo "PASS $PASS FAIL $FAIL"
[ "$FAIL" = 0 ]
