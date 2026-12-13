#!/bin/bash
# test_compact_reload.sh — 在 repo 外的暫存夾搭一棵小樹測 compact_reload.sh：HANDOFF 空時印 progress open 條目（一般字串、$ref、壞 $ref）、頂層照貼 HANDOFF 第一條、subagent 不貼 HANDOFF／progress 改指向 $AOS_STACK/notes_path、wf/user 只印還沒讀的檔名（另搭一棵 git 樹）、proto9 的 agent（假的 AOS_AGENT_SELF、假的 aos）從原始碼夾的 notes_path 找筆記、AOS_KERNEL 是 agent 才算下屬、問不到或卡住也照常結束；不碰來源 repo
# 用法：test_compact_reload.sh <repo 外的暫存夾>   每次開一個新的 run-<時間> 子夾，不刪任何東西
set -u
[ -n "${BASH_VERSION:-}" ] || { echo "not bash" >&2; exit 1; }
TOOL=$(dirname "$(readlink -f "$0")")/../compact_reload.sh
WORK=$(readlink -f "${1:?work folder}")
RUN="$WORK/run-$(date +%Y%m%d-%H%M%S)-$$"
T="$RUN/tree"
mkdir -p "$T/wf/tools" "$T/wf/workflows/common" "$T/wf/progress" || exit 1
cp -p "$TOOL" "$T/wf/tools/compact_reload.sh"
printf '# user 測試\n' > "$T/wf/workflows/common/user.md"
printf '# HANDOFF\n\n沒有條目。\n' > "$T/wf/HANDOFF.md"
printf '# 長條目的一句話\n\n很長的內文。\n' > "$T/wf/progress/long.md"
printf '下一步的一句話\n' > "$T/wf/progress/long-next.md"
cat > "$T/wf/progress.json" <<'J'
{
  "_description": "t",
  "open": {
    "plain": {"title": "一般條目", "status": "open", "flow": "", "what": "短現況", "next": "", "see": ["[a](a.md)"], "since": "2026-11-22"},
    "long": {"title": "長條目", "status": "等使用者", "flow": "", "what": {"$ref": "progress/long.md"}, "next": {"$ref": "progress/long-next.md"}, "see": [], "since": "2026-11-22"},
    "gone": {"title": "壞指標", "status": "open", "flow": "", "what": {"$ref": "progress/nope.md"}, "next": "", "see": [], "since": "2026-11-22"}
  }
}
J
OUT="$RUN/out.txt"
# 每次都從空環境跑（沒有 AOS_*、沒有 CLAUDE_PROJECT_DIR），要的變數自己給
run() { env -i PATH="$PATH" HOME="$HOME" GIT_CEILING_DIRECTORIES="$RUN" "$@" sh "$T/wf/tools/compact_reload.sh"; }
run > "$OUT" 2>&1
PASS=0; FAIL=0
check() { local d="$1"; shift; if "$@"; then PASS=$((PASS+1)); echo "  ok   $d"; else FAIL=$((FAIL+1)); echo "  FAIL $d"; fi; }
check "closing reminder names three opening axes" grep -qxF -- '提醒：設計題先讀相關 NORMS／CONCEPTS 再回答；說「已寫進」前先查。開場三軸（信、progress.json、wf/user）照 AGENTS.md。' "$OUT"
check "falls back to progress when HANDOFF has no entry" grep -q 'progress.json 的 open 條目' "$OUT"
check "plain entry printed as before" grep -qxF -- '- open｜一般條目：短現況' "$OUT"
check "ref what → first line without '#', plus path" grep -qxF -- '- 等使用者｜長條目：長條目的一句話 (full text: wf/progress/long.md)' "$OUT"
check "ref next → first line plus path" grep -qxF -- '  next: 下一步的一句話 (full text: wf/progress/long-next.md)' "$OUT"
check "missing ref file → says missing" grep -qxF -- '- open｜壞指標：(missing: wf/progress/nope.md)' "$OUT"
check "no python dict literal leaks" bash -c "! grep -qF \"{'\\\$ref'\" '$OUT'"

