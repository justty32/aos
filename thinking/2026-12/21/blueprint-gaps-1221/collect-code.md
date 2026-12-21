這檔是 blueprint-gaps-1221 的資料收集：`proto9/tool/blueprint/` 現有程式的事實（只記事實、不提設計；讀的是 12-21 工作樹，tool/blueprint 與 blueprints 沒有未提交的改動）。
縮寫：bp=aos_blueprint.py、run=aos_blueprint_run.py、src=aos_blueprint_src.py、rd=aos_blueprint_read.py、cli=aos-blueprint（皆在 proto9/tool/blueprint/）。

## 1. 資料模型（bp）
- frozen dataclass：`Ref(proc_ids: tuple)` bp:35；`Src(name, base, system=None, llm=None, tools_add={}, tools_rm=(), hooks_add={}, hooks_rm=(), ext_add={}, ext_rm={})` bp:41-52；`Proc(target(str|Src), cwd=None, env=(), env_set={}, ext_add={}, ext_rm={}, procs={})` bp:56-64；`Blueprint(procs: dict id->Proc)` bp:68。無參數／var／mail／timer／goal。
- `proc(target, *, cwd, env, env_set, ext_add, ext_rm, procs)` bp:157-181：路徑絕對或 `$AOS_HOME`（cwd 只許絕對）；env/env_set 名合法、互斥、非保留，值單行非 `~`／`~/` 開頭或 Ref；ext 同級 add/rm 互斥。id 合 `^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}$`、忽略大小寫不重複（bp:184-195）。錯誤 `BlueprintError(ValueError)`。
- `src(name, base, *, system, llm, tools_add, tools_rm, hooks_add, hooks_rm, ext_add, ext_rm)` bp:127-154：驗名、路徑、型別、llm 單行非空及 add/rm 互斥。`ref(path)` bp:120 驗各段；`blueprint(procs)` bp:198 登記到 `_recorded`。
- `load(path)` bp:212-235：清 `_recorded`，`runpy.run_path(abspath(path), run_name='__blueprint__')`；無 init_globals、不改 sys.argv。`from aos_blueprint import …` 靠 cli:22 的 `sys.path.insert(0, 所在夾)`。回 `(Blueprint, '')` 或 `(None, why)`；須呼叫 blueprint() 一次。`check_refs` 驗起動順序及存在（bp:238），`check_srcs` 防同名異內容（bp:255）。cli:79-83 印 why 到 stderr；OK 0、STOPPED 1、BAD 2（cli:29）。

## 2. show／build
- cli:40-55：`show|build <bp.py> <root> [--src dir]`、`read <root>`；位置參數非空、不以 `-` 開頭，拒 `--var`。AOS_HOME 須絕對（cli:67-70）；show 有 Src 無 `--src` 退 2。
- show（run:110-119）不查磁碟；列 src，再依 dict 順序深度優先列 exec、ext_add、ext_rm。team.py（AOS_HOME=/H、root=/R、--src /S）：
```
write /S/clerk from $AOS_HOME/src/fsm-text: system, agent ext +image
aos req /R kernel exec --name work --cwd /home/you/repo/x /H/src/kernel
aos req /R/kernel/procs/work kernel exec --name main --cwd /home/you/repo/x --env CLAUDE_CONFIG_DIR=... /H/src/eca-claude
aos req /R/kernel/procs/work/kernel/procs/main ext add kernel
aos req /R/kernel/procs/work kernel exec --name chore --cwd /home/you/repo/x --env AOS_LLM_KERNEL=... /S/clerk
```
- exec argv（run:82-87）：`['req', k, 'kernel','exec','--name',id] + (['--cwd',cwd]) + env_words + [target]`。env_words（run:71-79）：`--env NAME=值`，env 先於 env_set；Ref 用 `root_of(root, ref.proc_ids)`，其餘 show 用 `...`、build 用真值。ext argv（run:90-93）：`['req', x] + level.split('/')（'.' 則無） + ['ext', 'add'|'rm', name]`，如 `aos req X agent ext add image`。`aos req` 用 `[$AOS_HOME/bin/aos]+words`；逾時回 (124,'no answer in 60 s')（run:24-31）。
- check（run:122-152）：根 `kernel ls -j`，不答提示 `the root kernel does not answer; start it with aos-boot …`；驗 aos、src 路徑及權限、target 及斷鏈、cwd、env。有錯印 `N problem(s); nothing was done`，退 2。
- build（run:182-235）：`bsrc.make` 印 done/there/differs；`<--src>/<name>` 暫存後 rename，已在只比（src:76-89）。`_level` 用 `aos req k kernel ls -j` 按 id 索引 JSON（spec/proc/kernel/ls.md:31-41）。缺 id 查殘留夾及 `_refs_built` 後 `aos exec…`，成功記 started；stopped／sleeping 提示 `aos req k kernel start id`；已跑印 there，再 `_differs`（run:246）。異 proc 記 left，略過 ext、子樹。
- `_ext`（run:270）讀 `X/(level/)meta.json`：已 add／rm 印 there；舊 proc 不 rm、不補 ext-deleted；其餘送 ext，再遞迴。`Stop`（run:20）：ls/exec/ext 失敗、殘留夾、未跑、ref 未建；cli:99-101 印 stderr 退 1，寫 src 失敗同碼。cli:105 用 `eca_notes`（run:294-297）：`note: <x> carries eca: attach once and answer its first question: aos exec <x> eca open -a`。

