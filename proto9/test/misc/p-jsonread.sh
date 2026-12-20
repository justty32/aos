#!/usr/bin/env bash
# p-jsonread.sh: json_get and index_view refuse a FIFO, a device and a folder at once (no hang), and still read a normal file.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init jsonread "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
trap 'rm -rf "$W"' EXIT
mkfifo "$W/ff"; mkdir "$W/dir"
echo '{"a":[1,2]}' > "$W/n.json"
printf '# T\n\n## S\nhi\n' > "$W/n.md"
run() { printf '{"path":"%s"}' "$2" | timeout 5 "$H/tool/base/$1/.exec" 2>&1; echo "rc=$?"; }
chk() {   # chk NAME TOOL PATH WANT-RC GREP-PATTERN
  local out; out=$(run "$2" "$3")
  if [ "${out##*rc=}" = "$4" ] && printf '%s' "$out" | grep -q -- "$5"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$out" | head -5 | sed 's/^/  | /'; fi
}
for tool in json_get index_view; do
  chk "$tool-fifo" $tool "$W/ff" 1 "error: FileBad .* not a plain file"
  chk "$tool-dev-zero" $tool /dev/zero 1 "error: FileBad .* not a plain file"
  chk "$tool-missing" $tool "$W/none.json" 1 "error: FileMissing"
done
chk json_get-folder json_get "$W/dir" 1 "error: FileBad .* is a directory"
chk json_get-json json_get "$W/n.json#/a/1" 0 '^2'
chk json_get-md json_get "$W/n.md" 0 'hi'
chk index_view-json index_view "$W/n.json" 0 'no index'
chk index_view-md index_view "$W/n.md" 0 'no index'
finish
