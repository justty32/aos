盤點（原樣抄本）的分檔：0. home 本身已可搬、1. 四種：誰寫、誰讀。

← [入口](../盤點.md)｜涵蓋：0. home 本身已可搬、1. 四種：誰寫、誰讀｜下一份 [02-其餘絕對路徑-互指-規範](02-其餘絕對路徑-互指-規範.md)

## 0. home 本身已可搬

`install/install:3-4` 註明「links made here are relative and stay inside the tree, so the tree can be moved」；
`~/aos9/home/src/eca-claude/.exec -> ../../lib/agent-1207/agent-src`、tools 十條都是 `../../../../tool/base/...`、`agent/llm` 第一個字是 `../../../lib/agent-1207/eca-llm`（`A/agentsrc.py:27` 照 S/agent 解）。
llm kernel 的 conf.json 也是相對路徑（install/install:116-124，洞 161，`A/docs/各輪紀錄.md:179`）。程式自己用 `realpath(__file__)` 找自己（`A/agentbase.py:7`、`A/ecalib.py:10`、`A/kernns.py:7`、`A/maildoor.py:8`、`A/aospath.py`）。
問題全在 run（與 mnt）裡記下來的東西。

## 1. 四種：誰寫、誰讀

### ① 18 條 `.exec` 連結（9 條 `X/eca/.exec`、9 條 `X/agent/mail/.exec`；全部指 `~/aos9/home/lib/agent-1207/{eca-attach,mail-exec}`）

值的來源：`HERE = dirname(realpath(__file__))` → `MAIL_EXEC`（`A/agentbase.py:29`、`A/kernns.py:266`）、`ECA_ATTACH`（`A/ecalib.py:12`）。

| 寫 | 檔:行 | 何時 |
|---|---|---|
| mail/.exec | `A/agentbase.py:219-231` place_mail_exec（`os.symlink` 在 :229） | agent 每次起來（`A/agent.py:244`） |
| mail/.exec | `A/kernns.py:269-303`（`os.symlink` 在 :302） | 關進 namespace 的 proc 起來前 |
| eca/.exec | `A/ecalib.py:21-29` eca_dir（`os.symlink` 在 :28） | eca agent 起來（`A/agent.py:246-247`），以及每次呼 eca_dir（mcp_argv 等） |

三處都是「`readlink == 期望值` 才留，否則砍掉重做」（`A/agentbase.py:224`、`A/ecalib.py:25`、`A/kernns.py:296`）→ **重起後自己會改成新位置**；停著的那段時間是斷的。

| 讀 | 檔:行 |
|---|---|
| eca/.exec 被跑（`aos exec X/eca`） | 一般的找 metatable：`aos/aosmt.py:184-192` exec_target → find_mt；`aos/aosops.py:200` |
| mail/.exec | 現在寄信走 mail door（`A/mailput.py:118-142` put_to，在寄件人的行程裡做，不跑 .exec）；只有舊路 `A/mailput.py:145-171` old_put 會 `readlink`，且只看 basename 是不是 `mail-exec`（:158-162），不跑它 |
| namespace 綁連結 | `A/kernns.py:172-185`（看 door/.exec）、`:215`、`:235`（`--symlink readlink(p) p`，連結鏈照原樣搬進 namespace） |

附：`X/agent/mail/door/.exec`（9 份）是**一般檔**（zipapp，`A/maildoor.py:51-75`、`A/kernns.py:280-294` 寫），解開看過裡面 5 個模組都不含 `/home/`、`aos9`；9 份 md5 相同。`X/agent/state -> status`（9 條）是相對連結。

### ② 3 份 kernel `registry.json`

| 鍵 | 形狀 | 數量 |
|---|---|---|
| `<proc>.target` | HOME（`~/aos9/home/src/{kernel,eca-claude}`） | 11 |
| `<proc>.target` | 外面（`~/webchat-maigpt`） | 1 |
| `<proc>.cwd` | `~/aos9`（樹根本身，eca-claude） | 1 |
| `<proc>.cwd` | `~/repo/aos` | 3 |
| `<proc>.env.CLAUDE_CONFIG_DIR` | 外面（`~/.claude-alt`） | 1 |

