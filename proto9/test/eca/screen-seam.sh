#!/usr/bin/env bash
# screen-seam.sh: harness eca-screen-seam: in the installed lib/agent/eca only ecascreen.py runs tmux (no kernel).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-screen-seam "$1" "$2"

pattern="'tmux'|\"tmux\"|\btmux_argv\(|\bSCREEN_KEYS\b|^[[:space:]]*(exec[[:space:]]+)?tmux[[:space:]]"
scan() {
  local hits rc line text
  hits=$(grep -rHnIE --exclude=ecascreen.py --exclude='*.md' --exclude-dir=docs --exclude-dir=__pycache__ -e "$pattern" -- "$1")
  rc=$?
  [ "$rc" -eq 1 ] && return 0
  [ "$rc" -eq 0 ] || return "$rc"
  local comment='^[[:space:]]*#'
  local reexport='^[[:space:]]*from ecascreen import [[:alnum:]_, ]+[[:space:]]*(#.*)?$'
  while IFS= read -r line; do
    text=${line#*:*:}
    [[ $text =~ $comment ]] && continue
    [[ $line == "$1/ecalib.py:"* && $text =~ $reexport ]] && continue
    printf '%s\n' "$line"
  done <<< "$hits"
  return 0
}

chk() {
  local name=$1
  shift
  if "$@"; then
    pass=$((pass+1)); echo "PASS $name"
  else
    fail=$((fail+1)); echo "FAIL $name"
    [ -z "$out" ] || printf '%s\n' "$out" | sed 's/^/  | /'
  fi
}

src=$H/lib/agent/eca
out=$(scan "$src" 2>&1); rc=$?
chk seam-none test "$rc:$out" = '0:'
out=$(grep -nE -e "$pattern" -- "$src/ecascreen.py" | grep -vE '^[0-9]+:[[:space:]]*#')
chk seam-screen-has test -n "$out"

catches() {
  rm -rf -- "$W" && mkdir -p -- "$W" && cp -a -- "$src" "$W/copy" &&
    printf '%s\n' "subprocess.run(['tmux', 'ls'])" > "$W/copy/planted.py" &&
    printf '\n%s\n' "    E.tmux_argv(name, 'ls')" >> "$W/copy/agentscreen.py" || return 1
  out=$(scan "$W/copy" 2>&1) || return 1
  [[ $out == *"$W/copy/planted.py:"* && $out == *"$W/copy/agentscreen.py:"* ]]
}
out=
chk seam-catches catches
finish
