#!/bin/sh
# md-lookup.sh: checks "File names and lookup" and "The meta key in .aosm" of base main-detail with real metatable programs in a temp folder (AOS_MTPP order, "mapping", what counts, refused
# parts); X is not written.
# Usage: md-lookup.sh (from the checker: AOS_OBJ, AOS_SPEC; AOS_SPEC is the base folder). Exit 0: all hold; 1: the first that fails (named on stderr).
# Starts with the probe `aos req X help` (so a folder or a stopped object fails); then works only in its own temp folder through `aos ls` (the read operation).
REQ_TEST=$AOS_SPEC/req/test; . "$REQ_TEST/req-lib.sh"
mk() { mkdir -p "$(dirname "$1")"; printf '#!/bin/sh\necho %s\n' "$2" > "$1"; chmod +x "$1"; }
ls_() { env -u AOS_MTPP "$@"; }
new() { rm -rf "$tmp/t"; mkdir "$tmp/t"; D=$tmp/t; }
want() { [ "$1" = "$2" ] || fail "$3: got '$1', expected '$2'"; }

# the order with AOS_MTPP=.aos: .aosls, .aos/ls, .aosread, .aos/read, then the default . (.ls, .read); each winner removed in turn
new; touch "$D/visible"; for f in .aosls .aos/ls .aosread .aos/read .ls .read; do mk "$D/$f" "$f"; done
for f in .aosls .aos/ls .aosread .aos/read .ls .read; do
  want "$(AOS_MTPP=.aos aos ls "$D" 2>&1)" "$f" "AOS_MTPP=.aos, the order"; rm -f "$D/$f"
done
aos ls "$D" 2>&1 | grep -qx visible || fail "with no metatable left, ls of the folder did not list it (the default)"

# parts: empty parts are not written; leading ./ is stripped; a part ending in / is joined directly; . tries only X/.ls, never X/./ls
new; mk "$D/.aosls" aosls; touch "$D/visible"
want "$(AOS_MTPP=':.aos:' aos ls "$D" 2>&1)" aosls "empty parts around .aos"
want "$(AOS_MTPP='./.aos' aos ls "$D" 2>&1)" aosls "leading ./ stripped"
want "$(AOS_MTPP='' aos ls "$D" 2>&1)" visible "AOS_MTPP empty: not written, the default only (the plain listing)"
new; mk "$D/.aos/ls" slash; want "$(AOS_MTPP=.aos/ aos ls "$D" 2>&1)" slash "part ending in /"
new; mk "$D/ls" child; out=$(AOS_MTPP=. aos ls "$D" 2>&1); [ "$out" != child ] || fail "AOS_MTPP=. tried X/./ls (the child object X/ls)"
# a part starting with / is a place of its own: its programs serve a folder they are not in
new; mk "$tmp/abs/ls" abs; want "$(AOS_MTPP="$tmp/abs" aos ls "$D" 2>&1)" abs "AOS_MTPP=<absolute folder>"
# a refused part (has ..): nothing performed, one English line that names it, a non-zero code
new; mk "$D/.ls" ran
for p in ../x a/../b; do
  out=$(AOS_MTPP="$p" aos ls "$D" 2>&1); rc=$?
  [ "$rc" -ne 0 ] && [ "$(printf '%s\n' "$out" | wc -l)" -eq 1 ] && printf '%s' "$out" | grep -qF -- "$p" && [ "$out" != ran ] \
    || fail "AOS_MTPP=$p: exit $rc, output '$out' (expected refusal, one line naming it)"
done

# what counts: a file that is not executable is as if absent, the next candidate is tried
new; mk "$D/.aosls" first; chmod -x "$D/.aosls"; mk "$D/.ls" second
want "$(AOS_MTPP=.aos aos ls "$D" 2>&1)" second "a non-executable candidate"

# mapping: values relative to X (not to the meta's folder) or absolute; before the prefixes; a target that does not count, or a bad mapping: as absent
new; mk "$D/bin/list" mapped; mk "$D/.ls" dotls; echo '{"mapping": {".ls": "bin/list"}}' > "$D/meta.json"
want "$(aos ls "$D" 2>&1)" mapped "mapping, relative to X"
echo "{\"mapping\": {\".ls\": \"$D/bin/list\"}}" > "$D/meta.json"; want "$(aos ls "$D" 2>&1)" mapped "mapping, absolute"
chmod -x "$D/bin/list"; echo '{"mapping": {".ls": "bin/list"}}' > "$D/meta.json"; want "$(aos ls "$D" 2>&1)" dotls "mapping to a non-executable"
chmod +x "$D/bin/list"; echo '{"mapping": {".other": "x", ".ls": "bin/list"}}' > "$D/meta.json"; want "$(aos ls "$D" 2>&1)" mapped "other keys in mapping ignored"
echo '{"x": 1}' > "$D/meta.json"; want "$(aos ls "$D" 2>&1)" dotls "meta without mapping"
echo 'not json' > "$D/meta.json"; want "$(aos ls "$D" 2>&1)" dotls "meta that is no JSON object"
for bad in '5' '{".ls": ""}' '{".ls": 3}'; do
  echo "{\"mapping\": $bad}" > "$D/meta.json"; out=$(aos ls "$D" 2>&1)
  [ "$(printf '%s\n' "$out" | wc -l)" -eq 2 ] && printf '%s\n' "$out" | grep -qx dotls && printf '%s\n' "$out" | grep -v '^dotls$' | grep -q '[A-Za-z]' \
    || fail "mapping $bad: expected one English line and the .ls run, got '$out'"
done

# .aosm "meta": a string, or an object with "."; relative to the folder with the .aosm; an empty or bad one: one English line, no mapping, prefixes still apply
new; mk "$D/bin/list" mapped; mk "$D/.ls" dotls; mkdir "$D/conf"; echo '{"mapping": {".ls": "bin/list"}}' > "$D/conf/m.json"
echo '{"meta": "conf/m.json"}' > "$D/.aosm"; want "$(aos ls "$D" 2>&1)" mapped "meta as a string"
echo '{"meta": {".": "conf/m.json"}}' > "$D/.aosm"; want "$(aos ls "$D" 2>&1)" mapped "meta as an object with ."
echo "{\"meta\": \"$D/conf/m.json\"}" > "$D/.aosm"; want "$(aos ls "$D" 2>&1)" mapped "meta, absolute"
mkdir "$tmp/hh"; cp "$D/conf/m.json" "$tmp/hh/m.json"
echo '{"meta": "$AOS_HOME/m.json"}' > "$D/.aosm"; want "$(AOS_HOME=$tmp/hh aos ls "$D" 2>&1)" mapped 'meta starting with $AOS_HOME/'
for bad in '""' '5' 'null' '{".": ""}' '{".": 3}'; do
  echo "{\"meta\": $bad}" > "$D/.aosm"; out=$(aos ls "$D" 2>&1)
  [ "$(printf '%s\n' "$out" | wc -l)" -eq 2 ] && printf '%s\n' "$out" | grep -qx dotls && printf '%s\n' "$out" | grep -v '^dotls$' | grep -q '[A-Za-z]' \
    || fail "meta $bad: expected one English line and the .ls run, got '$out'"
done
exit 0
