#!/bin/bash
# test_commit_queue_part2.sh — test_commit_queue.sh 的後半（T10～T14：改日索引列名、新的一天、重交、只改權限、等鎖時被改、month_set、知識庫 _index.json、progress.json 的三個 op、單檔大小門檻）；由它 source 進來，用它的變數與小函式，不單獨跑

echo "== T10 Argon fixes: rename a day row, a new day, idempotent resubmit, mode-only change, changed while waiting"
B=$(head_)
cq submit --line ok-a --msg-file "$(msg t10 m10)" --op "{\"op\":\"day_upsert\",\"date\":\"$DAY\",\"name\":\"t3-改名\",\"link\":\"t3.md\",\"summary\":\"丙線改名\"}" > "$RUN/t10.out" 2>&1; E=$?
check "ops-only submit ok ($E), row renamed not duplicated" bash -c "[ $E = 0 ] && [ \$(git show main:$DAYDIR/README.md | grep -c '](t3.md)') = 1 ] && git show main:$DAYDIR/README.md | grep -qF '[t3-改名](t3.md)'"
NEXT="2099-12-31"
printf '# t10 新的一天\n' > "$DAYDIR/t10.md"
cq submit --line ok-a --files "$DAYDIR/t10.md" --msg-file "$(msg t10b m10b)" --op "{\"op\":\"day_upsert\",\"date\":\"$NEXT\",\"name\":\"x\",\"link\":\"x.md\",\"summary\":\"新一天\"}" > "$RUN/t10b.out" 2>&1; E=$?
check "new day index created from template ($E)" bash -c "[ $E = 0 ] && git show main:thinking/2099-12/31/README.md | head -1 | grep -qF '2099-12-31' && git show main:thinking/2099-12/31/README.md | grep -qF '| [x](x.md) | 新一天 |'"
cq submit --line ok-a --files "$DAYDIR/t10.md" --msg-file "$RUN/m10b" > "$RUN/t10c.out" 2>&1; E=$?
check "same request again → DONE AlreadyCommitted ($E)" bash -c "[ $E = 0 ] && grep -q AlreadyCommitted $RUN/t10c.out"
chmod +x "$DAYDIR/t10.md"
cq submit --line ok-a --files "$DAYDIR/t10.md" --msg-file "$(msg t10d m10d)" > "$RUN/t10d.out" 2>&1; E=$?
check "mode-only change is committed ($E)" bash -c "[ $E = 0 ] && git ls-tree main -- $DAYDIR/t10.md | grep -q ^100755"
printf '# t10e\n' > "$DAYDIR/t10e.md"
flock "$C/lock" -c "sleep 2" & PL=$!
sleep 0.5
cq submit --line ok-a --files "$DAYDIR/t10e.md" --msg-file "$(msg t10e m10e)" > "$RUN/t10e.out" 2>&1 & PS=$!
sleep 0.5; printf '# t10e 又改了\n' > "$DAYDIR/t10e.md"
wait $PS; E=$?; wait $PL
check "edited while waiting → BLOCKED ($E)" bash -c "[ $E = 2 ] && grep -q ChangedWhileWaiting $RUN/t10e.out"