# subagent，HANDOFF 空：不印 progress 條目，改指向自己的筆記
S="$RUN/stack"; mkdir -p "$S" || exit 1
printf 'wf/ws/p/kid/notes.md\n' > "$S/notes_path"
OUT_SE="$RUN/out-sub-empty.txt"
run AOS_PARENT_STACK=/x/parent AOS_STACK="$S" AOS_WS=/w > "$OUT_SE" 2>&1
check "subagent, HANDOFF empty: no progress entries" bash -c "! grep -qF '一般條目' '$OUT_SE' && ! grep -qF 'progress.json 的 open 條目' '$OUT_SE'"
check "subagent, HANDOFF empty: still points to own notes" grep -qxF -- 'Your own notes are /w/wf/ws/p/kid/notes.md; read them now, before anything else.' "$OUT_SE"

# 換成有條目的 HANDOFF
printf '# HANDOFF\n\n## 11-22 上層的交接\n\n上層的祕密內文。\n\n## 更舊的\n\n舊的。\n' > "$T/wf/HANDOFF.md"

# 頂層：照貼 HANDOFF 第一條，沒有 subagent 那段
OUT_TOP="$RUN/out-top.txt"
run AOS_STACK="$S" AOS_WS=/w > "$OUT_TOP" 2>&1
check "top level: HANDOFF first entry pasted" grep -qxF -- '上層的祕密內文。' "$OUT_TOP"
check "top level: only the first entry" bash -c "! grep -qF '舊的。' '$OUT_TOP'"
check "top level: no subagent sentence" bash -c "! grep -qF 'not yours' '$OUT_TOP'"
OUT_TOP2="$RUN/out-top-empty-parent.txt"
run AOS_PARENT_STACK= AOS_STACK="$S" > "$OUT_TOP2" 2>&1
check "empty AOS_PARENT_STACK counts as top level" cmp -s "$OUT_TOP" "$OUT_TOP2"

# subagent，notes_path 相對：從 AOS_WS 算
OUT_SUB="$RUN/out-sub.txt"
run AOS_PARENT_STACK=/x/parent AOS_STACK="$S" AOS_WS=/w > "$OUT_SUB" 2>&1
check "subagent: HANDOFF not pasted" bash -c "! grep -qF '上層的祕密內文' '$OUT_SUB'"
check "subagent: says it is the parent's" grep -qxF -- "wf/HANDOFF.md (and wf/progress.json) is your parent's handoff, not yours (your parent's stack is /x/parent)." "$OUT_SUB"
check "subagent: relative notes_path joined to AOS_WS" grep -qxF -- 'Your own notes are /w/wf/ws/p/kid/notes.md; read them now, before anything else.' "$OUT_SUB"
check "subagent: user.md still pasted" grep -qxF -- '# user 測試' "$OUT_SUB"

# subagent，notes_path 絕對（前後空白、沒有換行結尾）
printf '  /abs/notes.md  ' > "$S/notes_path"
OUT_ABS="$RUN/out-sub-abs.txt"
run AOS_PARENT_STACK=/x/parent AOS_STACK="$S" AOS_WS=/w > "$OUT_ABS" 2>&1
check "subagent: absolute notes_path kept as is" grep -qxF -- 'Your own notes are /abs/notes.md; read them now, before anything else.' "$OUT_ABS"

# subagent，沒有 notes_path：叫它看系統文字
rm -f "$S/notes_path"
OUT_NONE="$RUN/out-sub-none.txt"
run AOS_PARENT_STACK=/x/parent AOS_STACK="$S" AOS_WS=/w > "$OUT_NONE" 2>&1
check "subagent without notes_path: points to system text" grep -qxF -- 'Your own notes are the file your system text names; read them now, before anything else.' "$OUT_NONE"
check "subagent without notes_path: HANDOFF not pasted" bash -c "! grep -qF '上層的祕密內文' '$OUT_NONE'"

