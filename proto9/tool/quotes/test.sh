#!/bin/bash
# test.sh: checks proto9/tool/quotes (the quotes command and the quotes_get, quotes_find, quotes_append tool folders) on copies in a scratch folder -- a copy of the real quotes and a small fake set -- never on the real files; starts no kernel, no agent, no model. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL".
# usage: proto9/tool/quotes/test.sh [SPEC [SCRATCH]] > out.txt 2>&1
#   SPEC    the folder holding the real aos-原話.md and aos-原話/ to copy (read only); default: proto9/spec next to this pack
#   SCRATCH where to make test-<time>-XXXX/ (left in place); default: ~/.aos/scratch/alt-quotes-1212
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }
# no nocli.sh guard: this test runs no model CLI at all, and the guard refuses on a machine where a CLI shares /usr/bin with bash
[ -n "${QUOTES_TEST_CAPPED:-}" ] || QUOTES_TEST_CAPPED=1 exec timeout -k 10 300 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
unset CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_CODE_SESSION_ID CLAUDE_CODE_BRIDGE_SESSION_ID CLAUDE_CODE_CHILD_SESSION CLAUDE_PID CLAUDECODE      # a live Claude Code session's own names (its inbox socket; experiments/agent-1207/tests/nocli.sh NOCLI_SESSION_ENV): never carried into a test
unset QUOTES_ROOT
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
umask 022
if [ $# -gt 2 ]; then echo "usage: test.sh [SPEC [SCRATCH]]"; exit 2; fi
PACK=$(cd "$(dirname "$(realpath "$0")")" && pwd)
SPEC=$(cd "${1:-$PACK/../../spec}" 2>/dev/null && pwd) || { echo "error: test.sh: no folder ${1:-$PACK/../../spec}"; exit 2; }
[ -f "$SPEC/aos-原話.md" ] && [ -d "$SPEC/aos-原話" ] || { echo "error: test.sh: $SPEC has no aos-原話.md and aos-原話/"; exit 2; }
SCR=${2:-$HOME/.aos/scratch/alt-quotes-1212}
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/test-$(date +%Y%m%d-%H%M%S)-XXXX") && W=$(cd "$W" && pwd) || exit 2
echo "scratch: $W"
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
# q ROOT ARGS...: run the copy's quotes on ROOT; sets OUT (stdout and stderr) and RC
q() { local r=$1; shift; OUT=$("$TP/quotes" --root "$r" "$@" 2>&1); RC=$?; }
# qi ROOT JSON ARGS...: the same with JSON on stdin
qi() { local r=$1 j=$2; shift 2; OUT=$(printf '%s' "$j" | "$TP/quotes" --root "$r" "$@" 2>&1); RC=$?; }
# t ROOT TOOL JSON: run a tool folder of the copy with QUOTES_ROOT=ROOT; sets OUT and RC
t() { OUT=$(cd "$W" && printf '%s' "$3" | QUOTES_ROOT=$1 "$TP/$2/.exec" 2>/dev/null); RC=$?; }
want() { if [ "$RC" = "$2" ] && printf '%s\n' "$OUT" | grep -Eq -- "$3"; then ok "$1"; else no "$1" "rc=$RC: $(printf '%s' "$OUT" | head -3)"; fi; }
sums() { find "$1" -type f -printf '%P\n' | LC_ALL=C sort | while read -r f; do printf '%s %s\n' "$(md5sum < "$1/$f")" "$f"; done; }
P=aos-原話

# fake DIR: a small set of quotes -- two parts, segments 1-5, the second part still open
fake() {
  mkdir -p "$1/$P"
  cat > "$1/$P.md" <<'EOF'
Fake quotes entry for the quotes test.

## 原話

| 分件 | 段號 | 日期 |
|---|---|---|
| [第1段起](aos-原話/第1段起.md) | 1～3 | 12-01 |
| [第4段起](aos-原話/第4段起.md) | 4～（還在寫） | 12-02 |

## 先放著的

| 分件 | 項 |
|---|---|
| [先放著的-1](aos-原話/先放著的-1.md) | 第 1 項起 |
EOF
  cat > "$1/$P/第1段起.md" <<'EOF'
aos 規範原話檔的分件：第 1 段起。
← [aos-原話](../aos-原話.md)｜下一份 [第4段起](第4段起.md)

- 第 1 段（12-01 09:00，家機。他說：）「Alpha apple」
  - → reading one banana
- 第 2 段（12-01 09:05，家機。他說：）「beta Apple cherry」
  - → none
- 第 3 段（12-01 09:10，公司。頂層問（甲／乙）。他答：）「gamma」
  - → x
    - nested
EOF
  cat > "$1/$P/第4段起.md" <<'EOF'
aos 規範原話檔的分件：第 4 段起。
← [aos-原話](../aos-原話.md)｜上一份 [第1段起](第1段起.md)

- 第 4 段（12-02 10:00，家機。他說：）「delta apple」
  - → y
- 第 5 段（12-02 10:05，家機。他說：）「epsilon」
  - → banana
EOF
  printf 'not a quotes part\n' > "$1/$P/先放著的-1.md"
}

echo "# 1. copies"
TP=$W/pack
mkdir -p "$TP" && cp -R "$PACK/." "$TP/" && rm -rf "$TP/__pycache__" && ok "1.1 the pack copied to the scratch folder" || no "1.1 copy the pack"
REAL=$W/real
mkdir -p "$REAL" && cp -R "$SPEC/$P.md" "$SPEC/$P" "$REAL/" && ok "1.2 the real quotes copied (read only from $SPEC)" || no "1.2 copy the real quotes"
F=$W/fake; fake "$F" && ok "1.3 a fake set made" || no "1.3 fake set"
OUT=$(cd "$W" && "$TP/quotes" ls 2>&1); RC=$?
want "1.4 the copy, with no --root and no QUOTES_ROOT, finds no quotes (cannot reach the real ones)" 1 '^quotes: error: RootMissing'
OUT=$(QUOTES_ROOT=$F "$TP/quotes" ls 2>&1); RC=$?
want "1.5 QUOTES_ROOT is used" 0 '^total: 5 segments in 2 parts, newest 5$'

echo; echo "# 2. get"
q "$F" get 2; want "2.1 get one segment" 0 '^- 第 2 段（12-01 09:05，家機。他說：）「beta Apple cherry」$'
[ "$OUT" = "$(sed -n 6,7p "$F/$P/第1段起.md")" ] && ok "2.2 ... exactly its two lines, nothing added" || no "2.2 exact text" "$OUT"
q "$F" get 1 4; [ "$RC" = 0 ] && [ "$(printf '%s\n' "$OUT" | grep -c '^- 第')" = 2 ] && printf '%s\n' "$OUT" | head -1 | grep -q '第 1 段' && ok "2.3 get two segments, in the order asked" || no "2.3 get 1 4" "$OUT"
q "$F" get 2-4; [ "$RC" = 0 ] && [ "$(printf '%s\n' "$OUT" | grep -c '^- 第')" = 3 ] && printf '%s\n' "$OUT" | grep -q '^    - nested$' && ok "2.4 get a range 2-4, nested lines kept" || no "2.4 get 2-4" "$OUT"
q "$F" get 4 99; [ "$RC" = 1 ] && printf '%s\n' "$OUT" | grep -q '^- 第 4 段' && printf '%s\n' "$OUT" | grep -q '^quotes: error: NotFound no segment 99 ' && ok "2.5 a missing number: the others printed, one error line, exit 1" || no "2.5 get 4 99" "rc=$RC $OUT"
q "$F" get x; want "2.6 not a number -> ArgumentsBad" 1 '^quotes: error: ArgumentsBad'
q "$F" get 3 -j; OUT=$(printf '%s' "$OUT" | python3 -c 'import json,sys; d=json.load(sys.stdin)[0]; print(d["n"], d["file"], d["line"], d["head"], d["quote"], "|".join(d["readings"]))')
[ "$OUT" = "3 第1段起.md 8 12-01 09:10，公司。頂層問（甲／乙）。他答： gamma → x|  - nested" ] && ok "2.7 -j: n, file, line, head (nested parentheses kept), quote, readings" || no "2.7 -j" "$OUT"
HEADS=$(grep -h '^- 第 [0-9]* 段' "$REAL/$P"/第*段起.md | grep -v '^- 第 [0-9]* 段補')   # 第 N 段補 is a supplement, not a segment (section 11)
NH=$(printf '%s\n' "$HEADS" | wc -l)
q "$REAL" ls; [ "$RC" = 0 ] && printf '%s\n' "$OUT" | tail -1 | grep -q "^total: $NH segments" && ok "2.8 real copy: ls counts $NH segments, as many as the heads grep finds" || no "2.8 ls total" "$(printf '%s' "$OUT" | tail -1) vs $NH"
SUM=$(printf '%s\n' "$OUT" | awk -F'\t' 'NF==4 {s+=$3} END {print s}')
[ "$SUM" = "$NH" ] && ok "2.9 ... and the per-part counts add up to it" || no "2.9 per-part counts" "$SUM vs $NH"
BAD=0; NS=$(printf '%s\n' "$HEADS" | sed 's/^- 第 \([0-9]*\) 段.*/\1/' | sort -nu)
for n in $NS; do
  G=$("$TP/quotes" --root "$REAL" get "$n" 2>&1 | head -1)
  printf '%s\n' "$HEADS" | grep -qxF -- "$G" || { BAD=$((BAD+1)); echo "  get $n gave: ${G:0:80}"; }
done
[ "$BAD" = 0 ] && ok "2.10 real copy: every segment number gets a segment whose head is one of the real heads ($(printf '%s\n' "$NS" | wc -l) numbers)" || no "2.10 every segment" "$BAD bad"
q "$REAL" get $NS; [ "$RC" = 0 ] && [ "$(printf '%s\n' "$OUT" | grep '^- 第 [0-9]* 段' | grep -vc '^- 第 [0-9]* 段補')" = "$(printf '%s\n' "$NS" | wc -l)" ] && ok "2.11 real copy: all numbers in one get, exit 0" || no "2.11 get all" "rc=$RC"

echo; echo "# 3. find"
q "$F" find apple; [ "$RC" = 0 ] && [ "$(printf '%s\n' "$OUT" | cut -f1 | tr '\n' ' ')" = "1 2 4 " ] && ok "3.1 one word, case not counted (apple, Apple)" || no "3.1 find apple" "$OUT"
want "3.2 ... the line: N TAB part:line TAB setting TAB quote" 0 '^2	第1段起.md:6	12-01 09:05，家機。他說：	beta Apple cherry$'
q "$F" find APPLE cherry; [ "$OUT" = "$(printf '2\t第1段起.md:6\t12-01 09:05，家機。他說：\tbeta Apple cherry')" ] && ok "3.3 several words: only segments holding all" || no "3.3 two words" "$OUT"
q "$F" find banana; [ "$RC" = 0 ] && [ -z "$OUT" ] && ok "3.4 without -a the lines under a segment are not searched" || no "3.4 banana" "$OUT"
q "$F" find -a banana; [ "$(printf '%s\n' "$OUT" | cut -f1 | tr '\n' ' ')" = "1 5 " ] && ok "3.5 -a searches them" || no "3.5 -a" "$OUT"
q "$F" find -a 家機 -n 2; [ "$(printf '%s\n' "$OUT" | cut -f1 | tr '\n' ' ')" = "1 2 [more] " ] && ok "3.6 -n 2: two lines, then [more]" || no "3.6 -n" "$OUT"
q "$F" find -a 公司 -n 1; [ "$OUT" = "$(printf '3\t第1段起.md:8\t12-01 09:10，公司。頂層問（甲／乙）。他答：\tgamma')" ] && ok "3.7 -n equal to the hits: no [more]" || no "3.7" "$OUT"
q "$REAL" find -n 300 他 ; L=$(printf '%s\n' "$OUT" | awk -F'\t' 'length($3) > 40 || length($4) > 60' | head -1)
[ -z "$L" ] && ok "3.8 real copy: setting cut to 40 characters, quote to 60" || no "3.8 cut" "$L"

echo; echo "# 4. ls and check"
q "$F" ls; [ "$OUT" = "$(printf '第1段起.md\t1-3\t3\t%s\n第4段起.md\t4-5\t2\t%s\ntotal: 5 segments in 2 parts, newest 5' "$(stat -c %s "$F/$P/第1段起.md")" "$(stat -c %s "$F/$P/第4段起.md")")" ] && ok "4.1 ls: name, span, count, bytes; total" || no "4.1 ls" "$OUT"
q "$F" check; want "4.2 check on a clean set: ok, exit 0" 0 '^ok: 5 segments, newest 5, 0 problems$'
C=$W/c-dup; fake "$C"; printf -- '- 第 2 段（x）「again」\n  - → z\n' >> "$C/$P/第4段起.md"
q "$C" check; want "4.3 check finds a duplicate" 1 '^dup: segment 2 at 第1段起.md:6 and 第4段起.md:8$'
want "4.4 ... and that it is out of order" 1 '^order: segment 2 at 第4段起.md:8 comes after 5'
C=$W/c-gap; fake "$C"; sed -i '/^- 第 5 段/,$d' "$C/$P/第4段起.md"; printf -- '- 第 7 段（x）「seven」\n  - → z\n' >> "$C/$P/第4段起.md"
q "$C" check; want "4.5 check finds a gap" 1 '^gap: no segment 5-6 \(between 4 at 第4段起.md:4 and 7 at 第4段起.md:6\)$'
C=$W/c-tab; fake "$C"; sed -i 's/| 1～3 |/| 1～2 |/' "$C/$P.md"
q "$C" check; want "4.6 check finds a table range that does not match" 1 '^table: aos-原話.md:7 says 第1段起.md ends at 2, it ends at 3$'
C=$W/c-tab2; fake "$C"; sed -i '/第4段起\.md) |/d' "$C/$P.md"; cp "$C/$P/第4段起.md" "$C/$P/第9段起.md"
q "$C" check; want "4.7 check finds a part not in the table" 1 '^table: 第4段起.md is not in the table'
want "4.8 ... and a part named after a number it does not start with" 1 '^name: 第9段起.md starts with segment 4, not 9$'
C=$W/c-nav; fake "$C"; sed -i '2s/｜下一份.*//' "$C/$P/第1段起.md"
q "$C" check; want "4.9 check finds a missing 下一份" 1 '^nav: 第1段起.md line 2 下一份 is missing, should be 第4段起.md$'
C=$W/c-big; fake "$C"; for i in $(seq 6 10); do printf -- '- 第 %d 段（x）「%s」\n  - → z\n' "$i" "$(head -c 3000 /dev/zero | tr '\0' a)" >> "$C/$P/第4段起.md"; done
q "$C" check; want "4.10 check finds segments written into a part already over 10240 bytes" 1 '^size: 第4段起.md is [0-9]+ bytes; segments 10 were written after'
q "$REAL" check; [ "$RC" = 0 ] || [ "$RC" = 1 ] && printf '%s\n' "$OUT" | tail -1 | grep -Eq "^(ok|bad): $NH segments" && ok "4.11 check runs on the real copy (rc=$RC; what it finds is the data's business)" || no "4.11 real check" "$(printf '%s' "$OUT" | tail -2)"
REALCHECK=$OUT
B=$(sums "$C"); q "$C" check; [ "$B" = "$(sums "$C")" ] && ok "4.12 check changes nothing" || no "4.12 check wrote"

echo; echo "# 5. append"
A=$W/a; fake "$A"
J='{"when": "12-03 11:00", "where": "家機，main/main 畫面", "context": "頂層剛報「甲」與（乙）兩案", "quote": "按照「推薦」，然後 \"quoted\" 也留著（括號）", "readings": ["→ **he chose 甲**", "  - nested reading", "（note）"]}'
qi "$A" "$J" append; want "5.1 append prints appended N PART" 0 '^appended 6 第4段起.md$'
EXP='- 第 6 段（12-03 11:00，家機，main/main 畫面。頂層剛報「甲」與（乙）兩案。他說：）「按照「推薦」，然後 "quoted" 也留著（括號）」
  - → **he chose 甲**
    - nested reading
  - （note）'
q "$A" get 6; [ "$OUT" = "$EXP" ] && ok "5.2 get gives back the segment as written, quotes and parentheses kept" || no "5.2 roundtrip" "$OUT"
q "$A" get 6 -j; R=$(printf '%s' "$OUT" | python3 -c 'import json,sys; d=json.load(sys.stdin)[0]; print(json.dumps([d["quote"], d["readings"]], ensure_ascii=False))')
[ "$R" = "$(printf '%s' "$J" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(json.dumps([d["quote"], d["readings"]], ensure_ascii=False))')" ] && ok "5.3 -j gives back the same quote and readings" || no "5.3 json roundtrip" "$R"
[ "$(tail -c 1 "$A/$P/第4段起.md" | od -An -c | tr -d ' ')" = '\n' ] && [ "$(grep -c '^$' "$A/$P/第4段起.md")" = 1 ] && ok "5.4 the part still ends in one newline, no blank line added" || no "5.4 file end"
qi "$A" '{"when": "12-03 11:05", "quote": "q7", "readings": ["→ r"]}' append; want "5.5 the next append gets 7" 0 '^appended 7 第4段起.md$'
q "$A" get 7; [ "$OUT" = "$(printf -- '- 第 7 段（12-03 11:05。他說：）「q7」\n  - → r')" ] && ok "5.6 ... no where, no context: （when。他說：）" || no "5.6" "$OUT"
qi "$A" '{"when": "12-03 11:06", "where": "公司", "context": "接第 7 段：", "quote": "q8", "readings": ["→ r"], "expect": 8}' append; want "5.7 expect equal to the next number: written" 0 '^appended 8 '
q "$A" get 8; [ "$OUT" = "$(printf -- '- 第 8 段（12-03 11:06，公司。接第 7 段：）「q8」\n  - → r')" ] && ok "5.8 ... a context ending in ： is taken as it is" || no "5.8" "$OUT"
B=$(sums "$A"); qi "$A" '{"when": "x", "quote": "q", "readings": ["→ r"], "expect": 8}' append
want "5.9 expect not the next number: refused, exit 1" 1 '^quotes: error: ExpectMismatch expected to write segment 8 but the next one is 9'
[ "$B" = "$(sums "$A")" ] && ok "5.10 ... nothing written" || no "5.10 refused append wrote"
qi "$A" '{"when": "x", "quote": "line one\nline two", "readings": ["→ r"]}' append; want "5.11 a line break in the quote: refused with the reason" 1 '^quotes: error: Multiline quote holds a line break'
qi "$A" '{"when": "x", "quote": "q", "readings": ["→ a\nb"]}' append; want "5.12 a line break in a reading: refused" 1 '^quotes: error: Multiline a reading'
qi "$A" '{"when": "x", "context": "only （ open", "quote": "q", "readings": ["→ r"]}' append; want "5.13 an unmatched parenthesis in the setting: refused" 1 '^quotes: error: ArgumentsBad .*parentheses'
qi "$A" '{"when": "x", "quote": "q", "readings": []}' append; want "5.14 no reading: refused" 1 '^quotes: error: ArgumentsBad readings'
qi "$A" '{"when": "x", "quote": "q", "readings": ["→ r"], "n": 3}' append; want "5.15 an unknown key (no choosing the number): refused" 1 '^quotes: error: ArgumentsBad unknown key n'
qi "$A" 'nope' append; want "5.16 stdin not JSON: refused" 1 '^quotes: error: ArgumentsBad stdin is not JSON'
[ "$B" = "$(sums "$A")" ] && ok "5.17 none of the refused ones wrote anything" || no "5.17 refused wrote"
qi "$A" '{"when": "12-03 12:00", "quote": "dry", "readings": ["→ r"]}' append --dry-run; want "5.18 --dry-run says what it would write" 0 '^would append 9 第4段起.md$'
printf '%s\n' "$OUT" | grep -qxF -- '- 第 9 段（12-03 12:00。他說：）「dry」' && ok "5.19 ... with the segment" || no "5.19 dry-run segment" "$OUT"
[ "$B" = "$(sums "$A")" ] && ok "5.20 ... and writes nothing" || no "5.20 dry-run wrote"
q "$A" check; want "5.21 check is still ok after the appends" 0 '^ok: 8 segments, newest 8'
# fill the open part past 10240 bytes: this append still goes there, the next opens a new part
BIG=$(head -c 10000 /dev/zero | tr '\0' b)
qi "$A" "{\"when\": \"12-03 12:10\", \"quote\": \"big\", \"readings\": [\"→ $BIG\"]}" append; want "5.22 an append that takes the part over 10240 bytes goes into it" 0 '^appended 9 第4段起.md$'
[ "$(stat -c %s "$A/$P/第4段起.md")" -gt 10240 ] && ok "5.23 ... it is now over 10240 bytes" || no "5.23 size"
qi "$A" '{"when": "12-04 08:00", "where": "公司", "quote": "first of the new part", "readings": ["→ r"]}' append --dry-run
want "5.24 --dry-run of the next one says it would create 第10段起.md" 0 '^would create 第10段起.md'
[ ! -e "$A/$P/第10段起.md" ] && ok "5.25 ... and did not" || no "5.25 dry-run created"
qi "$A" '{"when": "12-04 08:00", "where": "公司", "quote": "first of the new part", "readings": ["→ r"]}' append; want "5.26 the next append opens a new part" 0 '^appended 10 第10段起.md$'
[ "$(cat "$A/$P/第10段起.md")" = "$(printf 'aos 規範原話檔的分件：第 10 段起。\n← [aos-原話](../aos-原話.md)｜上一份 [第4段起](第4段起.md)\n\n- 第 10 段（12-04 08:00，公司。他說：）「first of the new part」\n  - → r')" ] && ok "5.27 the new part: a head line, a navigation line with 上一份, a blank line, the segment" || no "5.27 new part" "$(head -3 "$A/$P/第10段起.md")"
[ "$(sed -n 2p "$A/$P/第4段起.md")" = '← [aos-原話](../aos-原話.md)｜上一份 [第1段起](第1段起.md)｜下一份 [第10段起](第10段起.md)' ] && ok "5.28 the part before gets ｜下一份 on its line 2" || no "5.28 prev nav" "$(sed -n 2p "$A/$P/第4段起.md")"
grep -qxF '| [第4段起](aos-原話/第4段起.md) | 4～9 | 12-02 |' "$A/$P.md" && grep -A1 -xF '| [第4段起](aos-原話/第4段起.md) | 4～9 | 12-02 |' "$A/$P.md" | tail -1 | grep -qxF '| [第10段起](aos-原話/第10段起.md) | 10～（還在寫） | 12-04 |' && ok "5.29 the entry: the old row closed (4～9), a new row right under it" || no "5.29 entry table" "$(grep '^| \[第' "$A/$P.md")"
grep -q '^| \[先放著的-1\]' "$A/$P.md" && ok "5.30 ... the other table untouched" || no "5.30 other table"
q "$A" check; want "5.31 check is ok after the new part" 0 '^ok: 10 segments, newest 10, 0 problems$'
qi "$A" '{"when": "12-04 08:01", "quote": "second", "readings": ["→ r"]}' append; want "5.32 the one after goes into the new part" 0 '^appended 11 第10段起.md$'
[ -z "$(find "$A" -name '.*tmp*')" ] && ok "5.33 no temporary file left" || no "5.33 tmp left" "$(find "$A" -name '.*tmp*')"
# two at once
for i in 1 2; do (printf '{"when": "12-04 09:0%s", "quote": "racer %s", "readings": ["→ r%s"]}' $i $i $i | "$TP/quotes" --root "$A" append > "$W/race$i.out" 2>&1; echo $? >> "$W/race$i.out") & done; wait
R1=$(head -1 "$W/race1.out"); R2=$(head -1 "$W/race2.out")
N1=${R1#appended }; N1=${N1%% *}; N2=${R2#appended }; N2=${N2%% *}
[ "$(tail -1 "$W/race1.out")" = 0 ] && [ "$(tail -1 "$W/race2.out")" = 0 ] && [ "$N1" != "$N2" ] && [ "$(printf '%s\n%s\n' "$N1" "$N2" | sort -n | tr '\n' ' ')" = "12 13 " ] && ok "5.34 two appends at once: both written, as 12 and 13" || no "5.34 race" "$R1 / $R2"
q "$A" check; want "5.35 ... and the files are whole (check ok)" 0 '^ok: 13 segments, newest 13, 0 problems$'
q "$A" get 12-13; [ "$(printf '%s\n' "$OUT" | grep -c '「racer [12]」$')" = 2 ] && ok "5.36 ... both get back" || no "5.36" "$OUT"
# on the real copy: the next number goes into the newest part, or into a new part if the newest is over 10240 bytes
# (measured here, so it holds however long the real quotes have grown); the segment is formatted like the one before
Rn=$("$TP/quotes" --root "$REAL" ls | tail -1 | sed 's/.*newest //')
LASTP=$("$TP/quotes" --root "$REAL" ls | tail -2 | head -1 | cut -f1); LASTSZ=$(stat -c %s "$REAL/$P/$LASTP")
if [ "$LASTSZ" -gt 10240 ]; then EXPP=第$((Rn+1))段起.md; EXPF=$(printf '%s\n' "$P.md" "$P/$LASTP" "$P/$EXPP" | LC_ALL=C sort | tr '\n' ' ')
else EXPP=$LASTP; EXPF="$P/$LASTP "; fi
REF=$(grep -h '^- 第 [0-9]* 段（[^（）]*，[^（）]*。[^（）]*他說：）「[^」]*」$' "$REAL/$P"/第*段起.md | tail -1)
J=$(printf '%s' "$REF" | python3 -c '
import json, re, sys
m = re.match(r"^- 第 (\d+) 段（([^，]*)，([^。]*)。(.*)他說：）「(.*)」$", sys.stdin.read())
print(json.dumps({"when": m.group(2), "where": m.group(3), "context": m.group(4), "quote": m.group(5), "readings": ["→ copied for the test"], "again": True}, ensure_ascii=False))')
B=$(sums "$REAL")
qi "$REAL" "$J" append; want "5.37 real copy: append gives $((Rn+1)) in $EXPP (the newest part $LASTP is $LASTSZ bytes)" 0 "^appended $((Rn+1)) $EXPP$"
q "$REAL" get $((Rn+1)); [ "$(printf '%s\n' "$OUT" | head -1)" = "$(printf '%s' "$REF" | sed "s/^- 第 [0-9]* 段/- 第 $((Rn+1)) 段/")" ] && ok "5.38 ... its head line is the same as a real one's (from its own when, where, context, quote)" || no "5.38 format" "$(printf '%s' "$OUT" | head -1 | cut -c1-80)"
q "$REAL" check; NEWP=$(diff <(printf '%s\n' "$REALCHECK" | grep -Ev '^(ok|bad):' | sed 's/[0-9]*//g') <(printf '%s\n' "$OUT" | grep -Ev '^(ok|bad):' | sed 's/[0-9]*//g') | grep '^>')
[ -z "$NEWP" ] && ok "5.39 ... check finds nothing new after it" || no "5.39 new problems" "$NEWP"
CH=$(diff <(printf '%s\n' "$B") <(sums "$REAL") | grep '^[<>]' | awk '{print $NF}' | LC_ALL=C sort -u | tr '\n' ' ')
[ "$CH" = "$EXPF" ] && ok "5.40 ... the files touched are only: $EXPF" || no "5.40 files touched" "$CH (want $EXPF)"

echo; echo "# 6. tool folders"
for x in quotes_get quotes_find quotes_append; do
  python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["name"]==sys.argv[2] and d["description"] and "\n" not in d["description"] and d["inputSchema"]["type"]=="object"' "$TP/$x/tooldef.json" "$x" \
    && [ -x "$TP/$x/.exec" ] && ok "6.1 $x: .exec and a tooldef.json with its name, one-line description, inputSchema" || no "6.1 $x tooldef"
done
t "$F" quotes_get '{"n": "2-3"}'; [ "$RC" = 0 ] && [ "$OUT" = "$(sed -n 6,10p "$F/$P/第1段起.md")" ] && ok "6.2 quotes_get: segments as they are" || no "6.2 quotes_get" "$OUT"
t "$F" quotes_get '{"n": "5", "json": true}'; want "6.3 quotes_get json" 0 '"quote": "epsilon"'
t "$F" quotes_get '{"n": "77"}'; want "6.4 quotes_get a missing number: one error line, exit 1" 1 '^quotes_get: error: NotFound no segment 77 '
t "$F" quotes_get '{}'; want "6.5 quotes_get without n" 1 '^quotes_get: error: ArgumentsBad missing n'
t "$F" quotes_find '{"words": ["apple"], "max": 2}'; [ "$RC" = 0 ] && [ "$(printf '%s\n' "$OUT" | cut -f1 | tr '\n' ' ')" = "1 2 [more] " ] && ok "6.6 quotes_find with max" || no "6.6 quotes_find" "$OUT"
t "$F" quotes_find '{"words": ["banana"], "all": true}'; [ "$(printf '%s\n' "$OUT" | cut -f1 | tr '\n' ' ')" = "1 5 " ] && ok "6.7 quotes_find all" || no "6.7" "$OUT"
t "$F" quotes_find '{"words": ["zzz"]}'; want "6.8 quotes_find nothing: [no match]" 0 '^\[no match\]$'
t "$F" quotes_find '{"words": "apple"}'; want "6.9 quotes_find words not a list" 1 '^quotes_find: error: ArgumentsBad words must be of type array'
T=$W/t; fake "$T"
t "$T" quotes_append '{"when": "12-05 10:00", "where": "家機", "quote": "via tool", "readings": ["→ r"], "expect": 6}'; want "6.10 quotes_append" 0 '^appended 6 第4段起.md$'
t "$T" quotes_append '{"when": "12-05 10:01", "quote": "dry", "readings": ["→ r"], "dry_run": true}'; want "6.11 quotes_append dry_run" 0 '^would append 7 '
t "$T" quotes_append '{"when": "12-05 10:01", "quote": "q", "readings": ["→ r"], "expect": 6}'; want "6.12 quotes_append expect not met" 1 '^quotes_append: error: ExpectMismatch'
t "$T" quotes_append '{"when": "12-05 10:01", "readings": ["→ r"]}'; want "6.13 quotes_append without quote" 1 '^quotes_append: error: ArgumentsBad missing quote'
q "$T" check; want "6.14 check ok after the tool's append" 0 '^ok: 6 segments, newest 6'
OUT=$(cd "$W" && printf '{"n": "1"}' | "$TP/quotes_get/.exec" 2>/dev/null); RC=$?
want "6.15 a tool without QUOTES_ROOT, from the copy: RootMissing (never the real files)" 1 '^quotes_get: error: RootMissing'

echo; echo "# 8. append refuses a resent request (Duplicate)"
D=$W/d; fake "$D"
JD='{"when": "12-06 10:00", "where": "家機", "quote": "same words", "readings": ["→ r"]}'
qi "$D" "$JD" append; want "8.1 a new quote: written" 0 '^appended 6 第4段起.md$'
B=$(sums "$D"); qi "$D" "$JD" append
want "8.2 the same quote with the same when again: Duplicate, says which segment" 1 '^quotes: error: Duplicate the same quote with the same when is already segment 6 \(第4段起.md:8\); nothing written'
[ "$B" = "$(sums "$D")" ] && ok "8.3 ... nothing written" || no "8.3 duplicate wrote"
qi "$D" '{"when": " 12-06 10:00 ", "quote": "  same words\t", "readings": ["→ other"]}' append; want "8.4 white space at both ends of quote and when not counted: still Duplicate" 1 '^quotes: error: Duplicate .* segment 6 '
qi "$D" '{"when": "12-06 10:00", "where": "家機", "quote": "same  words", "readings": ["→ r"], "expect": 7}' append; want "8.5 a quote not exactly the same (inner space): written, no fuzzy match" 0 '^appended 7 '
qi "$D" '{"when": "12-06 10:01", "where": "家機", "quote": "same words", "readings": ["→ r"]}' append; want "8.6 the same quote at another when (a short 好 said twice): written" 0 '^appended 8 '
qi "$D" '{"when": "12-06 10:00", "where": "家機", "quote": "same words", "readings": ["→ r"], "again": true}' append; want "8.7 the same quote and when with again: true: written" 0 '^appended 9 '
qi "$D" '{"when": "12-06 10:00", "quote": "same words", "readings": ["→ r"], "expect": 6}' append; want "8.8 a resent request with its old expect: Duplicate first, not ExpectMismatch" 1 '^quotes: error: Duplicate .* segment 9 '
qi "$D" '{"when": "12-06 10:00", "quote": "x", "readings": ["→ r"], "again": "yes"}' append; want "8.9 again not true/false: ArgumentsBad" 1 '^quotes: error: ArgumentsBad again'
qi "$D" '{"when": "12-06 10:00", "quote": "same words", "readings": ["→ r"]}' append --dry-run; want "8.10 --dry-run says Duplicate too" 1 '^quotes: error: Duplicate '
for i in $(seq 1 19); do printf '{"when": "12-06 11:%02d", "quote": "filler %s", "readings": ["→ r"]}' "$i" "$i" | "$TP/quotes" --root "$D" append > /dev/null || no "8.x filler $i"; done
qi "$D" "$JD" append; want "8.11 with segment 9 the 20th newest: still compared (Duplicate of 9)" 1 '^quotes: error: Duplicate .* segment 9 '
qi "$D" '{"when": "12-06 11:20", "quote": "filler 20", "readings": ["→ r"]}' append; want "8.12 one more filler (29)" 0 '^appended 29 '
qi "$D" "$JD" append; want "8.13 segments 6 and 9 now older than the newest 20: not compared, written" 0 '^appended 30 '
q "$D" check; want "8.14 check ok after all that" 0 '^ok: 30 segments, newest 30, 0 problems$'
T2=$W/t2; fake "$T2"
t "$T2" quotes_append "$JD"; want "8.15 quotes_append: written" 0 '^appended 6 '
t "$T2" quotes_append "$JD"; want "8.16 quotes_append: the same again is Duplicate" 1 '^quotes_append: error: Duplicate the same quote with the same when is already segment 6 \(第4段起.md:8\); nothing written'
t "$T2" quotes_append '{"when": "12-06 10:00", "where": "家機", "quote": "same words", "readings": ["→ r"], "again": true}'; want "8.17 quotes_append: again true writes it" 0 '^appended 7 '
t "$T2" quotes_append '{"when": "12-06 10:05", "quote": "same words", "readings": ["→ r"]}'; want "8.18 quotes_append: another when writes it" 0 '^appended 8 '

echo; echo "# 9. a split killed half way is finished by the next append"
S0=$W/s0; fake "$S0"
qi "$S0" "{\"when\": \"12-06 12:00\", \"quote\": \"big\", \"readings\": [\"→ $BIG\"]}" append; want "9.1 base: 第4段起.md taken over 10240 bytes (segment 6)" 0 '^appended 6 第4段起.md$'
J1='{"when": "12-07 08:00", "where": "公司", "quote": "opens the part", "readings": ["→ r"]}'
J2='{"when": "12-07 08:05", "quote": "after it", "readings": ["→ r"]}'
U=$W/s-whole; cp -R "$S0" "$U"; qi "$U" "$J1" append; want "9.2 without a kill: 7 opens 第7段起.md" 0 '^appended 7 第7段起.md$'
cp -R "$U" "$W/s-done1"
qi "$U" "$J2" append; want "9.3 ... and 8 goes into it" 0 '^appended 8 第7段起.md$'
WHOLE=$(sums "$U")
# a kill after step 1 (the new part), after steps 1-2 (and the entry), and after steps 1 and 3 (the old order: the part before, not the entry)
for k in 1 12 13; do
  K=$W/s-kill$k; cp -R "$S0" "$K"
  cp "$W/s-done1/$P/第7段起.md" "$K/$P/"
  case $k in *2*) cp "$W/s-done1/$P.md" "$K/";; esac
  case $k in *3*) cp "$W/s-done1/$P/第4段起.md" "$K/$P/";; esac
  q "$K" ls; want "9.4.$k kill after step(s) $k: ls already sees segment 7" 0 '^total: 7 segments in 3 parts, newest 7$'
  q "$K" get 7; want "9.5.$k ... get 7 works" 0 '「opens the part」$'
  q "$K" check; want "9.6.$k ... check reports what is missing" 1 '^(table|nav): '
  qi "$K" "$J1" append; want "9.7.$k ... the resent request is Duplicate (nothing written, not finished yet)" 1 '^quotes: error: Duplicate .* segment 7 '
  B=$(sums "$K"); qi "$K" "$J2" append --dry-run
  [ "$RC" = 0 ] && printf '%s\n' "$OUT" | grep -q '^note: quotes append: would finish an earlier unfinished split' && [ "$B" = "$(sums "$K")" ] && ok "9.8.$k ... --dry-run says it would finish it, writes nothing" || no "9.8.$k dry-run" "$OUT"
  qi "$K" "$J2" append
  [ "$RC" = 0 ] && [ "$(printf '%s\n' "$OUT" | tail -1)" = "appended 8 第7段起.md" ] && printf '%s\n' "$OUT" | head -1 | grep -q '^note: quotes append: finished an earlier unfinished split (' && ok "9.9.$k ... the next append: a note line, then appended 8 第7段起.md" || no "9.9.$k" "$OUT"
  [ "$(sums "$K")" = "$WHOLE" ] && ok "9.10.$k ... the files are the same as without the kill" || no "9.10.$k" "$(diff <(printf '%s\n' "$WHOLE") <(sums "$K"))"
done
qi "$U" '{"when": "12-07 08:06", "quote": "no note", "readings": ["→ r"]}' append; [ "$OUT" = "appended 9 第7段起.md" ] && ok "9.11 nothing unfinished: no note line" || no "9.11" "$OUT"

echo; echo "# 10. a line break is Multiline before anything else"
M=$W/m; fake "$M"; B=$(sums "$M")
qi "$M" '{"when": "x", "quote": "a\nb", "readings": []}' append; want "10.1 a line break in quote and readings empty: Multiline quote" 1 '^quotes: error: Multiline quote holds a line break'
qi "$M" '{"when": "x", "where": "a\nb"}' append; want "10.2 a line break in where, quote and readings missing: Multiline where" 1 '^quotes: error: Multiline where holds'
qi "$M" '{"when": "x", "context": "a\rb", "quote": "q", "readings": ["→ r"]}' append; want "10.3 a carriage return in context: Multiline context" 1 '^quotes: error: Multiline context holds'
qi "$M" '{"when": "a\nb", "quote": "", "readings": ["→ r"]}' append; want "10.4 a line break in when, quote empty: Multiline when" 1 '^quotes: error: Multiline when holds'
qi "$M" '{"when": "x", "quote": "q", "readings": ["→ ok", "→ a\nb"]}' append; want "10.5 a line break in the second reading: Multiline, says readings[1]" 1 '^quotes: error: Multiline a reading \(readings\[1\]\)'
t "$M" quotes_append '{"when": "x", "quote": "a\nb", "readings": []}'; want "10.6 quotes_append: the same" 1 '^quotes_append: error: Multiline quote holds'
[ "$B" = "$(sums "$M")" ] && ok "10.7 none of them wrote anything" || no "10.7 wrote"

echo; echo "# 11. supplements (第 N 段補)"
NSUP=$(grep -h '^- 第 [0-9]* 段補' "$REAL/$P"/第*段起.md | wc -l)
L374=$(grep -n '^- 第 374 段補' "$REAL/$P/第363段起.md" | cut -d: -f1)
[ -n "$L374" ] && ok "11.1 real copy: 第 374 段補 is at 第363段起.md:$L374" || no "11.1 no 第 374 段補 in the real copy"
q "$REAL" check; printf '%s\n' "$OUT" | grep -q '374' && no "11.2 check still reports 374" "$(printf '%s\n' "$OUT" | grep 374)" || ok "11.2 real copy: check does not report 374 (its 補 is no duplicate)"
q "$REAL" get 374; H=$(printf '%s\n' "$OUT" | grep -n '^- 第 374 段' | cut -d: -f1 | tr '\n' ' ')
[ "$RC" = 0 ] && [ "$H" = "1 $(( $(printf '%s\n' "$OUT" | grep -n '^- 第 374 段補' | cut -d: -f1) )) " ] && [ "$(printf '%s\n' "$OUT" | sed -n '/^- 第 374 段補/,$p')" = "$(sed -n "$L374,\$p" "$REAL/$P/第363段起.md" | sed '/^[^ ]/{1!q}' | sed '$!b;/^[^ ]/d')" ] && ok "11.3 get 374: the segment, then its 補 with the lines under it" || no "11.3 get 374" "$(printf '%s\n' "$OUT" | cut -c1-60)"
q "$REAL" get 374 -j; R=$(printf '%s' "$OUT" | python3 -c 'import json,sys; d=json.load(sys.stdin)[0]; s=d["supplements"]; print(d["n"], len(s), s[0]["n"], s[0]["line"], s[0]["quote"])')
[ "$R" = "374 1 374 $L374 那是我手動把他最小化的" ] && ok "11.4 get 374 -j: supplements holds the 補 (n, line, quote)" || no "11.4 -j" "$R"
q "$REAL" get 373 -j; R=$(printf '%s' "$OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin)[0]["supplements"])')
[ "$R" = "[]" ] && ok "11.5 ... and a segment with none has supplements []" || no "11.5" "$R"
q "$REAL" find 手動把他最小化; want "11.6 find finds the 補, with [supplement] at the end of its line" 0 "^374	第363段起.md:$L374	.*	那是我手動把他最小化的	\[supplement\]$"
q "$REAL" ls; want "11.7 ls: 補 not counted as a segment, said in the total" 0 "^total: [0-9]+ segments \(not counting $NSUP supplements?\) in "
G=$W/g; fake "$G"; printf -- '- 第 2 段補（12-02 11:00，家機。他說：）「later words」\n  - → r\n' >> "$G/$P/第4段起.md"
q "$G" check; want "11.8 fake: a 補 to segment 2 at the end of the next part: check ok" 0 '^ok: 5 segments, newest 5, 0 problems$'
q "$G" get 2; [ "$OUT" = "$(sed -n 6,7p "$G/$P/第1段起.md"; tail -2 "$G/$P/第4段起.md")" ] && ok "11.9 ... get 2 prints it after segment 2" || no "11.9" "$OUT"
q "$G" ls; want "11.10 ... ls: still 5 segments, 1 supplement" 0 '^total: 5 segments \(not counting 1 supplement\) in 2 parts, newest 5$'
qi "$G" '{"when": "12-02 12:00", "quote": "q", "readings": ["→ r"]}' append; want "11.11 ... append after a 補 gets 6" 0 '^appended 6 第4段起.md$'
printf -- '- 第 9 段補（x）「orphan」\n  - → r\n' >> "$G/$P/第4段起.md"
q "$G" check; want "11.12 fake: a 補 with no segment of its number is a problem" 1 '^supplement: 第 9 段補 at 第4段起.md:12, but there is no segment 9$'

echo; echo "# 7. after"
[ -z "$(find "$TP" -name __pycache__)" ] && ok "7.1 no __pycache__ in the pack's copy" || no "7.1 pycache"
[ -z "$(find "$PACK" -name __pycache__)" ] && ok "7.2 no __pycache__ in the pack" || no "7.2 pycache in pack"
echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
