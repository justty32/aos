#!/bin/sh
# compact 後重讀：Claude Code SessionStart（matcher=compact）hook 呼叫，stdout 會進 compact 後的上下文。
# 輸出：使用者偏好全文（wf/workflows/common/user.md 入口＋user/ 底下所有分檔）＋最新一條 compact 交接（wf/HANDOFF.md 第一個「## 」段）＋提醒。
# HANDOFF.md 沒有條目時，改印 wf/progress.json 的 open 條目（一條兩行：狀態｜標題：現況，下一行細節連結）。從任何 cwd 都能跑。
# what／next 寫成 {"$ref": "progress/x.md"}（路徑從 wf/ 算）時，印那份 md 的第一行加全文路徑，不印全文。
# what／next 寫成字串陣列（一句一個元素）時，接回一行印。
# subagent（AOS_PARENT_STACK 不是空的）不貼 HANDOFF／progress（那是上層的），改印一句指向自己的筆記（$AOS_STACK/notes_path）；user.md 照貼。
# 最後印 wf/user（使用者專屬區）還沒讀的檔名、不印全文：還沒交的改動，加上「上次讀到的 commit」之後交過的；讀到哪記在 agent 自己地盤的 user-seen.json
# （筆記檔 notes_path 同一夾；頂層沒有 notes_path 就用 wf/ws/eca-aos/）。沒有 wf/user 夾或不是 git 工作樹就整段不印。
# proto9 的 agent（AOS_AGENT_SELF 不是空的，優先於上面 proto8 那兩條）：用 aos req 問它 src 拿原始碼夾，筆記路徑是那夾的 notes_path 一行
# （相對路徑從 repo 根算）；AOS_KERNEL 答得了 agent status（它是一隻 agent）就算下屬，不貼 HANDOFF／progress；不是下屬照貼，後面多印一段筆記。
# 兩次 aos req 各限 5 秒、stdin 給 /dev/null；找不到 aos（$AOS_HOME/bin 或 PATH）或問不到，就改叫它看系統文字。
root="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
user="$root/wf/workflows/common/user.md"
handoff="$root/wf/HANDOFF.md"
progress="$root/wf/progress.json"

# progress.json 的 open 條目印成人讀的幾行；沒有 python3 就整份照印
print_progress() {
    if command -v python3 >/dev/null 2>&1; then
        python3 - "$1" <<'PY'
import json, os, sys
base = os.path.dirname(os.path.abspath(sys.argv[1]))
root = os.path.dirname(base)
def text(v):
    # {"$ref": "progress/x.md"} -> first line of that file + where the full text is
    # a list of one-line strings (one sentence each) -> joined back into one line
    if isinstance(v, list) and all(isinstance(x, str) for x in v):
        return "".join(v)
    if not (isinstance(v, dict) and isinstance(v.get("$ref"), str)):
        return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    path = os.path.normpath(os.path.join(base, v["$ref"].split("#", 1)[0]))
    shown = os.path.relpath(path, root)
    try:
        with open(path, encoding="utf-8") as f:
            first = f.readline().strip().lstrip("#").strip()
    except OSError:
        return f"(missing: {shown})"
    return f"{first} (full text: {shown})"
d = json.load(open(sys.argv[1], encoding="utf-8")).get("open", {})
if not d:
    print("(no open entries)")
for k, e in d.items():
    flow = f" [{e['flow']}]" if e.get("flow") else ""
    print(f"- {e.get('status', '')}｜{e.get('title', k)}{flow}：{text(e.get('what', ''))}")
    if e.get("next"):
        print(f"  next: {text(e['next'])}")
    if e.get("see"):
        print(f"  see: {'、'.join(e['see'])}")
PY
    else
        cat "$1"
    fi
}

# 印第一個「## 」標題起、到下一個「## 」之前的段落；$2 有給就只找標題等於它的那段
first_section() {
    awk -v want="$2" '
        /^## / { if (on) exit; if (want == "" || $0 == want) on = 1 }
        on { print }
    ' "$1"
}