# wf/user：不是 git 工作樹時整段不印（就算有 wf/user 夾）
check "no wf/user folder: no wf/user section" bash -c "! grep -qF '===== wf/user' '$OUT_TOP'"
mkdir -p "$T/wf/user" || exit 1
printf '# u\n' > "$T/wf/user/README.md"
OUT_NG="$RUN/out-user-nogit.txt"
run AOS_STACK="$S" AOS_WS=/w > "$OUT_NG" 2>&1
check "wf/user but not a git work tree: output unchanged" cmp -s "$OUT_TOP" "$OUT_NG"

# wf/user 在 git 工作樹裡：另搭一棵 git 樹
G="$RUN/gtree"
mkdir -p "$G/wf/tools" "$G/wf/workflows/common" "$G/wf/user" "$G/wf/ws/eca-aos" || exit 1
cp -p "$TOOL" "$G/wf/tools/compact_reload.sh"
printf '# user 測試\n' > "$G/wf/workflows/common/user.md"
printf '# HANDOFF\n\n## 11-22 交接\n\n交接內文。\n' > "$G/wf/HANDOFF.md"
printf '/wf/user/private/\n' > "$G/.gitignore"
printf '# u\n' > "$G/wf/user/README.md"
gitq() { git -C "$G" -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false -c core.hooksPath=/dev/null "$@" >/dev/null 2>&1; }
gitq init -q && gitq add -A && gitq commit -q -m c1 || { echo "git setup failed"; exit 1; }
C1=$(git -C "$G" rev-parse HEAD)
grun() { env -i PATH="$PATH" HOME="$HOME" GIT_CEILING_DIRECTORIES="$RUN" "$@" sh "$G/wf/tools/compact_reload.sh"; }
SEEN="$G/wf/ws/eca-aos/user-seen.json"

OUT_G0="$RUN/out-user-clean-noseen.txt"
grun > "$OUT_G0" 2>&1
check "git tree, no seen record: says so, with the eca-aos default path" grep -qxF -- "No seen record at $SEEN (or it has no \"commit\"); look with: git log --name-only -- wf/user" "$OUT_G0"
check "git tree, clean: no 'Not committed yet'" bash -c "! grep -qF 'Not committed yet' '$OUT_G0'"

# 頂層原有的輸出照舊：拿掉 wf/user 那段（含前面的空行）就跟沒有 wf/user 夾時一樣
mv "$G/wf/user" "$RUN/user-aside" || exit 1
OUT_GN="$RUN/out-user-none.txt"
grun > "$OUT_GN" 2>&1
mv "$RUN/user-aside" "$G/wf/user" || exit 1
check "git tree without wf/user: no wf/user section" bash -c "! grep -qF '===== wf/user' '$OUT_GN'"
STRIP="$RUN/out-user-stripped.txt"
awk '
    { line[NR] = $0 }
    /^===== wf\/user / && !h { h = NR }
    h && !e && /^After reading, write the HEAD commit into / { e = NR }
    END { for (i = 1; i <= NR; i++) if (!(h && i >= h - 1 && i <= e)) print line[i] }
' "$OUT_G0" > "$STRIP"
check "top level: old output kept, only the wf/user lines are new" cmp -s "$OUT_GN" "$STRIP"

# 還沒交的改動（含中文檔名、不跳脫）；private/ 不列
printf '# u changed\n' > "$G/wf/user/README.md"
printf 'x\n' > "$G/wf/user/交代.md"
mkdir -p "$G/wf/user/private" && printf 'secret\n' > "$G/wf/user/private/p.md"
OUT_G1="$RUN/out-user-dirty.txt"
grun > "$OUT_G1" 2>&1
check "uncommitted: header" grep -qxF -- 'Not committed yet:' "$OUT_G1"
check "uncommitted: modified file listed" grep -qxF -- '   M wf/user/README.md' "$OUT_G1"
check "uncommitted: new file listed, Chinese name not quoted" grep -qxF -- '  ?? wf/user/交代.md' "$OUT_G1"
check "uncommitted: private/ not listed" bash -c "! grep -qF 'private' '$OUT_G1'"
check "uncommitted: file contents not pasted" bash -c "! grep -qF 'u changed' '$OUT_G1'"

