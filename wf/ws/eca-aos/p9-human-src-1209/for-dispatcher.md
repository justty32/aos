線 p9-human-src-1209 回報：把「人當一隻 agent」收進安裝程式（`src/human`、`human-llm`、`hu`），補測試、使用指南第 11 節、文件；修了 mail-exec 在 stdin 開著時 abort 的坑。

# p9-human-src-1209：安裝程式多帶 `src/human`

← [eca-aos](../README.md)｜上一條線：[p9-human-agent-1209](../p9-human-agent-1209/for-dispatcher.md)｜出處：使用者 12-09 第 303、304、307 段（`proto9/spec/aos-原話/第300段起.md`）

## 結論

- `aoscall $K kernel exec $AOS_HOME/src/human` 起一隻 id `human` 的 agent：沒有模型，`agent/llm` 是樹裡的 `human-llm --mode ack`。別人 ask 它**馬上回一句固定的英文**（頂層定的，見下）；`hu mode park` 一行切成「擱著等人答」。
- 原型多了 `defs/human/`（安裝靠 defs 的迴圈變成 `src/human`，**`install` 一行沒改**）、`human-llm`、`hu`（裝好在 `$AOS_HOME/lib/agent-1207/`，不進 `bin/`，所以 `bin/` 支數不變）。
- 測試：`install/test.sh` 新第 7 節（另檔 `install/test-human.sh`，21 項）。三套數字見「測試」。
- 使用指南加第 11 節「你自己當一隻 agent」，小抄改第 12 節；桌面那份 `cmp` 相同。
- 規範夾 `proto9/spec/`、`proto9/user-advice/` 沒動。

## 人實際要打的（kernel main 是 aos9-up 起的那個）

```sh
K=~/aos9/run/main; aoscall $K kernel exec $AOS_HOME/src/human     # 印 human
X=$K/kernel/procs/human
aoscall $X agent mail ls --new                                    # 看新信
aoscall $X agent mail show --keep 1                               # 讀第 1 封
echo 內文 | aoscall $X agent mail send --re 1 --status DONE 標題   # 回信（寄件人自動是 human）
echo 內文 | aoscall $X agent mail send --to $A --status REQUEST 標題   # 主動寄
aoscall $A agent ask --from $X 話                                 # 以 human 的身分說話
alias hu=$AOS_HOME/lib/agent-1207/hu; export X                    # 小幫手
hu mode park      # 別人 ask 時擱著等你答；hu mode ack 切回
hu wait           # 等你答的話＋新信
hu answer m2 答案 # 問的人 agent listen m2（或 ask -k）拿到；hu cancel m2 不答
aoscall $K kernel kill human; aoscall $K kernel start human       # 停、再起：信、對話、模式、擱著的都在
```

## 做了什麼

| 檔 | 內容 |
|---|---|
| `proto9/experiments/agent-1207/defs/human/` | `.exec → ../../agent-src`；`.aosm` `{"lookup": "shallow", "agent": "agent/meta.json"}`；`agent/meta.json` `{"ext": ["llm-self"]}`；`agent/llm` `../../../human-llm --mode ack`；`agent/system.md` 一句英文。沒有工具、沒有 hook |
| `…/human-llm` | 範例原樣收進來（ack／park，`--desk` 可選，預設 `$AOS_AGENT_SELF/human-desk`） |
| `…/hu` | 改寫：`wait`、`answer`、`cancel`、`mode ack|park`（讀寄信直接用 `aoscall … mail`，不另包）。修了範例的坑：`hu cancel` 一起拿下桌面；直接 `agent ctl cancel` 的，下次 `hu wait` 對 `agent status` 的 `parked:` 行，不在的從 `pending/` 搬到 `done/<key>.json.cancelled`（那隻停著、讀不到 status 時不動） |
| `…/mail-exec` | 修坑（見下）：轉給跑著的 agent 之後 `os._exit(rc)`，跟 `aoscall` 一樣不等 stdin 那條執行緒 |
| `proto9/install/test-human.sh`（新）、`test.sh` 加一行 source | 第 7 節 21 項 |
| `proto9/install/guide/aos9-使用指南.html`（＋桌面那份） | 第 11 節、目錄、頁尾事實來源 |
| `proto9/install/README.md`、原型 `README.md`、`docs/自己定的.md` | 跟上 |