echo "== T11 month_set: set the day count, summary untouched, same value again is a no-op, bad count refused"
MROW0=$(git show main:thinking/$YM/README.md | grep -F "| [$DAY]($DD/README.md) |" | awk -F'|' '{print $4}')
cq submit --line ok-a --msg-file "$(msg t11 m11)" --op "{\"op\":\"month_set\",\"date\":\"$DAY\",\"count\":77}" > "$RUN/t11.out" 2>&1; E=$?
CNT=$(git show main:thinking/$YM/README.md | grep -F "| [$DAY]($DD/README.md) |" | awk -F'|' '{print $3+0}')
MROW1=$(git show main:thinking/$YM/README.md | grep -F "| [$DAY]($DD/README.md) |" | awk -F'|' '{print $4}')
check "month_set ok ($E), count is 77, one row for the day" bash -c "[ $E = 0 ] && [ $CNT = 77 ] && [ \$(git show main:thinking/$YM/README.md | grep -cF '| [$DAY]($DD/README.md) |') = 1 ]"
check "summary cell untouched" [ "$MROW0" = "$MROW1" ]
check "working tree month index clean" [ -z "$(git status --porcelain -- thinking/$YM/README.md)" ]
B=$(head_)
cq submit --line ok-a --msg-file "$(msg t11b m11b)" --op "{\"op\":\"month_set\",\"date\":\"$DAY\",\"count\":77}" > "$RUN/t11b.out" 2>&1; E=$?
check "same count again → nothing to commit (BLOCKED $E), main unchanged" bash -c "[ $E = 2 ] && [ $(head_) = $B ]"
cq submit --line ok-a --msg-file "$(msg t11c m11c)" --op "{\"op\":\"month_set\",\"date\":\"$DAY\",\"count\":\"7\"}" > "$RUN/t11c.out" 2>&1; E=$?
check "count as a string → refused ($E)" [ $E = 3 ]
cq submit --line ok-a --msg-file "$(msg t11d m11d)" --op "{\"op\":\"month_set\",\"date\":\"$DAY\",\"count\":-1}" > "$RUN/t11d.out" 2>&1; E=$?
check "negative count → refused ($E)" [ $E = 3 ]
cq submit --line ok-a --msg-file "$(msg t11e m11e)" --op "{\"op\":\"month_set\",\"date\":\"$YM-00\",\"count\":1}" > "$RUN/t11e.out" 2>&1; E=$?
check "no row for that day → BLOCKED ($E), main unchanged" bash -c "[ $E = 2 ] && [ $(head_) = $B ]"
cq submit --line ok-a --msg-file "$(msg t11f m11f)" --op "{\"op\":\"month_bump\",\"date\":\"$DAY\",\"segment\":\"丁線一段\"}" --op "{\"op\":\"month_set\",\"date\":\"$DAY\",\"count\":5}" > "$RUN/t11f.out" 2>&1; E=$?
CNT=$(git show main:thinking/$YM/README.md | grep -F "| [$DAY]($DD/README.md) |" | awk -F'|' '{print $3+0}')
check "bump then set in one request ($E): count is 5 and the new segment is there" bash -c "[ $E = 0 ] && [ $CNT = 5 ] && git show main:thinking/$YM/README.md | grep -F '[$DAY]' | grep -qF '；丁線一段 |'"

echo "== T12 knowledge _index.json is hand-written: accepted; other _index.json still refused"
KI=proto8/knowledge/aos/cli/_index.json
if [ -f "$KI" ]; then
  python3 -c "import json,sys;p=sys.argv[1];d=json.load(open(p,encoding='utf-8'));d['_t12']={'description':'t12 test entry'};open(p,'w',encoding='utf-8').write(json.dumps(d,ensure_ascii=False,indent=2)+'\n')" "$KI"
  cq submit --line ok-a --files "$KI" --msg-file "$(msg t12 m12)" > "$RUN/t12.out" 2>&1; E=$?
  check "knowledge _index.json submitted ($E) and in the commit" bash -c "[ $E = 0 ] && git show main:$KI | grep -q _t12"
  check "it is listed under files, not generated" python3 -c "import json,sys;d=json.loads(open(sys.argv[1]).read().strip().splitlines()[-1]);sys.exit(0 if sys.argv[2] in d['files'] and sys.argv[2] not in d['generated'] else 1)" "$RUN/t12.out" "$KI"
else
  bad "T12 needs $KI in the clone"
fi
OI=proto8/py/aos/apps/agent/_index.json
printf ' ' >> "$OI"
cq submit --line ok-a --files "$OI" --msg-file "$(msg t12b m12b)" > "$RUN/t12b.out" 2>&1; E=$?
check "proto8 code _index.json still refused as generated ($E)" bash -c "[ $E = 3 ] && grep -q 'generated file' $RUN/t12b.out"
git checkout -q -- "$OI"
cq submit --line ok-a --files wf/tools/_index.json --msg-file "$(msg t12c m12c)" > "$RUN/t12c.out" 2>&1; E=$?
check "wf _index.json still refused as generated ($E)" bash -c "[ $E = 3 ] && grep -q 'generated file' $RUN/t12c.out"