# 讀到 C1，之後交了一次：列 C1 之後交過的檔
gitq add wf/user/README.md wf/user/交代.md && gitq commit -q -m c2 || { echo "git commit failed"; exit 1; }
printf '{"commit": "%s", "at": "2026-11-22T00:00:00+08:00"}\n' "$C1" > "$SEEN"
OUT_G2="$RUN/out-user-since.txt"
grun > "$OUT_G2" 2>&1
check "since seen: header names the seen commit" grep -qxF -- "Committed since your last read ($C1):" "$OUT_G2"
check "since seen: committed file listed" grep -qxF -- '  wf/user/交代.md' "$OUT_G2"
check "since seen: tells where to write" grep -qxF -- "After reading, write the HEAD commit into $SEEN." "$OUT_G2"

# 讀到 HEAD、工作樹乾淨：說沒有新的
C2=$(git -C "$G" rev-parse HEAD)
printf '{"commit": "%s"}\n' "$C2" > "$SEEN"
OUT_G3="$RUN/out-user-nothing.txt"
grun > "$OUT_G3" 2>&1
check "seen at HEAD, clean: nothing new" grep -qxF -- "Nothing new since your last read ($C2)." "$OUT_G3"

# 記錄裡的 commit 不在這個 repo
printf '{"commit": "%s"}\n' "0123456789abcdef0123456789abcdef01234567" > "$SEEN"
OUT_G4="$RUN/out-user-badseen.txt"
grun > "$OUT_G4" 2>&1
check "seen commit not in repo: says so" grep -qF -- 'which is not in this repo' "$OUT_G4"

# subagent：讀到哪記在筆記檔同一夾
S2="$RUN/stack2"; mkdir -p "$S2" "$G/wf/ws/eca-aos/kid" || exit 1
printf 'wf/ws/eca-aos/kid/notes.md\n' > "$S2/notes_path"
OUT_G5="$RUN/out-user-sub.txt"
grun AOS_PARENT_STACK=/x/parent AOS_STACK="$S2" AOS_WS="$G" > "$OUT_G5" 2>&1
check "subagent: seen record lives next to its notes" grep -qxF -- "No seen record at $G/wf/ws/eca-aos/kid/user-seen.json (or it has no \"commit\"); look with: git log --name-only -- wf/user" "$OUT_G5"

# proto9 的 agent：假的 aos（記下 stdin、照樣自己執行對方）、假的 agent（回 src）、假的 kernel（是不是 agent）
B9="$RUN/bin9"; H9="$RUN/home9"; SRC9="$RUN/src9"
mkdir -p "$B9" "$H9/bin" "$SRC9" "$RUN/stdin9" || exit 1
cat > "$B9/aos" <<EOF
#!/bin/sh
[ "\$1" = req ] || exit 2
shift
r=\$1; shift
cat > "$RUN/stdin9/\$\$"
exec "\$r" "\$@"
EOF
cp -p "$B9/aos" "$H9/bin/aos"
mk9() { printf '#!/bin/sh\n%s\n' "$2" > "$1" && chmod +x "$1"; }
mk9 "$RUN/agent9" "[ \"\$1\" = src ] && { echo 'a line before'; echo '$SRC9'; exit 0; }; echo 'error: unknown call'; exit 1"
mk9 "$RUN/agent9-nosrc" "[ \"\$1\" = src ] && { echo; exit 0; }; exit 1"
mk9 "$RUN/agent9-slow" "sleep 30"
mk9 "$RUN/kernel9" "echo 'error: kernel: unknown call'; exit 1"
mk9 "$RUN/kernel9-agent" "[ \"\$1 \$2\" = 'agent status' ] && { echo idle; exit 0; }; exit 1"
chmod +x "$B9/aos" "$H9/bin/aos" || exit 1
printf 'wf/ws/p9/notes.md\n' > "$SRC9/notes_path"
NOTE9="Your own notes are $T/wf/ws/p9/notes.md; read them now, before anything else."
# PATH 裡拿掉真的 aos（裝過 proto9 的機器會有），結果才不看機器
NOAC=$(printf '%s\n' "$PATH" | tr ':' '\n' | while read -r d; do [ -n "$d" ] && [ ! -x "$d/aos" ] && printf '%s:' "$d"; done)
NOAC=${NOAC%:}
run9() { printf '{"source":"compact"}\n' | run PATH="$B9:$NOAC" "$@"; }