### 修的坑：`mail ls` 在 stdin 開著時 Python abort（rc 134）

走一遍時發現（HEAD 就有，不是這條線帶進來的）：stdin 是一條還開著的管線（不是終端機、也沒 EOF）時，`aoscall $X agent mail ls`／`show` 印完結果後 `Fatal Python error: _enter_buffered_busy … daemon threads`、rc 134。原因：跑著的 agent 的 `mail ls` 由 `X/agent/mail/.exec`（mail-exec）轉給 `X/agent/.sock`，mail-exec 用 daemon 執行緒抽 stdin，正常 `sys.exit` 收尾時那條執行緒卡在讀 stdin。`aoscall` 自己早就用 `os._exit` 避開（第 118 行註解），mail-exec 沒有。改法照 `aoscall`。重現與驗證：`sleep 2 | aoscall $X agent mail ls`，HEAD 的 mail-exec 回 134（實測），改後回 0（7.5b）。終端機上直接打不會碰到（stdin 是 tty）；腳本、`hu wait`、從別的程式叫才會。`hu wait` 叫 `mail ls` 時另外接 `</dev/null`。

## 頂層／原型替使用者定的事（逐條）

1. **別人 ask 時預設馬上回一句固定的英文**（頂層定的，任務書）：`This is a human, not a model. Your message was received; the reply will come back by mail (agent mail), not here.` 擱著模式留著，`hu mode park` 一行切（底下是 `agent llm set <lib>/human-llm --mode park`，不用重起，停了再起記得）。
2. **擴充清單只列 `llm-self`**：ack 用不到；park 要 `AOS_AGENT_SELF` 找桌面。as-kernel、goal、compact、tools-call、aos-mcp 人用不到，不列（所以 `human` 不是 kernel）。
3. **不掛新信通知 hook**（第 304、307 段＋這條線）：掛了每封信都讓它自己跑一輪，沒意義。
4. **沒有工具**：人不叫工具。
5. **`hu` 收進來、放 `lib/agent-1207/hu`、不進 `bin/`**：任務要 `bin/` 支數跟 f 相同；指南教 `alias hu=$AOS_HOME/lib/agent-1207/hu`。`hu` 只包四件（wait／answer／cancel／mode），讀信寄信不包。`X` 從 env 或 `-x` 拿。
6. **`human-llm`、`hu` 放原型夾頂層、`defs/human` 走 defs**：安裝程式不用改。
7. **system.md 一句**：`A human is behind this agent; there is no model. Talk to them by mail (agent mail send); a say or ask gets a fixed line back, or waits until they answer.`
8. **mail-exec 的修法**（照 aoscall 的既有做法）。

## 測試（乾淨複本：`git archive HEAD proto9` ＋這條線的檔，`~/.aos/scratch/p9hs/`；PATH 拿掉真的 CLI，三套都 source `tests/nocli.sh`）

- `experiments/agent-1207/run.sh`：**1734／0**（基準 1734，沒加項；mail-exec 改了照樣全綠）
- `install/test.sh`：**136／0**（基準 115；新第 7 節 21 項）
- `tool/test.sh`：**113／0**（基準 113）

三套分開依序跑（`~/.aos/scratch/p9hs/repo3`，15:50～15:55）。

