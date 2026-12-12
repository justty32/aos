#!/bin/bash
# test.sh: checks proto9/tool/speccheck on small fake spec folders made in a scratch folder (each category right and wrong, the options), then runs it once on the real proto9/spec/aos and checks only that it finishes and prints in the right format (the real folder is being reworked, so the number of problems is not checked). Read-only everywhere; starts no kernel, no agent, no model. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL".
# usage: proto9/tool/speccheck/test.sh [SPEC [SCRATCH]] > out.txt 2>&1
#   SPEC    the real spec folder for the last section (read only); default: proto9/spec/aos next to this tool
#   SCRATCH where to make test-<time>-XXXX/ (left in place); default: ~/.aos/scratch/speccheck-1212
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }
# no nocli.sh guard: this test runs no model CLI at all
[ -n "${SPECCHECK_TEST_CAPPED:-}" ] || SPECCHECK_TEST_CAPPED=1 exec timeout -k 10 300 "$H0" "$@"
for v in $(env | grep -o '^AOS9\?_[A-Za-z0-9_]*'); do unset "$v"; done
unset CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_CODE_SESSION_ID CLAUDE_CODE_BRIDGE_SESSION_ID CLAUDE_CODE_CHILD_SESSION CLAUDE_PID CLAUDECODE      # a live Claude Code session's own names (its inbox socket; experiments/agent-1207/tests/nocli.sh NOCLI_SESSION_ENV): never carried into a test
export PYTHONDONTWRITEBYTECODE=1
umask 022
if [ $# -gt 2 ]; then echo "usage: test.sh [SPEC [SCRATCH]]"; exit 2; fi
PACK=$(cd "$(dirname "$(realpath "$0")")" && pwd)
SPEC=$(cd "${1:-$PACK/../../spec/aos}" 2>/dev/null && pwd) || { echo "error: test.sh: no folder ${1:-$PACK/../../spec/aos}"; exit 2; }
SCR=${2:-$HOME/.aos/scratch/speccheck-1212}
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/test-$(date +%Y%m%d-%H%M%S)-XXXX") && W=$(cd "$W" && pwd) || exit 2
echo "scratch: $W"
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
TP=$W/tool
cp -R "$PACK" "$TP" && rm -rf "$TP/__pycache__" || { echo "error: test.sh: cannot copy $PACK"; exit 2; }
NAMES=$W/names.tsv
# sc DIR ARGS...: run the copy on the fake DIR (spec folder DIR/proto9/spec/aos, scan folder DIR/proto9); sets OUT (stdout and stderr) and RC
sc() { local d=$1; shift; OUT=$("$TP/speccheck" --root "$d/proto9/spec/aos" --names "$NAMES" --allow-dup "$W/allow-none.tsv" "$@" 2>&1); RC=$?; }
want() { if [ "$RC" = "$2" ] && printf '%s\n' "$OUT" | grep -Eq -- "$3"; then ok "$1"; else no "$1" "rc=$RC: $(printf '%s' "$OUT" | grep -v '^summary' | head -4)"; fi; }
lacks() { if printf '%s\n' "$OUT" | grep -Eq -- "$2"; then no "$1" "$(printf '%s\n' "$OUT" | grep -E -- "$2" | head -2)"; else ok "$1"; fi; }
sums() { find "$1" -type f -printf '%P\n' | LC_ALL=C sort | while read -r f; do printf '%s %s\n' "$(md5sum < "$1/$f")" "$f"; done; }
LINE='^(error|warning) [a-z]+\.[a-z-]+ [^ ]+:[0-9]+ .+$|^more [a-z]+\.[a-z-]+: [0-9]+ more not shown \(--all prints them\)$|^summary [a-z]+: [0-9]+ errors, [0-9]+ warnings.*$|^TOTAL: [0-9]+ errors, [0-9]+ warnings$'
printf '' > "$W/allow-none.tsv"
printf 'alias\talpha main\talpha\nold\tcall\talpha\talpha, same rule numbers\n' > "$NAMES"

# good D: a small spec folder with nothing wrong -- alpha (rules 1-3, 2 removed), beta in two parts (1-2, 3-4),
# the extension ext/gamma, the removed spec gone, README tables (and a tag table of old versions), maps, a history file,
# and a scan folder whose code cites rules the right way (and, where it is not read, the wrong way)
good() {
  local S=$1/proto9/spec/aos
  mkdir -p "$S/beta" "$S/ext" "$S/map/history" "$1/proto9/code" "$1/proto9/archive" "$1/proto9/user-advice" "$1/proto9/scratch-x"
  cat > "$S/README.md" <<'EOF'
Fake spec folder for the speccheck test.

## 檔案一覽

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [alpha.md](alpha.md) | alpha | 0.2.0 | beta ≥ 0.1.0（因為第1條） |
| [beta.md](beta.md) | beta | 0.1.0 | 不需要別人 |

| 檔 | 系列 | 最後一版 | 拿掉 |
|---|---|---|---|
| [gone.md](gone.md) | 舊東西 | 0.3.0 | 12-01 |

| 檔 | 擴充 | 版號 | 需要 |
|---|---|---|---|
| [ext/gamma.md](ext/gamma.md) | gamma | 0.1.0 | alpha ≥ 0.2.0 |

## tag

| tag | 日期 | 那時各檔的版號 | 說明 |
|---|---|---|---|
| `spec-1201` | 12-01 | alpha 0.1.0、beta 0.0.9 | old versions here are history |

See [the rules of alpha](alpha.md#規則) and [beta's first part](beta/01-一.md).
EOF
  cat > "$S/alpha.md" <<'EOF'
這份是 alpha 的現在全文。

aos alpha 0.2.0（需要 beta ≥ 0.1.0；領域爲alpha）：

## 規則

    1.第一條，照beta 第3條。
        子句不編號。
    2.（已拿掉；搬去beta）
    3.第三條。

```
    7.code in a fence is no rule
```
EOF
  cat > "$S/beta.md" <<'EOF'
這份是 beta 的入口。

aos beta 0.1.0：

## 分件

| 分件 | 條號 |
|---|---|
| [01-一](beta/01-一.md) | 1～2 |
| [02-二](beta/02-二.md) | 3～4 |
EOF
  printf 'aos beta 第1～2條（一）。\n← [入口](../beta.md)\n\n    1.b one.\n    2.b two.\n' > "$S/beta/01-一.md"
  printf 'aos beta 第3～4條（二）。\n← [入口](../beta.md)\n\n    3.b three.\n    4.b four.\n' > "$S/beta/02-二.md"
  printf '這份是 gone：已拿掉。\n\naos 舊東西（已拿掉；最後一版是 0.3.0）：\n    沒有條文。\n' > "$S/gone.md"
  printf 'Fake extensions.\n\n| 檔 | 擴充 | 版號 | 需要 |\n|---|---|---|---|\n| [gamma.md](gamma.md) | gamma | 0.1.0 | alpha ≥ 0.2.0 |\n' > "$S/ext/README.md"
  printf '這份是 gamma。\n\naos alpha 擴充 gamma 0.1.0（需要 alpha ≥ 0.2.0；不換主線的句子）：\n        1.g one.\n        2.g two.\n' > "$S/ext/gamma.md"
  printf '這份是 [alpha.md](../alpha.md) 的出處。\n\n## 現行版本\n\n看 [alpha.md](../alpha.md) 的檔頭。\n\n## 每條的出處\n\n| 條 | 出處 |\n|---|---|\n| 第1條（照beta 第3條） | 第 1 段 |\n| 第3條 | 第 2 段 |\n\n## 歷史\n\n[history](history/alpha.md)\n' > "$S/map/alpha.md"
  printf '這份是 beta 的出處。\n\n## 每條的出處\n\n| 條 | 出處 |\n|---|---|\n| 第1～4條 | 第 3 段 |\n' > "$S/map/beta.md"
  printf '這份是 gamma 的出處。\n\n## 每條的出處\n\n| 條 | 出處 |\n|---|---|\n| 第1、2條 | 第 4 段 |\n' > "$S/map/ext-gamma.md"
  printf '凍結：12-12 從 map/alpha.md 搬來，不再更新。\n\n## 對照表（v0.1.0 起）\n\n| UA 版・條 | 新 |\n|---|---|\n| v0.1.0 第1條 | 第1條；那時 alpha 0.1.0 |\n' > "$S/map/history/alpha.md"
  printf 'Map folder.\n' > "$S/map/README.md"
  printf '# alpha rule 1 and alpha rules 1-3 (2 inside a range is fine), beta 第3、4條, gamma rule 2\n# alpha 0.2.0 rule 3, alpha v0.1.0 第9條 (a UA version: not ours)\n# alpha rule 1, 0 (one rule: the 0 is not part of it)\n' > "$1/proto9/code/ok.py"
  for f in archive/a.md user-advice/u.md scratch-x/s.md code/out.txt code/run-out.txt; do echo "alpha rule 99 and alpha 第2條" > "$1/proto9/$f"; done
}

echo "# 1. the right folder: nothing to say, and nothing written"
good "$W/good"
B=$(sums "$W/good")
sc "$W/good"; want "1.1 a fake folder with nothing wrong: rc 0, 0 errors, 0 warnings" 0 '^TOTAL: 0 errors, 0 warnings$'
c=$(printf '%s\n' "$OUT" | grep -c '^summary '); [ "$c" = 6 ] && ok "1.2 one summary line for each of the six categories" || no "1.2 six summary lines" "$c"
want "1.3 citations: the summary says how much it read (code/ok.py and the specs, not archive/, user-advice/, scratch*, out.txt)" 0 '^summary citations: 0 errors, 0 warnings; [0-9]+ citations in [0-9]+ files read$'
bad=$(printf '%s\n' "$OUT" | grep -Ev -- "$LINE" | head -2); [ -z "$bad" ] && ok "1.4 every line is in the format (SEVERITY CODE FILE:LINE MESSAGE, summary, TOTAL)" || no "1.4 format" "$bad"
[ "$B" = "$(sums "$W/good")" ] && ok "1.5 nothing in the folder changed (read only)" || no "1.5 the folder changed"
[ -z "$(find "$TP" -name __pycache__)" ] && ok "1.6 no __pycache__ left in the tool" || no "1.6 __pycache__ in the tool"

# mk NAME: a copy of the good folder to break; sets S (its spec folder) and D (the folder)
mk() { D=$W/$1; good "$D"; S=$D/proto9/spec/aos; }

echo; echo "# 2. versions"
mk v1; sed -i 's/| \[alpha.md\](alpha.md) | alpha | 0.2.0 |/| [alpha.md](alpha.md) | alpha | 0.1.9 |/' "$S/README.md"; sc "$D"
want "2.1 README table says 0.1.9, header 0.2.0: error versions.table" 1 '^error versions\.table spec/aos/README\.md:[0-9]+ alpha: table says 0\.1\.9, header \(alpha\.md:3\) says 0\.2\.0$'
mk v2; sed -i 's/| \[gamma.md\](gamma.md) | gamma | 0.1.0 | alpha ≥ 0.2.0 |/| [gamma.md](gamma.md) | gamma | 0.1.0 | alpha ≥ 0.1.0 |/' "$S/ext/README.md"; sc "$D"
want "2.2 ext/README needs alpha ≥ 0.1.0, header ≥ 0.2.0: error versions.table-needs" 1 '^error versions\.table-needs spec/aos/ext/README\.md:[0-9]+ ext/gamma: 需要 differs from the header .*alpha: table ≥ 0\.1\.0, header ≥ 0\.2\.0'
mk v3; sed -i 's/| 舊東西 | 0.3.0 |/| 舊東西 | 0.2.0 |/' "$S/README.md"; sc "$D"
want "2.3 the removed table's 最後一版 differs from the removed header: error versions.table" 1 '^error versions\.table spec/aos/README\.md:[0-9]+ gone: table says 0\.2\.0, header \(gone\.md:3\) says 0\.3\.0$'
mk v4; printf '\n目前是 alpha 0.1.0。\n' >> "$S/map/beta.md"; printf '\n那時 beta 0.0.1。\n' >> "$S/map/history/alpha.md"; sc "$D"
want "2.4 a map copies an old version of alpha: error versions.stale-copy" 1 '^error versions\.stale-copy spec/aos/map/beta\.md:[0-9]+ .alpha 0\.1\.0.: alpha is 0\.2\.0 now'
lacks "2.5 ... the same in map/history/ (frozen) is not read" 'history/alpha\.md'
mk v5; printf '\n現在 beta 0.1.0。alpha 0.1.0 起才有第3條。承襲自alpha 0.1.0。\n' >> "$S/map/beta.md"; sc "$D"
want "2.6 a map copying the current version is only a warning (map.copies-version); history words (起, 承襲自) are no copy" 0 '^warning map\.copies-version spec/aos/map/beta\.md:[0-9]+ .beta 0\.1\.0. copies the version of beta'
lacks "2.7 ... no versions.stale-copy for 'alpha 0.1.0 起' or '承襲自alpha 0.1.0'" 'stale-copy'
mk v6; printf '這份沒有檔頭。\n\n    1.x\n' > "$S/delta.md"; sc "$D"
want "2.8 a spec without a header line: error versions.no-header" 1 '^error versions\.no-header spec/aos/delta\.md:1 delta: no header line'
want "2.9 ... and a spec in no README table: warning versions.not-in-table" 1 '^warning versions\.not-in-table spec/aos/README\.md:1 delta'
mk v7; sed -i 's/(alpha.md) | alpha/(alpha-x.md) | alpha/' "$S/README.md"; sc "$D"
want "2.10 a table row linking no spec file: error versions.table-unknown" 1 '^error versions\.table-unknown spec/aos/README\.md:[0-9]+ row links alpha-x\.md'
sc "$W/good" --only versions; lacks "2.11 the tag table's old versions (alpha 0.1.0, beta 0.0.9) are not copies" 'spec-1201|0\.0\.9'

echo; echo "# 3. needs"
mk n1; sed -i 's/aos alpha 0.2.0（需要 beta ≥ 0.1.0/aos alpha 0.2.0（需要 beta ≥ 0.2.0、zeta ≥ 1.0.0、舊東西 ≥ 0.1.0/' "$S/alpha.md"; sc "$D" --only needs
want "3.1 alpha needs beta ≥ 0.2.0, beta is 0.1.0: error needs.unmet" 1 '^error needs\.unmet spec/aos/alpha\.md:3 alpha needs beta ≥ 0\.2\.0, but beta is 0\.1\.0'
want "3.2 needs a spec that is not there: error needs.unknown" 1 "^error needs\.unknown spec/aos/alpha\.md:3 alpha needs 'zeta' ≥ 1\.0\.0"
want "3.3 needs a removed spec: error needs.removed" 1 '^error needs\.removed spec/aos/alpha\.md:3 alpha needs gone ≥ 0\.1\.0, which is removed'
mk n2; sed -i 's/^aos beta 0.1.0：/aos beta 0.1.0（需要 alpha ≥ 0.1.0、擴充 gamma ≥ 0.1.0）：/' "$S/beta.md"; sc "$D" --only needs
want "3.4 alpha and beta need each other: warning needs.cycle, rc 0" 0 '^warning needs\.cycle spec/aos/alpha\.md:3 needs go round: alpha -> beta -> alpha$'
want "3.5 ... and the longer round through the extension too" 0 'needs go round: alpha -> beta -> ext/gamma -> alpha$'
mk n3; sed -i 's/^aos beta 0.1.0：/aos beta 0.1.0（領域爲beta；擴充 gamma、alpha main 各 ≥ 0.1.0）：/' "$S/beta.md"; sc "$D" --only needs
want "3.6 '擴充 a、b 各 ≥ x' is read (and an alias from names.tsv): the cycle shows" 0 'needs go round: alpha -> beta -> alpha$'

echo; echo "# 4. numbering"
mk u1; sed -i 's/^    3\.第三條。/    4.第三條。/' "$S/alpha.md"; sc "$D" --only numbering
want "4.1 alpha jumps 2 -> 4: error numbering.gap for 3" 1 '^error numbering\.gap spec/aos/alpha\.md:[0-9]+ alpha: no rule 3, and it is not listed as removed'
mk u2; sed -i 's/^    2\.（已拿掉；搬去beta）//' "$S/alpha.md"; printf '\n## 已拿掉的條\n\n- 第2條：搬去 beta。\n' >> "$S/alpha.md"; sc "$D" --only numbering
want "4.2 rule 2 listed under 已拿掉的條 instead of in place: no gap" 0 '^TOTAL: 0 errors, 0 warnings$'
mk u3; printf '    3.again.\n' >> "$S/beta/02-二.md"; sc "$D" --only numbering
want "4.3 rule 3 twice: error numbering.dup" 1 '^error numbering\.dup spec/aos/beta/02-二\.md:6 beta: rule 3 again \(first at beta/02-二\.md:4\)$'
want "4.4 ... and 3 after 4 is no order error on top of it" 1 '^summary numbering: 1 errors'
printf 'beta/02-二.md\t3\ttest: allowed on purpose\n' > "$W/allow3.tsv"
OUT=$("$TP/speccheck" --root "$S" --names "$NAMES" --allow-dup "$W/allow3.tsv" --only numbering 2>&1); RC=$?
want "4.5 the same number listed in an allow-dup file (with a reason): no error" 0 '^TOTAL: 0 errors, 0 warnings$'
sc "$W/good" --only numbering --allow-dup "$W/allow3.tsv"
want "4.6 an allow-dup line that matches nothing: warning numbering.allow-unused" 0 '^warning numbering\.allow-unused spec/aos/beta/02-二\.md:0 .*test: allowed on purpose'
mk u4; printf '        1.back to one.\n' >> "$S/ext/gamma.md"; printf '    5.five.\n    6.six.\n' > "$S/beta/03-三.md"; sed -i 's/^    3\.b three\./    6.b three./' "$S/beta/02-二.md"; sc "$D" --only numbering
want "4.7 rule 6 then 4: error numbering.order" 1 '^error numbering\.order spec/aos/beta/02-二\.md:[0-9]+ beta: rule 4 comes after rule 6$'
want "4.8 a part whose first line says 第3～4條 but holds 6 and 4: error numbering.part-range" 1 '^error numbering\.part-range spec/aos/beta/02-二\.md:1 the first line says rules 3-4, the file holds 4,6$'
want "4.9 an extension (rules at 8 spaces) numbering 1 again: error numbering.dup" 1 '^error numbering\.dup spec/aos/ext/gamma\.md:[0-9]+ ext/gamma: rule 1 again'
mk u5; printf '這份是 r。\n\naos rho 0.1.0：\n\n規則1：一。\n規則2：二。\n規則4：四。\n' > "$S/rho.md"; sc "$D" --only numbering --rule-re '^(?P<indent> *)規則(?P<n>[0-9]+)：'
want "4.10 --rule-re with another rule style: the gap in rho is found" 1 '^error numbering\.gap spec/aos/rho\.md:7 rho: no rule 3'
printf 'unit\tbeta/01-一.md\tbeta-1\nunit\tbeta/02-二.md\tbeta-2\nalias\tbeta one\tbeta-1\n' > "$W/units.tsv"
mk u6; sed -i 's/^    3\.b three\./    1.b three./; s/^    4\.b four\./    2.b four./; s/第3～4條/第1～2條/' "$S/beta/02-二.md"
OUT=$("$TP/speccheck" --root "$S" --names "$W/units.tsv" --allow-dup "$W/allow-none.tsv" --only numbering 2>&1); RC=$?
want "4.11 parts numbered each on its own (unit lines in names.tsv): 1-2 and 1-2 is fine" 0 '^TOTAL: 0 errors, 0 warnings$'

echo; echo "# 5. map (warnings; --strict makes them errors)"
mk m1; sed -i 's/^| 第3條 | 第 2 段 |$/&\n| 第9條 | 第 5 段 |\n| 第2條 | 第 6 段 |/' "$S/map/alpha.md"; sc "$D" --only map
want "5.1 a key 第9條 that alpha does not have: warning map.bad-key, rc 0" 0 "^warning map\.bad-key spec/aos/map/alpha\.md:[0-9]+ key '第9條': alpha has no rule 9$"
want "5.2 a key 第2條 that is removed: warning map.removed-key" 0 "^warning map\.removed-key spec/aos/map/alpha\.md:[0-9]+ key '第2條': rule 2 of alpha is removed"
lacks "5.3 ... '照beta 第3條' in a key cell cites beta, it is no key of alpha" "key '第3條'"
sc "$D" --only map --strict; want "5.4 --strict: the same is an error, rc 1" 1 '^error map\.bad-key '
mk m2; printf '\n## 對照表（v0.1.0 起）\n\n| UA 版・條 | 新 |\n|---|---|\n| v0.1.0 第1條 | 第1條 |\n' >> "$S/map/beta.md"; printf 'no frozen word here\n' > "$S/map/history/beta.md"; sc "$D" --only map
want "5.5 a heading laid out by an old version: warning map.old-axis" 0 "^warning map\.old-axis spec/aos/map/beta\.md:[0-9]+ heading '## 對照表（v0\.1\.0 起）'"
want "5.6 a table keyed by 'UA 版・條': warning map.old-axis" 0 "^warning map\.old-axis spec/aos/map/beta\.md:[0-9]+ table keyed by 'UA 版・條'"
want "5.7 a map/history/ file without 凍結 at the top: warning map.history-not-frozen" 0 '^warning map\.history-not-frozen spec/aos/map/history/beta\.md:1 '
mk m3; sed -i 's/## 每條的出處/## 出處表/' "$S/map/ext-gamma.md"; printf 'x\n' > "$S/map/zzz.md"; mkdir -p "$S/map/beta"; printf 'more of beta\n' > "$S/map/beta/01-對照表-v0.1.0.md"; sc "$D" --only map
want "5.8 no 每條的出處 section: warning map.no-source-section" 0 "^warning map\.no-source-section spec/aos/map/ext-gamma\.md:1 no '## 每條的出處' section for ext/gamma$"
want "5.9 a map file for no spec: warning map.orphan" 0 '^warning map\.orphan spec/aos/map/zzz\.md:1 '
want "5.10 a map file named by a version: warning map.old-axis" 0 '^warning map\.old-axis spec/aos/map/beta/01-對照表-v0\.1\.0\.md:1 the file name carries a version'

echo; echo "# 6. links"
mk l1; printf '\nSee [none](nothere.md), [bad anchor](alpha.md#沒有這節), [self](#檔案一覽), [dir](beta/), [web](https://example.com/x.md), `[code](nope.md)`.\n\n```\n[fenced](nope2.md)\n```\n' >> "$S/README.md"; sc "$D" --only links
want "6.1 a link to a file that is not there: error links.missing-file" 1 "^error links\.missing-file spec/aos/README\.md:[0-9]+ link 'nothere\.md': nothere\.md is not there$"
want "6.2 a link to a heading that is not there: error links.missing-anchor" 1 "^error links\.missing-anchor spec/aos/README\.md:[0-9]+ link 'alpha\.md#沒有這節': no heading or anchor #沒有這節 in alpha\.md$"
want "6.3 only those two (self anchor, folder, URL, code span and fence are fine)" 1 '^summary links: 2 errors, 0 warnings '
sc "$W/good" --only links; want "6.4 the good folder's anchor link alpha.md#規則 and part link are fine" 0 '^summary links: 0 errors, 0 warnings$'

echo; echo "# 7. citations"
mk c1; printf '# alpha rule 9; alpha 第2條; alpha rules 2-3\n# alpha 0.1.0 rule 1; call rule 3; 舊東西第1條; agent舊第3條\n# beta 第 5 條 and gamma rules 1, 3\n' > "$D/proto9/code/bad.sh"; sc "$D" --only citations
want "7.1 'alpha rule 9': error citations.missing" 1 "^error citations\.missing code/bad\.sh:1 'alpha rule 9': alpha has no rule 9$"
want "7.2 'alpha 第2條': error citations.removed" 1 "^error citations\.removed code/bad\.sh:1 'alpha 第2條': rule 2 of alpha is removed$"
want "7.3 'alpha rules 2-3' names 2 itself: error citations.removed" 1 "^error citations\.removed code/bad\.sh:1 'alpha rules 2-3': rule 2 of alpha is removed$"
want "7.4 'alpha 0.1.0 rule 1': warning citations.old-version" 1 "^warning citations\.old-version code/bad\.sh:2 'alpha 0\.1\.0 rule 1': alpha is 0\.2\.0 now$"
want "7.5 'call rule 3' (an old name in names.tsv): warning citations.old-name, with what it is called now" 1 "^warning citations\.old-name code/bad\.sh:2 'call rule 3': 'call' is an old name; now alpha, same rule numbers$"
want "7.6 a rule of a removed spec: error citations.removed-spec" 1 "^error citations\.removed-spec code/bad\.sh:2 '舊東西第1條': gone is removed"
want "7.7 pre-split numbering 'agent舊第3條': warning citations.legacy-number" 1 "^warning citations\.legacy-number code/bad\.sh:2 "
want "7.8 '第 5 條' with blanks: beta has no rule 5" 1 "^error citations\.missing code/bad\.sh:3 'beta 第 5 條': beta has no rule 5$"
want "7.9 a list 'gamma rules 1, 3': 3 is missing" 1 "^error citations\.missing code/bad\.sh:3 'gamma rules 1, 3': ext/gamma has no rule 3$"
lacks "7.10 nothing from archive/, user-advice/, scratch*, out.txt (they cite alpha rule 99)" 'rule 99|archive/|user-advice/|scratch-x/|out\.txt'
lacks "7.11 nothing from code/ok.py (range over a removed rule, UA version v0.1.0, 'rule 1, 0')" 'ok\.py'
printf '\n照 alpha 第9條。\n' >> "$S/map/beta.md"; sc "$D" --only citations
want "7.12 the same problem inside map/ (which records history) is a warning" 1 "^warning citations\.missing spec/aos/map/beta\.md:[0-9]+ 'alpha 第9條'"
sc "$D" --only citations --exclude 'code/*'; lacks "7.13 --exclude GLOB leaves files out of the scan" 'code/bad\.sh'
mk c2; for i in $(seq 1 25); do echo "# alpha rule $((i + 10))"; done > "$D/proto9/code/many.py"; sc "$D" --only citations
c=$(printf '%s\n' "$OUT" | grep -c '^error citations\.missing'); [ "$c" = 20 ] && ok "7.14 by default at most 20 lines per citation code" || no "7.14 20 lines" "$c"
want "7.15 ... then a line saying how many more" 1 '^more citations\.missing: 5 more not shown \(--all prints them\)$'
want "7.16 ... the summary still counts all 25" 1 '^summary citations: 25 errors'
sc "$D" --only citations --all; c=$(printf '%s\n' "$OUT" | grep -c '^error citations\.missing'); [ "$c" = 25 ] && ok "7.17 --all prints all 25" || no "7.17 --all" "$c"
mk c3; printf '# beta 第1條, beta one 第2條, beta one 第3條\n' > "$D/proto9/code/u.py"
OUT=$("$TP/speccheck" --root "$S" --names "$W/units.tsv" --allow-dup "$W/allow-none.tsv" --only citations 2>&1); RC=$?
want "7.18 a spec numbered per part, cited without the part: warning citations.ambiguous" 1 "^warning citations\.ambiguous code/u\.py:1 'beta 第1條': beta numbers each part on its own"
want "7.19 ... cited by the part's alias: checked against that part (beta one has no rule 3)" 1 "^error citations\.missing code/u\.py:1 'beta one 第3條': beta-1 has no rule 3$"

echo; echo "# 8. options and output"
sc "$D" --only numbering,links; c=$(printf '%s\n' "$OUT" | grep -c '^summary '); [ "$c" = 2 ] && ok "8.1 --only numbering,links runs just those two" || no "8.1 --only" "$c"
mk o1; printf '# alpha rule 9\n' > "$D/proto9/code/x.py"; sc "$D" --warn citations
want "8.2 --warn citations: the error becomes a warning, rc 0" 0 '^warning citations\.missing code/x\.py:1 '
sc "$D" --warn citations.missing; want "8.3 --warn takes an exact code too" 0 '^warning citations\.missing '
sc "$D" --json; JS=$OUT; RC0=$RC
J=$(printf '%s' "$JS" | python3 -c 'import json,sys; d=json.load(sys.stdin); i=d["issues"][0]; print(d["errors"], d["warnings"], sorted(i), sorted(d["counts"]), "citations" in d["notes"])' 2>&1)
[ "$RC0" = 1 ] && [ "$J" = "1 0 ['category', 'code', 'file', 'line', 'message', 'severity'] ['citations', 'links', 'map', 'needs', 'numbering', 'versions'] True" ] && ok "8.4 --json: errors, warnings, counts per category, notes, issues with six fields; rc 1" || no "8.4 --json" "rc=$RC0 $J"
sc "$D" --only nonsense; want "8.5 an unknown category: rc 2" 2 'unknown category'
OUT=$("$TP/speccheck" --root "$W/no-such" 2>&1); RC=$?; want "8.6 a root that is not there: rc 2, RootMissing" 2 'RootMissing'
OUT=$("$TP/speccheck" 2>&1); RC=$?; want "8.7 no --root from a copy outside the repo: proto9/spec/aos next to it is not there, rc 2" 2 'RootMissing'
printf 'alias\tx\tno-such-spec\n' > "$W/badnames.tsv"
OUT=$("$TP/speccheck" --root "$W/good/proto9/spec/aos" --names "$W/badnames.tsv" --only links 2>&1); RC=$?
want "8.8 a names.tsv line pointing at no spec: a warning on stderr, the run goes on" 0 "^speccheck: warning: badnames\.tsv:1 alias 'x' points at 'no-such-spec'"
OUT=$("$TP/speccheck" --help 2>&1); RC=$?; want "8.9 --help lists the categories" 0 'citations +.<spec> rule N'

echo; echo "# 9. the real spec folder ($SPEC; read only; the number of problems is not checked)"
T0=$(date +%s)
OUT=$("$TP/speccheck" --root "$SPEC" 2>"$W/real.err"); RC=$?
printf '%s\n' "$OUT" > "$W/real.txt"
{ [ "$RC" = 0 ] || [ "$RC" = 1 ]; } && ok "9.1 it finishes, rc 0 or 1 (rc $RC, $(( $(date +%s) - T0 )) s)" || no "9.1 rc" "$RC $(head -3 "$W/real.err")"
bad=$(grep -Ev -- "$LINE" "$W/real.txt" | head -2); [ -z "$bad" ] && ok "9.2 every line is in the format" || no "9.2 format" "$bad"
c=$(grep -c '^summary ' "$W/real.txt"); [ "$c" = 6 ] && ok "9.3 six summary lines" || no "9.3 summaries" "$c"
tail -1 "$W/real.txt" | grep -Eq '^TOTAL: [0-9]+ errors, [0-9]+ warnings$' && ok "9.4 the last line is TOTAL" || no "9.4 TOTAL" "$(tail -1 "$W/real.txt")"
[ ! -s "$W/real.err" ] && ok "9.5 nothing on stderr (names.tsv and allow-dup.tsv fit the real folder)" || no "9.5 stderr" "$(head -2 "$W/real.err")"
OUT=$("$TP/speccheck" --root "$SPEC" --json 2>&1); RC=$?
printf '%s' "$OUT" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert set(d)>={"root","scan","errors","warnings","counts","issues"}' 2>/dev/null && ok "9.6 --json is JSON with the keys" || no "9.6 --json"
grep '^summary\|^TOTAL' "$W/real.txt" | sed 's/^/  real: /'

echo
echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