entry=""
[ -f "$handoff" ] && entry=$(first_section "$handoff")
# 自己的筆記：$AOS_STACK/notes_path 一行，相對路徑從 $AOS_WS 算（subagent 那段與 wf/user 那段都用）
notes=""
nf="${AOS_STACK:+$AOS_STACK/notes_path}"
[ -n "$nf" ] && [ -f "$nf" ] && notes=$(sed -n '1{s/^[[:space:]]*//;s/[[:space:]]*$//;p;}' "$nf")
case "$notes" in
    ""|/*) ;;
    *) notes="${AOS_WS:-$root}/$notes" ;;
esac
# proto9 的 agent：筆記從原始碼夾的 notes_path 找；下屬看 AOS_KERNEL 是不是一隻 agent
agent9="${AOS_AGENT_SELF:-}"
sub9=""
src9=""
if [ -n "$agent9" ]; then
    notes=""
    call9=""
    if [ -n "${AOS_HOME:-}" ] && [ -x "$AOS_HOME/bin/aos" ]; then
        call9="$AOS_HOME/bin/aos"
    elif command -v aos >/dev/null 2>&1; then
        call9=aos
    fi
    if [ -n "$call9" ] && command -v timeout >/dev/null 2>&1; then
        # 「X src」的 stdout 最後一行是原始碼位置（proc 第3條）；不是資料夾就當沒有
        src9=$(timeout -k 1 5 "$call9" req "$agent9" src </dev/null 2>/dev/null | tail -n 1)
        [ -n "$src9" ] && [ -d "$src9" ] || src9=""
        if [ -n "$src9" ] && [ -f "$src9/notes_path" ]; then
            notes=$(sed -n '1{s/^[[:space:]]*//;s/[[:space:]]*$//;p;}' "$src9/notes_path")
            case "$notes" in
                ""|/*) ;;
                *) notes="$root/$notes" ;;
            esac
        fi
        if [ -n "${AOS_KERNEL:-}" ] && timeout -k 1 5 "$call9" req "$AOS_KERNEL" agent status </dev/null >/dev/null 2>&1; then
            sub9=1
        fi
    fi
fi

echo "compact 後重讀：以下是使用者偏好與最近的交接"
# proto9 的 agent：筆記那一行先印在最上面（12-13：整段輸出幾十 KB，畫面只留開頭約 2 KB，其餘存成檔；原本只印在最後，進不到眼前）
if [ -n "$agent9" ]; then
    if [ -n "$notes" ]; then
        echo "Your own notes are $notes; read them now, before anything else. (This output is long and may be cut off after its first lines: the rest is the user's preferences in full, wf/workflows/common/user.md, and the latest handoff.)"
    else
        echo "Your own notes are the file your system text names; read them now, before anything else. (This output is long and may be cut off after its first lines: the rest is the user's preferences in full, wf/workflows/common/user.md, and the latest handoff.)"
    fi
fi
echo
echo "===== wf/workflows/common/user.md ====="
if [ -f "$user" ]; then cat "$user"; else echo "（找不到 $user）"; fi
# user.md 已拆成 user/NN-*.md 分檔（逐字），入口只留前言與目錄，所以分檔也要讀回
for part in "${user%.md}"/*.md; do
    [ -f "$part" ] || continue
    echo
    echo "===== wf/workflows/common/user/$(basename "$part") ====="
    cat "$part"
done
echo

if [ -n "$sub9" ]; then
    # proto9 的下屬：HANDOFF 與 progress 是上層的，不貼；改指向自己的筆記
    echo "===== wf/HANDOFF.md left out: you are a subagent ====="
    echo "wf/HANDOFF.md (and wf/progress.json) is your parent's handoff, not yours (you are the aos agent $agent9; your parent is the agent $AOS_KERNEL)."
    if [ -n "$notes" ]; then
        echo "Your own notes are $notes; read them now, before anything else."
    else
        echo "Your own notes are the file your system text names; read them now, before anything else."
    fi
elif [ -z "$agent9" ] && [ -n "${AOS_PARENT_STACK:-}" ]; then
    # subagent：HANDOFF 與 progress 是上層的，不貼；改指向自己的筆記
    echo "===== wf/HANDOFF.md left out: you are a subagent ====="
    echo "wf/HANDOFF.md (and wf/progress.json) is your parent's handoff, not yours (your parent's stack is $AOS_PARENT_STACK)."
    if [ -n "$notes" ]; then
        echo "Your own notes are $notes; read them now, before anything else."
    else
        echo "Your own notes are the file your system text names; read them now, before anything else."
    fi
elif [ -n "$entry" ]; then
    echo "===== 最新 compact 交接（wf/HANDOFF.md 第一條）====="
    printf '%s\n' "$entry"
else
    echo "===== wf/HANDOFF.md 沒有交接條目，改看 wf/progress.json 的 open 條目 ====="
    if [ -f "$progress" ]; then print_progress "$progress"; else echo "（找不到 $progress）"; fi
fi
# proto9 的 agent、不是下屬：HANDOFF 照上面貼，這裡再指向自己的筆記
if [ -n "$agent9" ] && [ -z "$sub9" ]; then
    echo
    echo "===== your own notes (you are the aos agent $agent9) ====="
    if [ -n "$notes" ]; then
        echo "Your own notes are $notes; read them now, before anything else."
    else
        echo "Your own notes are the file your system text names; read them now, before anything else."
    fi
fi

# wf/user：只印檔名（使用者 11-22 待裁第 4 題 b）
print_user_zone() {
    git -C "$root" rev-parse --is-inside-work-tree >/dev/null 2>&1 || return 0
    if [ -n "$notes" ]; then seen="$(dirname "$notes")/user-seen.json"; else seen="$root/wf/ws/eca-aos/user-seen.json"; fi
    echo
    echo "===== wf/user (the user's own folder): file names only, read the ones you have not read ====="
    # GIT_OPTIONAL_LOCKS=0：status 不順手寫回 .git/index，不跟 commit-request 搶 index.lock
    changed=$(GIT_OPTIONAL_LOCKS=0 git -C "$root" -c core.quotePath=false status --porcelain --untracked-files=all -- wf/user 2>/dev/null)
    if [ -n "$changed" ]; then
        echo "Not committed yet:"
        printf '%s\n' "$changed" | sed 's/^/  /'
    fi
    commit=""
    [ -f "$seen" ] && commit=$(sed -n 's/.*"commit"[[:space:]]*:[[:space:]]*"\([0-9a-f]\{7,40\}\)".*/\1/p' "$seen" | head -n 1)
    if [ -z "$commit" ]; then
        echo "No seen record at $seen (or it has no \"commit\"); look with: git log --name-only -- wf/user"
    elif ! git -C "$root" cat-file -e "$commit^{commit}" 2>/dev/null; then
        echo "Seen record $seen names commit $commit, which is not in this repo; look with: git log --name-only -- wf/user"
    else
        since=$(git -C "$root" -c core.quotePath=false log --format= --name-only "$commit..HEAD" -- wf/user 2>/dev/null | sed '/^$/d' | sort -u)
        if [ -n "$since" ]; then
            echo "Committed since your last read ($commit):"
            printf '%s\n' "$since" | sed 's/^/  /'
        elif [ -z "$changed" ]; then
            echo "Nothing new since your last read ($commit)."
        fi
    fi
    echo "After reading, write the HEAD commit into $seen."
}
[ -d "$root/wf/user" ] && print_user_zone

echo
echo "提醒：設計題先讀相關 NORMS／CONCEPTS 再回答；說「已寫進」前先查。開場三軸（信、progress.json、wf/user）照 AGENTS.md。"