第 7 節實跑的：裝好後有 `src/human`（llm 是相對路徑指到樹裡的 human-llm、`--mode ack`、沒 hook、ext 只有 llm-self）；起得來、id `human`；alice 寄信 → `mail ls` 一行 `1 in new REQUEST <alice> … check log`、`show --keep 1` 有內文、對話是空的（沒通知）；stdin 開著的 `mail ls` 回 0；它回信（`--re 1`）與主動寄信 alice 都收得到、寄件人是它；ask → 0、那句固定的話；`hu mode park` → `agent llm` 是 `--mode park`；ask → 3；`hu wait` 看得到；`hu answer` 後 `listen` 拿到答案；`ctl cancel` 掉的下次 `hu wait` 清掉；`kernel kill` 後 alice 寄信 rc 0；`kernel start` 後舊信與停著時的信都在、仍是 park、擱著的那句還擱著、答了 `listen` 拿到；`hu mode ack` 切回；log 沒 Traceback。

指南第 11 節的輸出是在乾淨複本的安裝上用一個 scratch kernel 跑的（`~/.aos/scratch/p9hs/demo.sh`），路徑縮成 `…/procs/…`；指南用 `~/aos9/run/main` 當 K，**這個 K 本身沒在 `~/aos9` 實跑**（不准碰）。

## 沒做的、留著的坑

- **沒驗過**：在真的 `~/aos9/run/main` 底下起 human（`~/aos9` 唯讀）；`aos9-down`／`aos9-up` 帶著 human 一起睡醒（install test 第 6 節的機制相同，但 human 沒在那節裡）。
- `human` 停著時 say／ask 回 127 `nothing to call`，看不出「這是人、請寄信」（規範行為，沒改）。
- park 模式「一輪等很久」不受 `LLM_TIMEOUT` 300 秒影響（human-llm 立刻回 3），但問的人若用 `ask -k -t` 有自己的時限。
- `hu answer` 找桌面用的是 id 的字面比對；同一輪多句（`m5+m6`）時用其中任一個 id 都可以（範例原樣，沒另外測）。
- 任何殼都能打 `aoscall $X agent mail send`，信箱分不出是不是人本人按的（mail 第10條本來就這樣）。
- `/tmp/tmux-*` 沒碰。scratch `~/.aos/scratch/p9hs/` 留著（`repo/`、`repo2/`、`it/`、`rs/`、`tt/`、`dk/`、`tk/`、腳本與輸出），沒刪。

## home-20261209g

**裝了**（15:55）。做法：`git archive 652b3ae96 proto9` 解到 `~/.aos/scratch/p9hs/g`，照 f 把 `proto8/bin/aos-directive` 放進那份的 `proto8/bin/`（f 的 `bin/` 有 aos-directive），清掉 `AOS_*` 後 `g/proto9/install/install ~/aos9/home-20261209g`（不帶 `--notes`，`notes_path` 是預設 `wf/ws/eca-aos/notes.md`，跟 f 一樣）。只新建這一夾。

裝完唯讀檢查（全對）：`readlink ~/aos9/home` 仍是 `home-20261209d`；`bin/` 13 支、名單跟 f 一樣（`diff` 無差）；`src/` 比 f 只多 `human`；`src/eca-claude/agent/meta.json` 是 `{"ext": ["goal", "compact", "tools-call", "llm-self", "aos-mcp"]}`（沒 as-kernel）；`src/human/agent/meta.json` `{"ext": ["llm-self"]}`、`agent/llm` `../../../lib/agent-1207/human-llm --mode ack`；`lib/agent-1207/hu`、`human-llm`、`lib/checkers/aos-directive` 在；沒有指不到的連結、樹裡沒有 repo 路徑。沒起、沒停任何東西；`~/aos9/run/` 與其他版本夾沒碰。收尾 `pgrep -af .aos/scratch/p9hs` 沒有殘留行程。

## 交的檔

第一次提交 `652b3ae96`（程式、測試、指南、文件、這份）；這份補 home-20261209g 的結果另交一次。


`proto9/experiments/agent-1207/{defs/human/.aosm,defs/human/.exec,defs/human/agent/llm,defs/human/agent/meta.json,defs/human/agent/system.md,human-llm,hu,mail-exec,README.md,docs/自己定的.md}`、`proto9/install/{test.sh,test-human.sh,README.md,guide/aos9-使用指南.html}`、這份。