| 寫 | 檔:行 |
|---|---|
| exec：target 必須絕對（`A/kerncalls.py:85` path_check），`target = normpath(a.target)` :103，存進 procs :112；cwd :89-95 | |
| add：:146-155（`kind add` 還在 `K/kernel/procs/<id>` 做一條絕對連結 :155；現在 run 裡沒有這種） | |
| 落檔：`A/kernlib.py:126` save → `A/kernreg.py:113-` save（KEPT 鍵 :4） | |
| 值是誰給的：下 `kernel exec <target>` 的人或 agent（規範 kernel 第9條要絕對路徑） | |

| 讀 | 檔:行 |
|---|---|
| kernel 起來讀回 | `A/kernreg.py:68-` read（`A/kernlib.py:129` load） |
| start／wake 起 proc | `A/kernlib.py:198`（exec_of(target)，找不到就 NOT_RUN :201）、:212、:235（cwd） |
| stop 一隻 add 的 | `A/kernlib.py:311` |
| ls | `A/kerncalls.py:188` |

**不會自己修**：registry 不重寫，換位置後 wake 會「cannot start」。

### ③ 9 份 agent `save.json`

| 鍵 | 形狀 | 數量 |
|---|---|---|
| `llm[0]` | HOME（lib/agent-1207/eca-llm） | 9 |
| `tools.*` | HOME（src/eca-claude/agent/tools/*） | 90 |
| `hooks.new_mail.mail_notify.target` | HOME | 9 |
| `history[].from`、`mail.box[].letter.from/to` | RUN（信箱位址） | 70＋59＋59 |
| `history[].text`、`mail.box[].letter.text` 內文夾著 RUN 路徑 | 內文，未讀 | 67＋4 |

寫：
- 第一次的值從原始碼夾 S 來：S＝`abspath(dirname(argv[0]))`（`A/agent-src:12`，argv[0] 就是 registry 的 target/.exec，不跟連結）；`A/agentsrc.py:27`（llm，相對的照 S/agent 解成絕對）、`:51`（tools＝join(S/agent/tools, 名)）、`:80`（hooks target）。
- 套用 `A/agent.py:232` apply_source，接著 `:236` restore：**save.json 有的鍵蓋過原始碼的預設**（SAVED 含 llm、tools、hooks：`A/agent.py:83`，`:130-133`）。
- 存檔 `A/agent.py:101-118`。
- 執行中改：`A/agentcalls.py:172-179`（llm set，要絕對）、`A/agenttools.py:211-227`（tools add，要絕對）、`A/agenthook.py:157-168`（hook add，要絕對）。

讀：`A/agentround.py:127,147`（跑 llm）、`A/agentext.py:101,248`、`A/agenteca.py:109,114`、`A/agentwca.py:22`、`A/agentcalls.py:165`（印 llm）、`A/agenttools.py:85,119`（叫工具）、`A/agenthook.py:59`（跑 hook）。

**不會自己修**：重起時 restore 把舊絕對路徑蓋回來。

### ④ `mcp.json`（9）、`a2a/settings.json`（5）

| 檔 | 寫 | 內容形狀 |
|---|---|---|
| `X/eca/mcp.json` | `A/ecalib.py:78-87` mcp_argv（`AOS_MCP` :11），每次叫 claude 前（呼叫點 `A/ecalib.py:177,182,195,219,224,230`）；codex 走命令列 :92、pi 寫 `pi-aos-mcp.mjs` :95-99 | command＝HOME（aos-mcp），args[0]＝RUN（X 自己的根） |
| `X/eca/a2a/settings.json` | `A/ecaa2a.py:93-107` write_settings（HOOK 等 :12-17），`A/agenteca.py:237`；`screen-settings.json` 由 :110-123、`A/agenteca.py:241` | 8 條 hook command，每條夾 HOME（hook 程式）＋RUN（X 根） |

讀：Claude Code 本身（`--mcp-config`、`--settings`）。root 是 agent 起來時的 `abspath(AOS_PROC_SELF)`（`A/agent.py:219`）。**每次用前重寫 → 自己會修**。