echo "== T13 progress.json: since kept on update, same entry again is a no-op, delete, refusals"
cq submit --line ok-a --msg-file "$(msg t13 m13)" --op '{"op":"progress_upsert","key":"t1b","entry":{"title":"t1b","status":"open","what":"乙線三改"}}' > "$RUN/t13.out" 2>&1; E=$?
check "update without since ($E): since kept, see cleared" bash -c "[ $E = 0 ] && [ \"\$(pj open.t1b.since)\" = 2000-01-01 ] && [ -z \"\$(pj open.t1b.see)\" ] && [ \"\$(pj open.t1b.what)\" = 乙線三改 ]"
check "file stays indent-2 JSON ending in a newline" bash -c "git show main:wf/progress.json | python3 -c 'import json,sys;t=sys.stdin.read();sys.exit(0 if t==json.dumps(json.loads(t),ensure_ascii=False,indent=2)+chr(10) else 1)'"
B=$(head_)
cq submit --line ok-a --msg-file "$(msg t13b m13b)" --op '{"op":"progress_upsert","key":"t1b","entry":{"title":"t1b","status":"open","what":"乙線三改","since":"2000-01-01"}}' > "$RUN/t13b.out" 2>&1; E=$?
check "same entry again → nothing to commit (BLOCKED $E), main unchanged" bash -c "[ $E = 2 ] && [ $(head_) = $B ]"
N0=$(pj keys | wc -l)
cq submit --line ok-a --msg-file "$(msg t13c m13c)" --op '{"op":"progress_delete","key":"t1b"}' > "$RUN/t13c.out" 2>&1; E=$?
check "delete ($E): key gone, one entry fewer" bash -c "[ $E = 0 ] && ! pj keys | grep -qx t1b && [ \$(pj keys | wc -l) = $((N0-1)) ]"
check "working tree progress.json clean" [ -z "$(git status --porcelain -- wf/progress.json)" ]
printf '# t13d\n' > "$DAYDIR/t13d.md"
cq submit --line ok-a --files "$DAYDIR/t13d.md" --msg-file "$(msg t13d m13d)" --op '{"op":"progress_delete","key":"t1b"}' > "$RUN/t13d.out" 2>&1; E=$?
check "delete a missing key → warning, rest committed ($E)" bash -c "[ $E = 0 ] && grep -q \"progress_delete: no key 't1b'\" $RUN/t13d.out"
B=$(head_)
cq submit --line ok-a --msg-file "$(msg t13e m13e)" --op '{"op":"progress_upsert","key":"T 1","entry":{"title":"x","status":"open","what":"x"}}' > "$RUN/t13e.out" 2>&1; E=$?
check "bad key → refused ($E)" [ $E = 3 ]
cq submit --line ok-a --msg-file "$(msg t13f m13f)" --op '{"op":"progress_upsert","key":"t13f","entry":{"title":"x","status":"done","what":"x"}}' > "$RUN/t13f.out" 2>&1; E=$?
check "bad status → refused ($E)" [ $E = 3 ]
cq submit --line ok-a --msg-file "$(msg t13g m13g)" --op '{"op":"progress_upsert","key":"t13g","entry":{"title":"x","status":"open"}}' > "$RUN/t13g.out" 2>&1; E=$?
check "missing what → refused ($E)" [ $E = 3 ]
cq submit --line ok-a --msg-file "$(msg t13h m13h)" --op '{"op":"progress_upsert","key":"t13h","entry":{"title":"x","status":"open","what":"x","owner":"me"}}' > "$RUN/t13h.out" 2>&1; E=$?
check "unknown field → refused ($E)" [ $E = 3 ]
cq submit --line ok-a --msg-file "$(msg t13i m13i)" --op '{"op":"log_upsert","key":"- **open｜x","text":"- **open｜x**：y"}' > "$RUN/t13i.out" 2>&1; E=$?
check "old log_upsert op → refused ($E)" [ $E = 3 ]
cq submit --line ok-a --msg-file "$(msg t13k m13k)" --op '{"op":"progress_upsert","key":"t13k","entry":{"title":"x","status":"open","what":{"$ref":""}}}' > "$RUN/t13k.out" 2>&1; E=$?
check "what = empty \$ref → refused ($E)" [ $E = 3 ]
cq submit --line ok-a --msg-file "$(msg t13l m13l)" --op '{"op":"progress_upsert","key":"t13l","entry":{"title":"x","status":"open","what":"x","next":{"$ref":"a.md","x":1}}}' > "$RUN/t13l.out" 2>&1; E=$?
check "next = \$ref with an extra key → refused ($E)" [ $E = 3 ]
cq submit --line ok-a --msg-file "$(msg t13m m13m)" --op '{"op":"progress_upsert","key":"t13m","entry":{"title":"x","status":"open","what":"x","flow":{"$ref":"a.md"}}}' > "$RUN/t13m.out" 2>&1; E=$?
check "flow = \$ref → refused, only what/next take it ($E)" [ $E = 3 ]
printf ' ' >> wf/progress.json
cq submit --line ok-a --files wf/progress.json --msg-file "$(msg t13j m13j)" > "$RUN/t13j.out" 2>&1; E=$?
check "progress.json in --files → refused ($E)" bash -c "[ $E = 3 ] && grep -q 'shared index file' $RUN/t13j.out"
git checkout -q -- wf/progress.json
check "main unchanged by the refusals" [ "$(head_)" = "$B" ]