OUT_P1="$RUN/out-p9-top.txt"
run9 AOS_AGENT_SELF="$RUN/agent9" > "$OUT_P1" 2>&1
check "proto9 top level: exit 0" test $? = 0
check "proto9 top level: HANDOFF first entry pasted" grep -qxF -- '上層的祕密內文。' "$OUT_P1"
check "proto9 top level: notes section names the agent" grep -qxF -- "===== your own notes (you are the aos agent $RUN/agent9) =====" "$OUT_P1"
check "proto9 top level: relative notes_path joined to the repo root" grep -qxF -- "$NOTE9" "$OUT_P1"
check "proto9 top level: no subagent sentence" bash -c "! grep -qF 'not yours' '$OUT_P1'"
check "proto9: aos got no stdin (the hook's JSON stays out)" bash -c "[ -n \"\$(ls '$RUN/stdin9')\" ] && ! find '$RUN/stdin9' -type f -size +0 | grep -q ."
STRIP9="$RUN/out-p9-top-stripped.txt"
awk '
    { line[NR] = $0 }
    /^===== your own notes / && !h { h = NR }
    END { for (i = 1; i <= NR; i++) if (!(h && i >= h - 1 && i <= h + 1) && i != 2) print line[i] }
' "$OUT_P1" > "$STRIP9"
check "proto9 top level: old output kept, only the notes line on top and the notes section are new" cmp -s "$OUT_NG" "$STRIP9"
# 12-13: the output is tens of KB and a screen keeps only its first lines, so the notes line is also line 2
check "proto9 top level: line 2 names the notes" bash -c "sed -n 2p '$OUT_P1' | grep -qF -- '$NOTE9'"
check "proto9 subagent-less run without an agent: line 2 stays empty" bash -c "[ -z \"\$(sed -n 2p '$OUT_NG')\" ]"

OUT_P2="$RUN/out-p9-kernel.txt"
run9 AOS_AGENT_SELF="$RUN/agent9" AOS_KERNEL="$RUN/kernel9" > "$OUT_P2" 2>&1
check "proto9: AOS_KERNEL that is not an agent → top level" cmp -s "$OUT_P1" "$OUT_P2"

OUT_P3="$RUN/out-p9-sub.txt"
run9 AOS_AGENT_SELF="$RUN/agent9" AOS_KERNEL="$RUN/kernel9-agent" > "$OUT_P3" 2>&1
check "proto9 subagent: exit 0" test $? = 0
check "proto9 subagent: HANDOFF not pasted" bash -c "! grep -qF '上層的祕密內文' '$OUT_P3'"
check "proto9 subagent: says it is the parent's" grep -qxF -- "wf/HANDOFF.md (and wf/progress.json) is your parent's handoff, not yours (you are the aos agent $RUN/agent9; your parent is the agent $RUN/kernel9-agent)." "$OUT_P3"
check "proto9 subagent: points to its notes" grep -qxF -- "$NOTE9" "$OUT_P3"
check "proto9 subagent: no separate notes section" bash -c "! grep -qF '===== your own notes' '$OUT_P3'"
check "proto9 subagent: user.md still pasted" grep -qxF -- '# user 測試' "$OUT_P3"

OUT_P4="$RUN/out-p9-over-proto8.txt"
run9 AOS_AGENT_SELF="$RUN/agent9" AOS_PARENT_STACK=/x/parent AOS_STACK="$S" AOS_WS=/w > "$OUT_P4" 2>&1
check "proto9 wins over AOS_PARENT_STACK/AOS_STACK" cmp -s "$OUT_P1" "$OUT_P4"

OUT_P5="$RUN/out-p9-empty.txt"
run9 AOS_AGENT_SELF= AOS_STACK="$S" AOS_WS=/w > "$OUT_P5" 2>&1
check "empty AOS_AGENT_SELF: old output unchanged" cmp -s "$OUT_NG" "$OUT_P5"