## 3. id 與根路徑
id 為 dict key 與 `kernel exec --name` 值。`root_of(root, ids)`（bp:290）逐級加 `kernel/procs/id`；`('work','main')` → `<root>/kernel/procs/work/kernel/procs/main`。父根：`root_of(root, ids[:-1])`。

## 4. 有沒有記「建了什麼」
無持久標記；只有 started 與 stdout。`kernel ls -j` 的 kind=='add' 或 normpath(target) 不同即非同一隻（Src 展成 `<--src>/<name>`）；cwd、env 名異只報 differs。

## 5. read（rd）
每層 `kernel ls -j`，讀 `X/meta.json`、`X/<level>/meta.json` 的 ext、ext-added、ext-deleted；看 `<target>/agent/llm*` 首行辨 `eca-llm claude`（rd:113-137）。不讀 env 值，不輸出 env_set、ref、src()。kind==add 寫註解；非 running 且帶 kernel 報 `not read: …`、退 1。節錄（rd:27-77，未實跑）：
```
"""Read back from /R by aos-blueprint read; env values come from the shell that builds it."""
from aos_blueprint import blueprint, proc
```

## 6. 檔案大小（上限 900 行、24576 B）
| 檔 | 行 | bytes | 離上限（行／B） |
|---|---|---|---|
| aos-blueprint | 111 | 4812 | 789／19764 |
| aos_blueprint.py | 292 | 14248 | 608／10328 |
| aos_blueprint_run.py | 297 | 14327 | 603／10249 |
| aos_blueprint_src.py | 269 | 12110 | 631／12466 |
| aos_blueprint_read.py | 156 | 7975 | 744／16601 |
README.md 28 行 1846 B；docs/01 29 行 1850 B；docs/02 12 行 3492 B。逾 4 KB 按 `##` 拆 docs/。proto9/blueprints/example/：minimal.py、team.py（src('clerk')）、llm-kernel.py（`env_set={'AOS_LLM_KERNEL': ref('llm')}`）；均固定 `WORK='/home/you/repo/x'`。

## 7. 測試 harness
- `proto9/test/decl/lib.sh`：`init NAME HOME WORK`（lib.sh:5-8）設 NAME H W，W 須在 `~/aos/scratch/`；`t NAME RC STDOUT STDERR CMD...`（lib.sh:10-21）比對 rc/stdout/stderr 全等，stderr 到 `$W/.err`；`finish`（lib.sh:22）印 `NAME: P pass, F fail`，fail 則非零。
- 自行起樹（base/agent-cli.sh:5-15、mail/mail.sh:5-15）：`. "$HERE/../decl/lib.sh"; init NAME "$1" "$2"; rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W"); R=$W/r; trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT; out=$(aos-boot "$R" 2>&1) || die boot "$out"; R=$(realpath "$R")`，再 `aos req "$R" kernel exec --name a1 --log log.txt "$H/src/fsm-text"`，等 `aos req "$X" agent status`。各自定義 `die`、`chk NAME REGEX GOT`、`ok`；fit/fitlib.sh:29/35 另有 boot/shutdown。
- base/agent-cli.sh:9,15,17（trap aos-shutdown、aos-boot、kernel exec fsm-text）；base/kernel-race.sh:8-15,26（aos-shutdown＋kill -9）；mail/mail.sh:9,15,18（兩個 src/human）；ns/proc.sh:11-12,19（清 pid 再 aos-shutdown）。
- test/run（HEAD run:8-14）：`('blueprint-link', 'base/blueprint-link.sh')`；無 `/` 的腳本在 test/decl/，其餘相對 test/。先 `rm -rf <work>/<name>`，以 `[腳本, home, work/name]` 跑；清 `AOS_*`、設 `AOS_HOME=home`、PATH 前置 home/bin、逾時 1800 s、stdin /dev/null；找 `^(\S+): (\d+) pass, (\d+) fail$`，缺則 1 fail。`--only 名…` 篩選；test/README.md:70 有表。
- blueprint-link.sh 用 `PYTHONPATH=tool/blueprint python3 -` 測 `src(...)`／`make()`：made→same、外部 sha256 不變、副本 agent 是真夾、tools_rm 已移除。不起 kernel、不走 `aos-blueprint` CLI。

未確定：cli:52 是否也擋未來旗標。