echo "== T13r progress.json: what / next as {\"\$ref\": PATH} accepted and stored as written"
mkdir -p wf/progress; printf '# t13r 測試條目的一句話\n\n長內文\n' > wf/progress/t13r.md
cq submit --line ok-a --files wf/progress/t13r.md --msg-file "$(msg t13r m13r)" --op '{"op":"progress_upsert","key":"t13r","entry":{"title":"t13r","status":"open","what":{"$ref":"progress/t13r.md"},"next":{"$ref":"progress/t13r.md#/x"}}}' > "$RUN/t13r.out" 2>&1; E=$?
check "\$ref upsert ($E)" [ $E = 0 ]
check "the md is in the same commit" in_commit main wf/progress/t13r.md
check "what / next kept as {\"\$ref\": ...}" bash -c "git show main:wf/progress.json | python3 -c 'import json,sys;e=json.load(sys.stdin)[\"open\"][\"t13r\"];sys.exit(0 if e[\"what\"]=={\"\$ref\":\"progress/t13r.md\"} and e[\"next\"]=={\"\$ref\":\"progress/t13r.md#/x\"} else 1)'"
cq submit --line ok-a --msg-file "$(msg t13s m13s)" --op '{"op":"progress_delete","key":"t13r"}' > "$RUN/t13s.out" 2>&1; E=$?
check "delete the \$ref entry ($E)" bash -c "[ $E = 0 ] && ! pj keys | grep -qx t13r"

echo "== T13t progress.json: progress_desc_set replaces the top-level _description only"
N0=$(pj keys | wc -l)
cq submit --line ok-a --msg-file "$(msg t13t m13t)" --op '{"op":"progress_desc_set","text":"t13t 說明"}' > "$RUN/t13t.out" 2>&1; E=$?
check "desc set ($E): _description replaced, open untouched" bash -c "[ $E = 0 ] && [ \"\$(git show main:wf/progress.json | python3 -c 'import json,sys;print(json.load(sys.stdin)[\"_description\"])')\" = 't13t 說明' ] && [ \$(pj keys | wc -l) = $N0 ]"
B=$(head_)
cq submit --line ok-a --msg-file "$(msg t13u m13u)" --op '{"op":"progress_desc_set","text":"t13t 說明"}' > "$RUN/t13u.out" 2>&1; E=$?
check "same text again → nothing to commit (BLOCKED $E)" bash -c "[ $E = 2 ] && [ $(head_) = $B ]"
cq submit --line ok-a --msg-file "$(msg t13v m13v)" --op '{"op":"progress_desc_set","text":" "}' > "$RUN/t13v.out" 2>&1; E=$?
check "empty text → refused ($E)" [ $E = 3 ]