printf '  /abs/p9 notes.md  ' > "$SRC9/notes_path"
OUT_P6="$RUN/out-p9-abs.txt"
run9 AOS_AGENT_SELF="$RUN/agent9" > "$OUT_P6" 2>&1
check "proto9: absolute notes_path kept as is" grep -qxF -- 'Your own notes are /abs/p9 notes.md; read them now, before anything else.' "$OUT_P6"

GENERIC9='Your own notes are the file your system text names; read them now, before anything else.'
rm -f "$SRC9/notes_path"
OUT_P7="$RUN/out-p9-nonotes.txt"
run9 AOS_AGENT_SELF="$RUN/agent9" > "$OUT_P7" 2>&1
check "proto9: no notes_path in the source folder → system text" grep -qxF -- "$GENERIC9" "$OUT_P7"
printf 'wf/ws/p9/notes.md\n' > "$SRC9/notes_path"

OUT_P8="$RUN/out-p9-nosrc.txt"
run9 AOS_AGENT_SELF="$RUN/agent9-nosrc" > "$OUT_P8" 2>&1
check "proto9: empty src → system text" grep -qxF -- "$GENERIC9" "$OUT_P8"

OUT_P9="$RUN/out-p9-home.txt"
printf '' | run PATH="$NOAC" AOS_HOME="$H9" AOS_AGENT_SELF="$RUN/agent9" > "$OUT_P9" 2>&1
check "proto9: aos found in \$AOS_HOME/bin when not on PATH" grep -qxF -- "$NOTE9" "$OUT_P9"

# $AOS_HOME/bin/aos 先於 PATH 上的 aos：PATH 上放一支一律失敗的 aos
BX="$RUN/binx"; mkdir -p "$BX" && mk9 "$BX/aos" "exit 1"
OUT_P9B="$RUN/out-p9-home-first.txt"
printf '' | run PATH="$BX:$NOAC" AOS_HOME="$H9" AOS_AGENT_SELF="$RUN/agent9" > "$OUT_P9B" 2>&1
check "proto9: \$AOS_HOME/bin/aos wins over aos on PATH" grep -qxF -- "$NOTE9" "$OUT_P9B"

OUT_P10="$RUN/out-p9-noaos.txt"
printf '' | run PATH="$NOAC" AOS_AGENT_SELF="$RUN/agent9" AOS_KERNEL="$RUN/kernel9-agent" > "$OUT_P10" 2>&1
check "proto9 without aos: exit 0" test $? = 0
check "proto9 without aos: system text, HANDOFF pasted" bash -c "grep -qxF -- '$GENERIC9' '$OUT_P10' && grep -qxF -- '上層的祕密內文。' '$OUT_P10'"

OUT_P11="$RUN/out-p9-slow.txt"
t0=$(date +%s)
run9 AOS_AGENT_SELF="$RUN/agent9-slow" > "$OUT_P11" 2>&1
rc=$?; t1=$(date +%s)
check "proto9, src call hangs: exit 0 within 15 s" test $rc = 0 -a $((t1 - t0)) -lt 15
check "proto9, src call hangs: system text" grep -qxF -- "$GENERIC9" "$OUT_P11"

# git 樹：讀到哪記在 proto9 筆記檔同一夾
printf 'wf/ws/eca-aos/p9kid/notes.md\n' > "$SRC9/notes_path"
OUT_P12="$RUN/out-p9-user.txt"
printf '' | env -i PATH="$B9:$NOAC" HOME="$HOME" GIT_CEILING_DIRECTORIES="$RUN" AOS_AGENT_SELF="$RUN/agent9" sh "$G/wf/tools/compact_reload.sh" > "$OUT_P12" 2>&1
check "proto9: notes in the git tree" grep -qxF -- "Your own notes are $G/wf/ws/eca-aos/p9kid/notes.md; read them now, before anything else." "$OUT_P12"
check "proto9: seen record lives next to its notes" grep -qxF -- "No seen record at $G/wf/ws/eca-aos/p9kid/user-seen.json (or it has no \"commit\"); look with: git log --name-only -- wf/user" "$OUT_P12"
echo
echo "run folder: $RUN"
echo "PASS $PASS  FAIL $FAIL"
[ $FAIL = 0 ]
