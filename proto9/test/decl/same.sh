#!/usr/bin/env bash
# same.sh: run read-only aos commands over every corpus folder against two homes (old = --base, new) and compare stdout, stderr and exit code byte for byte.
# usage: same.sh <decl|cmds|check> <new home> <work folder> <old home> <corpus list file (one folder per line)>
# decl: `aos decl X words`; cmds: aos help / which / cost on X; check: `aos decl --check X words` (the summary's last two counts, unresolved and clash, cut off on both sides).
here=$(cd "$(dirname "$0")" && pwd)
. "$here/lib.sh"
kind=${1:?usage: same.sh <decl|cmds|check> <new home> <work> <old home> <corpus file>}
new=$(realpath "${2:?new home}"); W=${3:?work folder}; old=$(realpath "${4:?old home}"); list=${5:?corpus file}
init "same-$kind" "$new" "$W"
mkdir -p "$W"
[ -x "$old/bin/aos" ] && [ -x "$new/bin/aos" ] || { echo "same-$kind: need two installed homes" >&2; exit 2; }
case "$kind" in
  decl) sets=("" "req" "exec" "agent" "ext" "." "req agent say hello" "kernel" "req ext ls" "exec eca open" "agent mail" "llm" "webchat" "nosuchword") ;;
  cmds) sets=("help" "help agent" "help agent timer" "help agent timer add" "help ext" "help eca" "help kernel" "which" "which agent say"
              "which eca open" "which ext ls" "cost" "cost req agent say" "cost exec eca open") ;;
  check) sets=("" "exec" "req" "exec agent" "stat" "nosuchword") ;;
  *) echo "same.sh: kind is decl, cmds or check" >&2; exit 2 ;;
esac
side() {   # side <home> <out prefix> <aos args...>: one call under that home, output files <prefix>.out and <prefix>.err
  local h=$1 p=$2; shift 2
  env AOS_HOME="$h" PATH="$h/bin:$PATH" timeout 20 aos "$@" > "$p.out" 2> "$p.err" < /dev/null; echo "rc=$?" >> "$p.out"
}
while IFS= read -r d; do
  [ -n "$d" ] || continue
  for w in "${sets[@]}"; do
    # shellcheck disable=SC2086
    set -- $w
    case "$kind" in
      decl) args=(decl "$d" "$@") ;;
      cmds) sub=$1; shift; args=("$sub" "$d" "$@") ;;
      check) args=(decl --check "$d" "$@") ;;
    esac
    side "$old" "$W/old" "${args[@]}"; side "$new" "$W/new" "${args[@]}"
    [ "$kind" = check ] && sed -i -E 's/^(summary\t.*), [0-9]+ unresolved, [0-9]+ clash$/\1/' "$W/old.out" "$W/new.out"
    if cmp -s "$W/old.out" "$W/new.out" && cmp -s "$W/old.err" "$W/new.err"; then
      pass=$((pass+1)); echo "PASS $d [$w]"
    else
      fail=$((fail+1)); echo "FAIL $d [$w]"
      { diff "$W/old.out" "$W/new.out"; diff "$W/old.err" "$W/new.err"; } | sed 's/^/  | /'
    fi
  done
done < "$list"
finish