echo "== T14 single-file size limit: over the limit refused, big_ok from main lets it in, a lower limit refuses, bad config falls back"
CFG=wf/tools/commit_queue.json
cfg() { printf '{\n "description": "t14 test config.",\n %s\n}\n' "$1" > "$CFG"; }
big() { { printf '# %s\n' "$1"; head -c "$2" /dev/zero | tr '\0' x; } > "$DAYDIR/$1.md"; }
LIM=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["max_file_bytes"])' "$CFG")
check "default config in main says 1 MB ($LIM)" [ "$LIM" = 1048576 ]
big t14big 1048576; printf '# t14 small\n' > "$DAYDIR/t14small.md"
B=$(head_)
cq submit --line ok-a --files "$DAYDIR/t14small.md" "$DAYDIR/t14big.md" --msg-file "$(msg t14a m14a)" > "$RUN/t14a.out" 2>&1; E=$?
check "over 1 MB → refused RequestBad ($E), names the file and its size" bash -c "[ $E = 3 ] && grep -q RequestBad $RUN/t14a.out && grep -qF '$DAYDIR/t14big.md is 1048585 bytes' $RUN/t14a.out"
check "whole request refused: main unchanged, small file not committed" bash -c "[ $(head_) = $B ] && ! git show --name-only --format= main | grep -q t14small"
check "hint says temp/ or big_ok" grep -q 'temp/.*big_ok' "$RUN/t14a.out"
check "the big file was not hashed into .git" bash -c "! git cat-file -e \$(git hash-object $DAYDIR/t14big.md) 2>/dev/null"
{ printf '# t14 edge\n'; head -c $((1048576 - 11)) /dev/zero | tr '\0' x; } > "$DAYDIR/t14edge.md"
cq submit --line ok-a --files "$DAYDIR/t14edge.md" --msg-file "$(msg t14b m14b)" > "$RUN/t14b.out" 2>&1; E=$?
check "exactly at the limit ($(stat -c %s "$DAYDIR/t14edge.md") bytes) passes ($E)" bash -c "[ $E = 0 ] && git show --name-only --format= main | grep -qx $DAYDIR/t14edge.md"
cfg "\"max_file_bytes\": 1048576, \"big_ok\": [\"$DAYDIR/t14b*.md\"]"
B=$(head_)
cq submit --line ok-a --files "$DAYDIR/t14big.md" --msg-file "$(msg t14c m14c)" > "$RUN/t14c.out" 2>&1; E=$?
check "big_ok only in the working tree does not count ($E), main unchanged" bash -c "[ $E = 3 ] && [ $(head_) = $B ]"
cq submit --line ok-a --files "$CFG" --msg-file "$(msg t14d m14d)" > "$RUN/t14d.out" 2>&1; E=$?
check "config with big_ok submitted ($E)" bash -c "[ $E = 0 ] && git show main:$CFG | grep -q t14b"
cq submit --line ok-a --files "$DAYDIR/t14big.md" --msg-file "$(msg t14e m14e)" > "$RUN/t14e.out" 2>&1; E=$?
check "big file listed in big_ok (glob) passes ($E)" bash -c "[ $E = 0 ] && git show --name-only --format= main | grep -qx $DAYDIR/t14big.md"
printf '# t14 two hundred bytes %0180d\n' 0 > "$DAYDIR/t14mid.md"; printf '# t14 tiny\n' > "$DAYDIR/t14tiny.md"
cq submit --line ok-a --files "$DAYDIR/t14mid.md" --msg-file "$(msg t14f m14f)" --dry-run > "$RUN/t14f.out" 2>&1; E=$?
check "a 200-byte file passes under the 1 MB limit (dry run $E)" [ $E = 0 ]
cfg '"max_file_bytes": 100, "big_ok": []'
cq submit --line ok-a --files "$CFG" --msg-file "$(msg t14g m14g)" > "$RUN/t14g.out" 2>&1; E=$?
check "config with a 100-byte limit submitted ($E)" bash -c "[ $E = 0 ] && git show main:$CFG | grep -q '\"max_file_bytes\": 100'"
B=$(head_)
cq submit --line ok-a --files "$DAYDIR/t14mid.md" --msg-file "$(msg t14h m14h)" > "$RUN/t14h.out" 2>&1; E=$?
check "lower limit: the 200-byte file that passed is now refused ($E), main unchanged" bash -c "[ $E = 3 ] && grep -q 'limit 100 bytes' $RUN/t14h.out && [ $(head_) = $B ]"
cq submit --line ok-a --files "$DAYDIR/t14tiny.md" --msg-file "$(msg t14i m14i)" > "$RUN/t14i.out" 2>&1; E=$?
check "a file under 100 bytes still passes ($E)" [ $E = 0 ]
ln -s t14big.md "$DAYDIR/t14link.md"
cq submit --line ok-a --files "$DAYDIR/t14link.md" --msg-file "$(msg t14j m14j)" --dry-run > "$RUN/t14j.out" 2>&1; E=$?
check "symlink counts its own size, not the target's ($E)" bash -c "[ $E = 0 ] && ! grep -q 'too big' $RUN/t14j.out"
cfg '"max_file_bytes": "big", "big_ok": "x"'
cq submit --line ok-a --files "$CFG" --msg-file "$(msg t14l m14l)" > "$RUN/t14l.out" 2>&1; E=$?
check "config with wrong types submitted ($E)" [ $E = 0 ]
cq submit --line ok-a --files "$DAYDIR/t14mid.md" --msg-file "$(msg t14m m14m)" > "$RUN/t14m.out" 2>&1; E=$?
check "wrong-type config → default 1 MB: the 200-byte file passes ($E), both keys warned about" bash -c "[ $E = 0 ] && grep -q 'max_file_bytes must be a positive integer' $RUN/t14m.out && grep -q 'big_ok must be a list' $RUN/t14m.out"
rm -f "$CFG" && git commit -q -m t14-no-config -- "$CFG"
printf '# t14 no config\n' > "$DAYDIR/t14nocfg.md"
cq submit --line ok-a --files "$DAYDIR/t14nocfg.md" --msg-file "$(msg t14n m14n)" > "$RUN/t14n.out" 2>&1; E=$?
check "config missing in main → default and a warning ($E)" bash -c "[ $E = 0 ] && grep -q 'not in main; using the default size limit 1048576' $RUN/t14n.out"
rm -f "$DAYDIR/t14link.md"
