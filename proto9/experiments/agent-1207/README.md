照規範 tag `spec-1209`（[`proto9/spec/aos/`](../../spec/aos/README.md)）做的一個能跑的 agent 原型，Python 標準庫、自成一套（不靠 proto8／proto9 的 py）；目的是用實作把規範的洞逼出來。這份是入口，只寫現在的樣子；各輪做了什麼、自己定的、舊的洞在 [`docs/`](#檔案一覽)。

# agent-1207：照 spec-1209 的 agent 原型

← [proto9](../../README.md)｜規範：[proto9/spec/aos/](../../spec/aos/README.md)（tag `spec-1209`）｜洞：[洞164起-第十四輪](../../../thinking/2026-12/09/洞164起-第十四輪.md)、[洞134起-第十三輪](../../../thinking/2026-12/08/洞134起-第十三輪.md)、[洞115起-第十二輪](../../../thinking/2026-12/08/洞115起-第十二輪.md)、[洞100起-第十一輪](../../../thinking/2026-12/08/洞100起-第十一輪.md)、[洞1到99](docs/洞1到99.md)｜歷史：[各輪紀錄](docs/各輪紀錄.md)

## 現在的樣子

**12-10 補（線 p9-wca-1210）：webchat、webchat-llm、wca**。把一個網頁聊天頁面（在瀏覽器裡登入好、人平常用手打字的那種）包成一隻可以叫的 proc，再讓 agent 用它當 llm。三樣東西：

- **webchat proc W**（`webchat`，[webchat介面](../../spec/aos/webchat.md) 0.1.0）：一個站、一個登入好的帳號。W 本身叫得動（`W webchat new|send|ls|rm|forget|queue|limit|status|features|hook ...`、`ctl stop`、`state`、`log`），再另外在 127.0.0.1 開 HTTP 給瀏覽器分頁裡的腳本長輪詢（協定在 `wcpage.py`；每個請求要帶 `X-Aos-Bridge` 標頭、不答 preflight）。對話記在 `W/webchat/convs.json`（W 自己編的 c1、c2…，頁面的編號不外露）；`send` 的返回碼 0 答到、1 沒送進去、2 叫法不對、3 送了但沒拿到完整回答、4 沒這段對話、5 要人處理。它**是一個原始碼夾的 `.exec`**：`S/.exec` 連到 `webchat`，設定在 `S/webchat/conf.json`（用 `kernel exec S` 起；預設值在 `wcbase.py` 的 `CONF_DEFAULT`）：

  | 鍵 | 意思 |
  |---|---|
  | `port` | 聽哪個埠（0＝任一個空的，寫進 `W/webchat/port`）；出廠 41319 |
  | `limit` | 一則話最多幾個字元（UTF-16 單位，跟輸入框算法一樣；`null`＝不設限）；出廠 300000 |
  | `running`、`gap` | 同時送幾句、兩句之間隔幾秒 |
  | `timeout` | `send` 沒給 `-t` 時的預設秒數 |
  | `token_file` | 有給就要求 `X-Aos-Bridge` 標頭等於檔裡的字；`null`＝只要有標頭 |
  | `max_sends` | W 起來之後最多收幾句（`null`＝不設）；實機驗證用它擋量 |
  | `features` | 開哪些可有可無的項：`rm`、`model`、`effort`、`hook` |
  | `gone` | 分頁拿了題目之後幾秒沒心跳就當它不見了（我們自己加的，預設 10） |

  `W/webchat/status` 是 `offline`（第二行寫原因）、`idle`、`busy`、`stopping`。log 只記長度與時間，不記話與回答。hook（`before_send`）用 `prochook.py`，跟 llm kernel 共用。
- **webchat-llm**（`webchat-llm <W> [--model M] [--effort E] [-t S] [--keep]`，[wca](../../spec/aos/wca.md) 0.1.0）：一支 llm 轉接。照 llm 介面讀 stdin，把整段對話（`[aos]`、`[system]`、各則訊息、工具說明）貼進 W 的一段新對話，讀頁面的回答；回答裡有 ` ```aos-calls ` 區塊就當工具呼叫。沒有本體（一次性問答、compact 那一趟）就答完把那段刪掉（`--keep` 留著）。給 wca 呼叫時（`AOS_AGENT_SELF=X`、stdin 有 `round`）則**接著同一段對話**：只送新的幾則，記錄在 `X/wca/conv.json`（指紋，不存內容）；對不上（system、工具、模型、被改過的歷史、`X/wca/new`、半截回答、頁面上那段不見了）就另開一段、整段貼、答完再刪舊的；超過 W 的 `limit` 回 6 一次（agent 去 compact 再重試），再超過就截。返回碼：0 答到、1 沒問成、2 叫法不對、5 要人處理、6 超過上限（要 compact）。
- **wca**（webchat agent，`agentwca.py`）：llm 是 `webchat-llm` 而且帶了擴充 `llm-self` 的 agent 就算 wca（看實際，不看清單）。多一個領域 `X wca conv [-j]`（看現在接著哪個 W 的哪一段）、`X wca new`（下一句換新的一段）、`X wca ext ls`；轉接的警告寫進 status 與 `X/log`；收到返回碼 6 而且帶 compact 就自己 compact 再 `ctl retry` 那一輪（agent 第16條的唯一例外）。

wca 的**原始碼夾範本**（W 的絕對路徑每台不同，所以出廠不帶 wca 的夾；照這個自己做一份放在 `$AOS_HOME` 外面）：

```
S/.exec              連到 $AOS_HOME/lib/agent-1207/agent-src
S/.aosm              {"meta": "meta.json"}
S/meta.json          {"ext": ["agent", "wca"]}
S/agent/.aosm        {"meta": "meta.json"}
S/agent/meta.json    {"ext": ["llm-self", "compact", "goal"]}
S/agent/llm          <webchat-llm 的絕對路徑> <W 的絕對路徑> --model "<模型名>"
S/agent/system       （系統提示）
S/agent/tools/       （工具，照 tooldef）
S/wca/.aosm          {"meta": "meta.json"}
S/wca/meta.json      {"ext": []}
```

W 是另一隻 proc，有自己的原始碼夾（安裝後的 `$AOS_HOME/src/webchat-maigpt`：出廠只有埠 41319、字數上限 30 萬、`rm`，不含任何網址）。測試用的現成範例是 `defs/wca-fake/`（`agent/llm` 由測試寫）。頁面那半（瀏覽器裡的 Tampermonkey 腳本與裝法）在 [maigpt-1209](../maigpt-1209/README.md)。測試：`./run-webchat.sh`（第 35～40 節，對 `tests/fake-page`，不連真頁面、不叫真模型）。

**12-09 補（線 p9-catchup-1209）**：eca 的畫面改開在自己的一台 tmux 伺服器（`tmux -L <畫面名>`，不開在使用者平常那台；`eca open` 最後一行照舊是畫面名，前一行印 `attach: tmux -L <名> attach -t <名>`；`peek status` 的 screen 行同；使用者第 287 段）；`agent tools add --name` 與 `aos-mcp` 也照 tooldef 第1條檢查名字；`tests/shell.sh` 掛進 `run.sh` 第 23 節；`run.sh` 的暫存夾可用 `RUN_SH_SCRATCH` 指定。之後（第 288～290 段）：畫面那台伺服器的前綴鍵開畫面時就設成 Ctrl-]（第 292 段由 Ctrl-a 改成 Ctrl-]；狀態列寫 `detach: Ctrl-] d`）；`eca open -a` 真的能接上——由呼叫端在終端機上接（12-11 起是 `eca-attach`）（`ecalib.attach`，tmux 裡自動畫中畫），不是終端機回 2、不開；測試第 24 節。

**12-09 補（線 p9-prefix-install-1209）**：畫面那台的前綴鍵 Ctrl-a 改成 Ctrl-]（第 292 段）。**eca 一停畫面跟著關**（第 294 段）：`ctl stop`、`kernel kill`、kernel 停時放去睡，三種都由 `stop()` 起一條執行緒收掉畫面那台 tmux 伺服器、等 CLI 結束（`agenteca.screen_stop_start`，跟 `eca close` 共用 `screen_shut`）；正在答也照停、不拒絕；再起來不自動開畫面，之前被畫面擋下的輪在再起時照 eca 第2條自動重跑（`screen_after_start`）。**kernel 再起時把上次還記 running 的起回來**（第 295 段）：`kernlib.load` 改記 sleeping、跟 sleeping 的一起叫醒；起之前 `kernold.still_there` 看舊的還在不在（名冊多記 pid，查 pid 與 env 的 `AOS_PROC_SELF`，或 `X/.sock` 還收連線），還在就不起第二隻、不殺、維持原狀態並寫 log。`run.sh` 第 25、26 節。

**12-09 補（線 p9-kernlib-split-1209，第 297 段）**：**停了就不留 state**：proc 正常結束（`ctl stop`、SIGTERM、kernel kill／sleep、上一層停）時把自己的 `X/state` 拿掉，agent 連 `X/agent/status` 一起拿掉，於是 `X state`、`X agent status` 回 127（沒東西可叫），不再印舊的 `stopping`（12-10 第 343 段「誰寫的誰收」：llm kernel 正常停時也拿掉自己的 `L/llm/status`，`L llm status` 回 127；被 kill -9 留下的領域狀態檔不收，測試 17.13、17.15）；kernel 底下的 proc 被 kill -9 時，kernel 收它留下的 `.sock` 那時也把 `X/state` 拿掉；最上面的 kernel 被 kill -9 則 `K/state`（running）與 `K/.sock` 都留著，`K state` 連不上回 126。**原始碼夾裡指不到東西的工具／hook 連結**：一次性的 `S agent …` 在 stderr 印 `warning: …: a link to nothing (…)`，跑著的在 `agent status` 的 warning 行與 `X/log`；照樣起得來（工具略過、hook 留著，一叫就失敗）。**呼叫的指令不再印 Traceback**：有執行權卻不是程式的檔回 126、一行 `cannot run …`；其他沒接住的例外一行 `<種類>: …`、回 1（12-11 起是 `aos` 印的，開頭 `aos: `）。**kernel 能掛在 kernel 底下**：`defs/kernel`（裝好是 `src/kernel`）的 `.exec` 連到 `./kernel`，不帶參數、有 `AOS_PROC_SELF` 時以它當 K；跟著上一層睡、醒、再起，底下的樹一起回來（`run.sh` 第 28 節）。`kernlib.py` 拆出 `kerncalls.py`；測試開頭由 `tests/nocli.sh` 擋掉真的 `claude`／`codex`／`pi`（第 27 節）。

**12-09 補（線 p9-ext-switch-1209，第 299、300 段）**：**帶哪些擴充由原始碼夾寫**（as-kernel 在第 313 段起改成 X 這一級的 kernel，見這段最後）：每一級自己一個 `.aosm` 只指路（`"meta": "meta.json"`，從那一級的夾算；第 338～340 段起，見這段最後），那份 meta 的 `"ext"` 列擴充；沒寫（沒有 `.aosm`、沒有 `"meta"`、檔不在、沒有 `ext`）就那一級一個也不帶。as-kernel、goal、compact、tools-call、llm-self、eca-a2a 都有開關（`agentext.py`），aos-mcp 只記在清單、還沒有開關。沒帶的呼叫回 2（`does not carry the extension …`）；沒帶 as-kernel 的不建 `X/kernel/`、`X kernel …` 回 2、工具拿到的 `AOS_KERNEL` 是管它的 kernel、停與再起沒有「它起的 proc」那一步；帶 llm-self 的 llm 除了 `AOS_AGENT_SELF` 還拿到跟工具同一個 `AOS_KERNEL`（12-11），沒帶的兩個都拿不到；沒列 eca-a2a 的 eca，agent 叫 `eca-llm` 時在 CLI 名字後插 `--a2a-unlisted`（原型自己的旗標），畫面開著時照 eca 第6條擋。認不得的名字、寫壞的 meta：`agent status` 一行 warning、起來時記進 log，照樣起。清單第一次起來時讀，抄進本體自己的 meta.json（第 321～323 段，見這段最後），`kernel kill`／`start` 不重讀原始碼夾；要換清單得 `kernel rm` 再 `exec`，或停著時改本體那份。`defs/alice`、`defs/eca` 的 agent 那一級全列（照以前的行為）；安裝的 `eca-claude`、`eca-claude-sub` 照第 300 段不列 as-kernel（`install/agent.md` 改成請管它的 kernel 起下屬）。細節在 [自己定的](docs/自己定的.md)「第 299 段」。**第 309～314 段續**：ext 每一級都有，管它底下那一級帶什麼：`X ext`（X 身上的平級領域：agent、eca、kernel）、`X agent ext`（goal、compact、tools-call、llm-self、aos-mcp）、`X eca ext`（eca-a2a）；`ls`、`add` 當場生效、存進本體、不改原始碼夾。**成為 kernel＝`X ext add kernel`**（原本的 as-kernel 搬到這一級、改名 kernel），不重起：當場建 kernel、開 sock。X 那一級的清單寫在 `S/.aosm` 的 `"meta"` 指到的那份。機制在 `extdom.py`，單純的 kernel 也接（`K ext ls` → kernel）。**第 321～323、333～336 段續**（擴充通用規範第6條）：清單不放 `save.json`，每一級在本體裡一份 meta.json，四個鍵：`"ext"`（現在帶的全部，起來時以它為準）、`"ext-original"`（第一次起來時從原始碼夾抄進來的）、`"ext-added"`（後來 `add` 的）、`"ext-deleted"`（被移除掉的；`ext rm` 寫它，見這段結尾）。程式寫檔時四個一致（ext＝ext-original＋ext-added－ext-deleted）；停著時手改 `"ext"` 再起就算數；沒有 `"ext"` 鍵的才用另外三個算。放哪：X 這一級 `X/meta.json`（第 333 段；跟別的程式共用時只動這四個鍵，別的鍵原樣留著；`layout-check` 認得它），子領域 `X/<領域>/meta.json`（`X/agent/meta.json`、`X/eca/meta.json`）；**那一級在才寫**（第 335 段：不是 eca 的沒有 `X/eca/`，之後換成 `eca-llm` 起來或跑著時 `eca ext add`，才算 eca 那一級的第一次）；meta.json 寫壞的：一行 warning，這次照原始碼夾的清單跑、不覆寫那個檔。單純的 kernel 不存檔（`K ext ls` 固定 kernel）。**子領域登記在一處**（第 336 段）：`agentext.py` 的 `register(名字, 認得的擴充, here=那一級在不在, absent=不在時警告裡的原因)`；`X ext ls`、`X <領域> ext …` 的分派、原始碼夾 `S/<領域>/.aosm` 的讀法、meta.json 與 `.aosm` 的位置與寫不寫都照登記表走。測試第 32、33 節（33 節在測試裡登記一個假的 `fake`）。**第 337～340 段續**（擴充通用規範第5～7條）：**清單是登記的結果**：有沒有某個領域看實際（agent 一直在、eca 看 llm 是不是 `eca-llm`、kernel 看 kernel 那一塊起來了沒），不讀 meta.json；起來時照本體那一級的 `"ext"`（第一次是原始碼夾的）去帶，帶上了的才登記，跟清單不一樣就照實際改（四個鍵一起一致；清單寫了 eca、llm 卻不是 `eca-llm` 的不登記、一行 warning；反過來照實登記）；`X … ext add` 先帶上、成功了才寫檔。最上層的清單寫全部領域（agent、eca、kernel）；原始碼夾與本體每一級旁邊一個 `.aosm`（`{"meta": "meta.json"}`，本體的沒有 `lookup`）。不做舊相容：第三筆的 `save.json` 搬家拿掉；`ls` 的 `not-known` 標記拿掉（認不得的沒帶上，不列）。測試第 34 節。

**第 417、418 段續**（12-11，線 p9-extrm-impl-1212）：**`ext rm`**（「補rm」）：`X ext rm <名字>`、`X agent ext rm <名字>`、`X eca ext rm <名字>`，照 add 的分級。拿掉了回 0、印 `took off <名>`，還有擴充需要它時多一行；沒帶的回 0；`agent`、`eca`、`wca` 拿不掉回 1（eca、wca 說要換 llm）；不認得、那一級正在停回 1；少名字多名字回 2。拿掉的名字從 `"ext"` 拿掉、進 `"ext-deleted"`（停著時手改進 `"ext"` 的也補），`ext-original`、`ext-added` 不動；先拿掉、成功了才寫檔，原始碼夾不寫。**拿掉 kernel**（第 418 段甲）：先摘下（`X kernel …` 馬上回 2）再收，子 agent 一起睡（記 sleeping）、`X/kernel/` 留著、sock 拿掉，收不成就放回去；再 `ext add kernel` 自動把它們叫醒；單純的 kernel `K ext rm kernel` 回 1。**拿掉 goal**（第 418 段甲）：有目標時先照 `goal clear` 清掉。機制在 `extdom.py` 的 `ExtList.rm`，各擴充的收尾在 `agentext.py`（`kernel_take_off`、`note_*`、`FIXED_WHY`）、`agentgoal.py`（`goal_take_off`）。測試第 34c 節。

**12-09 補（線 p9-human-src-1209，第 303、304、307 段）**：**人當一隻 agent**：`defs/human`（裝好是 `src/human`）是一個沒有模型的 agent，`agent/llm` 是 `./human-llm --mode ack`：每一輪馬上回一句固定的英文（「這是人，話收到了，回覆會用信寄回」）；`--mode park` 時把這一輪寫到 `X/human-desk/pending/`、回 3（agent 第30條擱著），人寫好答案、`agent ctl retry` 後腳本把人的字當回答。清單只列 `llm-self`（park 要 `AOS_AGENT_SELF` 找桌面）；不掛新信通知 hook（第 304、307 段：不需要提醒）。人用的小幫手 `./hu`（`hu wait`／`answer`／`cancel`／`mode ack|park`，`X` 是那隻的根）；`agent ctl cancel` 掉的那一輪，下次 `hu wait` 從桌面拿掉。測試在 `install/test-human.sh`（`install/test.sh` 第 7 節）。

**12-09 補（線 p9-split-1209，第 316 段）**：**拆檔，行為不變**（每個程式檔、測試也算，不超過 300 行）：`aoslib.py` 拆成 `aosargs`、`aoslog`、`aosfind`、`aostrail`、`aoscaller`、`aosserve`、`aosdata` 七個模組，`aoslib.py` 只剩把名字轉出去（`import aoslib as L` 照用）；`llm-kernel` 拆出 `llmkbase`、`llmkconf`、`llmksend`、`llmkhook`（12-10 起叫 `prochook`，llm kernel 與 webchat 共用）；`timerproc` 拆出 `timercmds.py`；`agentmail.py` 拆出 `mailspool.py`（`mail-exec` 改 import 它）；測試第 15、16 節各拆成兩個檔（`tests/15b-round11-agent.sh`、`tests/16b-round12-timer-mail.sh`，`run.sh` 緊接著 source）。三套測試的數字跟拆之前一樣。

**結論（12-09，第十七輪做完）：走 `.sock`、`.in/.out` 時帶空白、換行、空的、以 `"` 開頭的參數由發起端寫成 JSON 字串、收的那邊讀回來（請求規範第3條a；寫一行、讀一行是 `aoslib.argv_line`／`read_argv_line`），`agent ask "hi hello"` 經 `.sock` 跟自己執行收到的一樣；擴充 eca-a2a 改成預設開著（使用者第 263 段，`--no-a2a` 關）；安裝附的 `eca-claude` 改成 Claude Code 功能全開、`--dangerously-skip-permissions` 什麼都不問（第 266、267 段），系統提示加一句「aos 投進來的話是你的工作」（洞 198 甲，第 269 段）；照的規範改成 tag `spec-1209`；測試數字見 [各輪紀錄](docs/各輪紀錄.md) 第十七輪，洞在 [洞191起-第十七輪](../../../thinking/2026-12/09/洞191起-第十七輪.md)。** 第十六輪的結論：擴充 [eca-a2a](../../spec/aos/ext/eca-a2a.md) 0.2.0 做了（只有 Claude Code；llm 的 argv 寫 `--a2a` 才開），洞 179、180、181 照使用者選的甲做了；`./run.sh` 1424 項 PASS、0 FAIL，`./eca.sh` 69 項 PASS、0 FAIL、0 SKIP，見 [各輪紀錄](docs/各輪紀錄.md) 第十六輪，洞在 [洞182起-第十六輪](../../../thinking/2026-12/09/洞182起-第十六輪.md)。** 第十五輪的結論：找法改成預設從深的開始（出廠定義夾放 `.aosm` shallow）、使用者專區拿掉、幾件小的與 eca 畫面開著時擋掉，見下一段「照的規範」與 [各輪紀錄](docs/各輪紀錄.md) 第十五輪；測試數字在各輪紀錄。** 第十四輪的結論：第十三輪的那些，加上 eca 0.2.0（接真的 Claude Code、codex、pi，經 aos mcp 叫得到 agent 的工具）、aos mcp（`aos-mcp`，規範還沒有，自己定的）、擴充 llm-self，跟上基礎通用規範 0.2.0 與 llm kernel 0.3.0；`./run.sh` 1358 項 PASS、0 FAIL（約 185（184～188）秒，不連網），`./eca.sh`（真的 CLI，要跑才跑）47 項 PASS、0 FAIL、0 SKIP（36 秒），`./real.sh` 這次 proxy 沒開、印 SKIP（上一次的結果照舊在 `real-out.txt`）。** 這輪的在 [各輪紀錄](docs/各輪紀錄.md) 的「第十四輪之三」，洞在 [洞164起-第十四輪](../../../thinking/2026-12/09/洞164起-第十四輪.md)；安裝成 `$AOS_HOME` 用 [`proto9/install/`](../../install/README.md)。

第十三輪的結論（12-08）：base、kernel、proc、hook（agent 與 llm kernel 兩邊）、llm、agent-src、tooldef、agent、timer、mail、擴充 goal、tools-call、compact，加上這輪的 llm kernel 與使用者專區都做了；`./run.sh` 1305 項 PASS、0 FAIL（約 400（385～417） 秒，不連網），`./real.sh` 12-08 用 `chatgpt-gpt-6-sol` 36 項 PASS、0 FAIL（約 50 秒）；12-10 gpt 只剩 luna 能用，用 `chatgpt-gpt-6-luna` 重跑 36 項 PASS、0 FAIL（約 45 秒，HEAD d738e26c7 加補 `ext add tools-call`、`ext add compact`）。** 這輪做了什麼、哪幾條沒測到，寫在 [各輪紀錄](docs/各輪紀錄.md) 的「第十三輪」；碰到的洞在 [洞134起-第十三輪](../../../thinking/2026-12/08/洞134起-第十三輪.md)。**第十四輪之一（12-08 16:20）**：做了擴充 llm-self 0.1.0（agent 叫 llm 時給 `AOS_AGENT_SELF`）與使用者專區（已拿掉）當時第 3 條新補的那句（answer 時 U 正在停算叫不動），測試是第 18 節，`./run.sh` 結果見各輪紀錄「第十四輪之一」；第十四輪其餘的（eca、安裝程式、proto9/home 退場）12-09 做完（上面）。12-08 第十二輪之後拆過檔（報告在 [原型拆檔-1208](../../../thinking/2026-12/08/原型拆檔-1208.md)）。

**照的規範（第十七輪起）：tag `spec-1209`（12-09）的各檔**，版號見下面「每份規範做到哪」。對過 tag 與原型：tag 裡比 spec-1208 新的版本，多半是把原型前幾輪的做法與洞寫進條文（eca-a2a 預設開著、洞 187、190 甲、第3條a、as-kernel 搬成擴充、aos-mcp 0.1.0），原型本來就這樣做。**比 tag 多做的**：eca 也可以是 kernel（12-09 第 299 段起看原始碼夾的清單：範例 `defs/eca` 列了 as-kernel；安裝的 `eca-claude` 照第 300 段不列，下屬請管它的 kernel 起）；eca-a2a「怎麼關是實作」那句，原型取 `--no-a2a`，並把 CLI 自己帶 `--settings` 也當作關（洞 197）。**跟 tag 字面不一樣的**：沒有收件口的 CLI（codex、pi）畫面開著時擋下的那句寫 `eca-a2a is off: codex has no inbox`（eca 第6條那句加原因），不是 eca-a2a 第7條「投不進去」的說法，返回碼一樣非 0。**還沒做的**：[iface](../../spec/aos/iface.md) 0.3.0、[iface-check](../../spec/aos/iface-check.md) 0.2.1 照新規範重做（現在是 `proto9/py` 的舊檢查器）；各條沒做、沒測的寫在下面表的最後一欄。以下是第十六輪以前照 spec-1208 時的紀錄：照的規範：tag `spec-1208` 的各檔，加上 tag 之後改過的——kernel 0.3.0、agent・執行中的本體 0.2.2、mail 0.2.2、timer 0.2.1、擴充 compact 0.1.1；12-09 第十四輪之三跟上基礎通用規範 0.2.0（請求規範第9條變成建議：`layout-check` 只提醒、返回 0）與 llm kernel 0.3.0（忙閒搬進 `L llm status`／`L/llm/status`，`L/state` 只有 running／stopping），做了 [eca](../../spec/aos/eca.md) 0.2.0（接真的 Claude Code、codex、pi）與規範還沒有的 aos mcp；同天 08:37 改的 proc 0.4.0（`X/state` 第一行只能 running、stopping）、llm kernel 0.3.1、使用者專區 0.2.2 也對過：原型的 agent、kernel、llm kernel、user-brain 本來就只寫這兩個字，不用改。**12-09 第十五輪**：基礎通用規範 0.3.0（往下找的找法預設從深的開始，這條後來拿掉；叫不動的普通檔最後才算；出廠定義夾放 `.aosm` 寫 shallow，使用者第 255 段）、使用者專區整個拿掉（`user-brain`、`aos-user` 刪了，使用者第 251 段）、proc 0.4.1、llm kernel 0.3.2（`conf.json` 裡的相對路徑從它那一夾算）、tooldef 0.3.0（name 的字、description 可以空、只讀 stdout）、eca 0.4.0（peek status 第一行不加 `agent: `；畫面開著時 llm 那條路擋掉）；洞 173 修了（`agent ask`／`say` 話裡 `--` 開頭的字照原樣收）。洞 178～181 在 [thinking/2026-12/09/洞178起-第十五輪](../../../thinking/2026-12/09/洞178起-第十五輪.md)。**12-09 第十六輪**：擴充 eca-a2a 0.2.0；規範第十二輪的 eca 0.5.0（close 後重跑，洞 180）、tooldef 0.4.0（只交 stdout，洞 181）、agent・執行中的本體 0.4.0 第1條（話跟旗標怎麼分，洞 179）；跟規範不合的記在洞 187、190。第 221 段補的 11 句（timer、mail、agent、compact）第十三輪逐條對過：都是原型本來的做法；只有 agent 第 58 條「起來到合成的 new_mail 發完之前，mail 的子指令等著」原型原本最多等 10 秒，這輪改成照條文一直等。

## 怎麼跑

- **`./run.sh > out.txt 2>&1`**：一鍵驗收（假模型 `fake-llm`，不連網）。一定要在這個夾裡用 `./run.sh` 跑（它會 `exec timeout … "$0"` 給自己整支 900 秒上限；第十二輪以前是 600 秒，第十三輪加了第 17 節之後調高）；每個指令 20 秒上限；暫存在 `~/.aos/scratch/agent-1207/run-<時間>-XXXX/`（不刪）；開頭 unset 所有 `AOS_*`，再 source `tests/nocli.sh` 把放著 `claude`、`codex`、`pi` 的夾從 PATH 拿掉（叫不到真的 CLI；暫存夾太長也拒跑，見下面測試表）；結尾殺掉 kernel、確認沒留下行程、所有 log 沒有 `BUG`／`Traceback`，最後一行 `TOTAL: N PASS, M FAIL`。`run.sh` 本身只剩開頭的準備與結尾的 `TOTAL`：共用函式在 `tests/lib.sh`、測試用的 hook／工具／伺服器與 kernel 在 `tests/fixtures.sh`、每一節一個 `tests/<節號>-<名>.sh`，照原本的順序 source（1～12、14～21，最後 13）。節與節共用前面起的 kernel、agent 與變數，**不能只跑某一節**。跑的時候不要改 `run.sh` 與 `tests/` 底下的檔。
- **`./real.sh > real-out.txt 2>&1`**：接本機 LiteLLM proxy（`localhost:4000`）的真模型跑幾題（可帶一個參數換模型，例如 `./real.sh chatgpt-gpt-6-luna`；只准 gpt／chatgpt 系）；proxy 沒開就印 `SKIP`、退 0。整支 300 秒上限。第十三輪加了第 6 節：起一隻 llm kernel，它自己問 proxy（登記成 `"openai"` 的名字 `sol`，只是本地別名，實際打的是 real.sh 的模型參數），再讓一隻 agent 的 llm 指到它問一題。
- **`./eca.sh > eca-out.txt 2>&1`**（第十四輪）：eca 接真的 CLI，要跑才跑（花額度、要各家 CLI 自己登入好；不進 `run.sh`）。Claude Code（預設帳號 `~/.claude`、`haiku`）、codex（`gpt-5.6-luna`）、pi（`openai-codex/gpt-5.6-luna`）各一隻 eca，每家兩次模型呼叫；可帶參數只跑其中幾家（`./eca.sh claude`），模型用 `ECA_CLAUDE_MODEL`、`ECA_CODEX_MODEL`、`ECA_PI_MODEL` 換。CLI 不在 PATH、或答不了而且像是沒登入的標 SKIP，不去裝、不去登入。整支 1800 秒上限（第十五輪以前 900 秒）；要有 tmux；第十六輪起用自己的 tmux 伺服器。第十六輪加了 Claude Code 的 eca-a2a（約十次模型呼叫），畫面開在 `ECA_A2A_PARENT`（預設 `/tmp`）底下新建的夾：Claude Code 要已經信任那一夾，不然標 SKIP。
- 期待值的寫法（`t` 的第二個參數）：`0`＝成功（返回 0、第一行不是 `error: `）、`E`＝失敗（返回非 0 且不是 3、第一行 `error: `〔我們的習慣〕）、`E<n>`＝返回 n 的失敗、`T`＝收下了還沒做完（返回 3）、純數字＝只看返回碼。
- 拆檔前 README 寫的細節（各節起了哪些測試伺服器、real.sh 每一步問什麼）照原字在 [docs/拆檔前的檔案表與跑法.md](docs/拆檔前的檔案表與跑法.md)，是第十二輪的快照，12-11 起 `aoscall` 已拿掉，現在的指令看這份 README。

自己接真模型：`aos req X agent llm set $(realpath llm/litellm) --model chatgpt-gpt-luna`（`llm set` 後面的參數原樣帶給它：`--model`〔**必給**，12-13 起沒有預設；沒給回 2 並說怎麼查〕、`--url`〔預設 `http://localhost:4000/v1/chat/completions`〕、`--fresh`〔12-13：只送這一輪給模型，像 eca-llm 的 `--fresh`；帶它的 agent `agent compact` 回 0、nothing to compact〕、`--effort`〔送成 `reasoning_effort`〕、`--temperature`、`--max-tokens`、`--timeout`〔預設 120 秒〕）。代理有哪些模型：`llm/litellm --models`（每個標 allowed／not allowed）。模型名的白名單是前綴清單，預設 `chatgpt-`、`gpt-`、`deepseek-`，環境變數 `AOS_LITELLM_ALLOW=前綴,前綴,…` 換掉整份（llm 繼承 agent 的環境，所以要設在起 kernel 的環境裡）；`ollama-`、`lm-` 預設不收。

自己玩：

```sh
./kernel /tmp/K &                                   # 起一個 kernel
export PATH=$PWD/../../aos:$PATH                    # aos 指令在 proto9/aos/
aos req /tmp/K kernel exec "$(realpath defs/alice)" # 印 alice（只收絕對路徑；--cwd <絕對路徑>、--name <名字> 可選）
aos req /tmp/K/kernel/procs/alice agent ask 'use add {"a": 2, "b": 3}'
aos req /tmp/K/kernel/procs/alice agent ask --image "$(realpath a.png)" '這是什麼'   # 12-11 給圖：只收絕對路徑，可重複；腦不收圖回 3（見下）
aos read /tmp/K/kernel/procs/alice/agent/status     # 可讀檔：印出 agent 的狀態
aos req /tmp/K kernel ls -l                       # alice TAB running TAB …/defs/alice
aos req /tmp/K kernel kill alice; aos req /tmp/K kernel start alice   # 停了留著、再起接著原 history
aos req /tmp/K kernel exec --name bob --env CLAUDE_CONFIG_DIR=$HOME/.claude-alt "$(realpath defs/alice)"   # 12-14 --env：這隻起來時 env 多這個（可給好幾個），start／wake／kernel 再起都帶；值不進 log、ls
aos req /tmp/K kernel kill bob; aos req /tmp/K kernel rename bob carol; aos req /tmp/K kernel start carol   # 12-14 改名：先停（kill 或 sleep），rename，再起
./layout-check /tmp/K                               # ok
aos exec defs/alice agent ask hi       # 一次性（跑 defs/alice 的 .exec）
```

**信的門房 `builtin/mail_gate`**（12-12 原話第 472、473 段，做法頁 004 第一層；不改本體，可取代 `mail_notify`）：同一支掛在 `new_mail` 與 `status` 兩個事件上（看 `AOS_HOOK_EVENT` 分流）。每封信照規則檔判：`drop` 不通知（信照樣在信箱，`mail ls` 看得到）、`now` 馬上說、其餘 `hold`——agent 閒著（`X/agent/status` 第一行是 `idle`）就馬上說，忙著（`busy`、`paused`…；eca 一輪在跑也是 `busy`）就先不說。馬上說的那句跟 `mail_notify` 一字不差（只列這次要說的信）。agent 一轉成 `idle`（`status` 事件的 `"to": "idle"`），就 `agent mail ls --new -a -j`，把還沒讀、不是 `drop`、還沒說過的信說成**一則**：`[mail] N unread: #a …; #b …. Read: mail show <n>`；沒有就不說。忙的時候讀掉的信不在 `--new` 裡，不會出現；說過哪幾封記在 `X/agent/mail-gate-told.json`，所以匯總那一輪結束時不會再說一次。起來時事件帶的 `unread` 從「說過」裡拿掉、走匯總（閒著馬上說）。

```sh
X=/tmp/K/kernel/procs/alice                        # 一隻跑著的 agent
aos req $X agent hook new_mail rm mail_notify
aos req $X agent hook new_mail add "$(realpath builtin/mail_gate)"
aos req $X agent hook status add "$(realpath builtin/mail_gate)"
aos req $X agent hook eca_stop add "$(realpath builtin/mail_gate)"   # eca 才用得到（第二層，見下）；別種掛了也無害
# 範本夾 S：S/agent/hooks/{new_mail,status,eca_stop}/notify/mail_gate 都連到 builtin/mail_gate，拿掉 mail_notify 那條連結
```

**第二層（做法頁 004 第二層）**——有畫面的 eca 忙不忙、context 快滿先留信：

- **人在畫面裡打字那一輪也算忙**：「閒」＝`X/agent/status` 第一行是 `idle`，**而且**畫面裡的 Claude Code 沒有一輪在跑。後者看 `X/eca/busy`：`eca-a2a-hook` 在 Claude Code 的 `UserPromptSubmit` 寫（`{"at": <秒>}`；`/` 開頭的指令不寫，那種可能不跑 Stop），`Stop`、`StopFailure`、`SessionStart` 拿掉，`eca open` 時也清掉。記號在、不超過 3 小時、畫面（tmux）還在、而且對話檔最後一筆不是比記號晚的 `[Request interrupted by user…]`（按 Esc 中斷那一輪 Claude Code 不跑 Stop）＝忙。`Stop`、`StopFailure` 時 hook 另外 `aos req X agent emit eca_stop`（內容 `{"event": "eca_stop", "agent": X, "hook": "Stop"}`），掛在 `eca_stop` 的 `mail_gate` 這時若閒就說匯總——所以忙時留著的信等人那一輪結束就合成一則。走 agent 的 emit 而不直接叫 `mail_gate`，是為了跟 `new_mail`、`status` 的 hook 排在同一條線上一個一個跑，記帳的檔不會兩隻同時寫。只有開了 eca-a2a 的畫面有這些 hook（`--no-a2a` 的畫面本來就不把話投進去，不需要）；畫面外的 `claude -p` 不帶這份設定，那一輪本來就是 `busy`。已經開著的畫面要 `eca close` 再 `eca open` 才吃到新設定。
- **`"hold_when_context_over": N`**（規則檔的鍵，tokens，大於 0 的整數）：本來要馬上說或要進匯總的 `hold` 信，先估 agent 現在的 context；超過 N 就留著（`now` 照樣馬上說），下一次匯總再估一次；`X/log` 記一行 `<時間> mail_gate: context <n> tokens is over hold_when_context_over <N>: <k> letter(s) held until it is not (#a #b); "now" letters are told all the same`（留著的是同一批就不再記）。context 怎麼估：eca（`X/eca/session.json` 是 claude）讀 Claude Code 的對話檔 `<CLAUDE_CONFIG_DIR 或 ~/.claude>/projects/*/<session>.jsonl`，只從檔尾讀（先 256 KiB、不夠再 4 MiB），取最後一筆主對話（不是 subagent 的）assistant 的 `usage`：`input_tokens + cache_read_input_tokens + cache_creation_input_tokens`；那之後有 `compact_boundary`＝剛壓過、不知道。不是 eca 的看 `agent tokens -j` 的 `last.ctx`，沒有就 `last.in`（一次問模型一個來回，就是那次的 context）；eca 的 `last.in` 是一輪所有來回加總、不能用，只看 `ctx`。都不知道＝當沒超過，不會因此漏說。

規則檔：先看 env `AOS_MAIL_GATE_RULES`（hook 拿到的是 agent 的 env），沒有就看 agent 原始碼夾的 `S/agent/mail-gate.json`（S 由 `X src` 問來）；沒有檔＝全部 `hold`（只比 `mail_notify` 少吵，不會漏）。檔壞了（不是 JSON、有不認得的鍵、欄位型別不對）＝當成沒有檔，在 `X/log` 留一行 `<時間> mail_gate: rules file … is not right (…); telling every letter as "hold"`（同一個毛病只記一次）。由上往下第一條中的算，都不中用 `"default"`（預設 `hold`）；`from`、`title` 是 glob（fnmatch，分大小寫，比整個值），`status`、`topic` 給字串或字串陣列（等於其中一個）；一條裡寫的欄全中才算中，信沒有那一欄就不中：

```json
{"rules": [
  {"from": "*/thinking-recorder", "status": "DONE", "topic": "quotes", "do": "drop"},
  {"status": ["BLOCKED", "NEEDS-USER", "FAILED"], "do": "now"},
  {"title": "urgent*", "do": "now"}
], "default": "hold", "hold_when_context_over": 150000}
```

## 檔案一覽

給人叫的（入口沒變）：

| 檔 | 做什麼 |
|---|---|
| `kernel` | kernel 常駐：`kernel K` 開 `K/.sock` 與 `K/kernel/.sock`（`K/kernel/` 底下只有這一個 sock，12-13），事情交給 `kernlib.Kernel`；12-09 起不帶參數、有 `AOS_PROC_SELF` 時以它當 K（被別的 kernel `kernel exec` 起來，`defs/kernel`）；結束時把 `K/state` 拿掉 |
| `eca-attach` | 12-11：`X/eca/.exec` 連到它（`ecalib.eca_dir` 放）：`aos exec X/eca open -a`（或 `--attach`）開畫面（請求 `eca open`）再把這個終端機接上去（`ecalib.attach`）；不是終端機回 2。`aos` 指令本身不在這夾，在 `proto9/aos/`（[README](../../aos/README.md)） |
| `agent-src` | 原始碼夾的 `.exec`（`defs/alice/.exec` 連到它）：不帶 argv、有 `AOS_PROC_SELF` 就起成一隻跑著的 agent（叫 `agent.run`）；`agent ask` 一次性；`agent llm|system|tools|hook` 唯讀 |
| `timerproc` | timer 0.2.0 的 timer proc（agent 起、不登記在 kernel；stdin 結束就停）；`agent timer add|rm|ls` 與讀時間在 `timercmds.py` |
| `mail-exec` | `X/agent/mail/.exec` 連到它：X 跑著就轉給 `X/agent/.sock`，停著時 put 放進 `X/agent/mail/spool/`（信的檢查與 spool 在 `mailspool.py`）。12-13 起新版的寄件人不跑它（見 `mailput.py`），只給還沒重起的舊版寄件人用，過渡期照擺 |
| `mail-put` | 12-13（線 alt-mailb-1213，寄信的根本解乙第 ① 筆；原名 `mail-door`）：叫的人自己 runtime 的寄信小工具 `mail-put <R>`，信從 stdin 給，在自己的行程裡做 `mailput.put_to`（不跑 R 的任何程式），給測試與腳本用；成功印 R 回的字或「R is not running…」（走退路時前面多一行），失敗第一行 `error: `。過渡期它也是 `R/agent/mail/door/.exec` 的內容（`maildoor.packed` 打包的 zip：它、`mailput.py`、`mailspool.py`、`kernfd.py`、`aoswire.py`），舊版寄件人跑 `door/.exec put` 時 R 從自己的路徑算（不跟連結） |
| `layout-check` | 根基佈局的提醒（請求規範第9條是建議）：`layout-check ROOT...` 不照建議擺的一行一個 `note: …`，都照擺印 `ok`，兩種都返回 0（用法錯、根基不在返回 2）；也看 kernel 留著的 proc 根基 |
| `fake-llm` | 假模型：最後幾句 user 寫 `use NAME {json}` 就回 call；`slow S`、`llmfail`、`badjson`、`park`、`usage A B`、`show …` 等 |
| `llm/litellm` | 真的 llm：llm 介面 ⇄ OpenAI chat completions，打本機 LiteLLM proxy；`--model` 必給；只准白名單前綴（預設 `chatgpt-`、`gpt-`、`deepseek-`，`AOS_LITELLM_ALLOW` 可換）；`--fresh` 只送這一輪；`--models` 列代理的模型；不讀、不送、不印任何金鑰（轉換的部分第十三輪搬進 `oailib.py`，跟 llm kernel 共用） |
| `llm-kernel` | llm kernel L：原始碼夾 S 的 `.exec`（`S/.exec` 連到它，模型與 preset 登記在 `S/llm/conf.json`，每次起來讀一次）；`kernel exec S` 起成一隻 proc：`L llm models|presets|status|call|queue|tokens|hook …`、`ctl stop`、`state`、`log`；忙閒（idle／busy／stopping）在 `L llm status`（＝`llm state`）與可讀檔 `L/llm/status`，`L/state` 只有 running／stopping（llm kernel 0.3.0）；模型可以是另一個 llm（根基＋argv，金鑰走 env）或 L 自己問的 OpenAI 式網址（`"openai"`，金鑰只放 Authorization）；12-09 起各部分是 mixin：`llmkconf.py`、`llmksend.py`、`prochook.py`，共用常數在 `llmkbase.py` |
| `aos-mcp` | 第十四輪：aos mcp，一支 stdio 的 MCP 伺服器，替一隻 agent（參數或 `AOS_AGENT_SELF`）列它自己的工具（`X agent tools ls -j`）、叫它的工具（`X agent tools call`）；取消、清單變了會通知 |
| `eca-llm` | 第十四輪：eca 的 llm（eca 第 5 條，CLI 轉接）：`eca-llm claude|codex|pi [旗標]`，一輪叫一次 CLI（接上 `aos-mcp`、接同一個對話），回 CLI 最後的回答；第十七輪起 claude 預設帶 eca-a2a（`--no-a2a` 關）；12-12：自己的旗標 `--fresh`（沒畫面時每輪一段新對話、不 `--resume`，id 照樣寫進 `X/eca/session.json`；eca 第14條），帶它的 eca 不壓縮（`agent compact` 退 0 說明 nothing to compact、`builtin/compact_auto` 略過）；回給 agent 的 usage 的 `calls` 改成 `turns`（CLI 的 `num_turns`：`usage.iterations` 只有最後一趟），ctx 照舊 |
| `eca.sh` | 第十四輪：接真的 CLI 的測試，要跑才跑（不進 `run.sh`）：`./eca.sh [claude|codex|pi] > eca-out.txt 2>&1`；第十六輪加了真的 Claude Code 的 eca-a2a；第十七輪起前半段寫 `--no-a2a`（看沒開 a2a 的畫面），a2a 那段不寫（預設開著） |
| `eca-a2a-hook` | 第十六輪：eca-a2a 掛在畫面裡 Claude Code 的 hook（`--settings` 給的）：`eca-a2a-hook X`，把收件口、收到了、答完了各記一行到 `X/eca/a2a/events.jsonl`，不印東西、一律返回 0；12-12 起 SessionStart 時也把 Claude Code 當下的 session id 寫回 `X/eca/session.json`（畫面裡 `/clear` 會換 id），沒開 eca-a2a 的畫面用 `eca-a2a-hook X session` 只做這件 |
| `eca-usage` | 12-12（原話第 431 段）：量 Claude 帳號的已用額度：`eca-usage [-t S] X`（X 是一隻畫面開著、閒著的 Claude Code eca），打 `/usage` 進畫面、讀面板、Escape 關掉，印一行 JSON `{"at", "windows": [{"title", "used_pct", "resets"}]}`；先問 `X eca peek status`、eca-a2a 的事件、看畫面，不確定閒著就拒絕（1，一個鍵都不送）；返回碼與限制在 [自己定的](docs/自己定的.md)「量已用額度」 |
| `eca-steps-hook` | 12-13（線 alt-steps-1213，做法頁 007 view-steps-plan）：畫面裡 Claude Code 的 PreToolUse、PostToolUse、PostToolUseFailure hook（`--settings` 給的，有沒有開 eca-a2a 都掛）：`eca-steps-hook X`，每叫一次工具前後各記一行到 `X/eca/steps/events.jsonl`，原樣、不解讀（記什麼、不記什麼、上限見下面「實作現況：步」）；只用標準庫與同夾的 `ecastepsmask.py`（遮金鑰）、不 import aos 的東西、不發請求、不叫別的程式；任何輸入 0.5 秒內回來；不印東西、一律返回 0（只看不擋）；`X/eca/steps/off` 在就不記 |
| `eca-steps-view` | 12-13（同上）：`eca-steps-view X`（或事件檔的路徑；`--stdout` 只印）把 `events.1.jsonl`＋`events.jsonl` 翻成 `X/eca/steps/view.jsonl`：一步一行（Pre 與 Post 用 session＋`tool_use_id` 配成一步），`read`／`wrote`／`ran`／`asked`，每項帶 `sure`，翻不出來的 `unknown` 附原因；可重跑，同一份事件翻兩次逐 byte 相同；怎麼翻見「實作現況：步」 |
| `eca-guard-hook` | 12-13（線 alt-guard-1213）：畫面裡 Claude Code 的 PreToolUse hook（只對 Bash），在指令**跑之前**擋三種失手：`eca-guard-hook X [--mode off\|log\|block]`；預設 off（沒有 `X/eca/guard/mode` 就等於沒掛）；見下面「護欄（guard）」 |
| `webchat` | 12-10：webchat proc W（見上面「webchat、webchat-llm、wca」）：原始碼夾的 `.exec`（`defs/webchat-fake/.exec`、安裝後 `src/webchat-maigpt/.exec` 連到它），`kernel exec S` 起；叫法與返回碼在檔頭與 `W webchat` 的 usage |
| `webchat-llm` | 12-10：wca 的 llm 轉接：`webchat-llm <W> [--model M] [--effort E] [-t S] [--keep]`，一次性的那種在這個檔，接著同一段的在 `wcllmconv.py` |
| `run-webchat.sh` | 12-10：webchat、webchat-llm、wca 的一鍵驗收（第 35～40 節，對 `tests/fake-page`）；`./run-webchat.sh > out.txt 2>&1`，整支上限 600 秒；暫存夾 `$RUN_WEBCHAT_SCRATCH`（預設 `~/.aos/scratch/agent-1207-webchat`） |

程式庫（Python 模組，都在這一層；`agent.py` 的各部分是 `Agent` 類別的 mixin）：

| 檔 | 管什麼 |
|---|---|
| `aoslib.py` | 共用的總名：12-09 起只把下面七個模組的名字轉出去（`import aoslib as L`、`L.<名字>` 照用；新程式也照這樣 import） |
| `aosargs.py` | 請求的字：會丟例外的 argparse（`UsageError`、`AP`）、話跟旗標（`parse_words`）、第3條a 的第一行（`argv_line`、`read_argv_line`）、`err_text`、`one_line`、絕對路徑檢查 `path_check` |
| `aoslog.py` | proc 的 log：log 行、`X/log` 修剪、開 log、`X log` 的尾巴 |
| `aospath.py` | 12-11：找旁邊的 `proto9/aos/`（`../aos` 或 `../../aos`）放進 `sys.path`，給 `AOS_DIR`、`AOS_BIN`；E 的模組要用 `aoswire`、`aosreq`、`aosmt` 都先 import 它 |
| `aoscaller.py` | 呼叫端的一次呼叫：跑 `.exec`（`run_capture`：逾時、取消、「起不來」）、發請求（`req_capture`，交給 `proto9/aos/` 的 `aosreq`） |
| `aosserve.py` | `.sock` 收的那邊：讀第一行、跑 handler、送收尾；停止收新連線、結束進行中的呼叫並等它們 |
| `aosdata.py` | 找檔規則與 role JSON、JSON Schema 小子集（`validate`）、讀 tooldef（`read_tooldef`、`TOOL_NAME`） |
| `kernlib.py` | kernel 本身（`Kernel` 類別）：名冊、開 sock、起一隻 proc 與它結束時收尾、停（`shutdown` 設 `closed`：之後不再起 proc，`ext rm kernel` 收的時候也用它）、log；`kernel` 與 agent（agent 也是 kernel）共用 |
| `kerncalls.py` | 12-09 從 `kernlib.py` 拆出來（三百行上限）：kernel 收到的呼叫 exec、kill、add、rm、ls、start、sleep、wake、procs、rename 與 `USAGE`，`Kernel` 的 mixin；12-14 起對一隻 proc 的 exec、start、wake、kill、sleep 在鎖裡查到就記「還沒回完」（`hold`／`release`），rename 看它 |
| `kernenv.py` | 12-14（kernel 第36條）：`exec --env NAME=VALUE` 的檢查（名字只收英數與 `_`、不以數字開頭；值不能有換行；不收 `AOS_PROC_SELF`、`AOS_KERNEL`、`AOS_MT_BUSY`、`AOS_OBJ`、`AOS_OP`）；說明裡只寫名字、不寫值 |
| `kernrename.py` | 12-14（kernel 第37條）：`kernel rename <id> <新名字>`：檢查、日誌 `K/kernel/rename.json`、搬本體（add 進來的只搬連結）、改名冊 |
| `kernreg.py` | 12-14 從 `kernlib.py` 拆出來：名冊 `K/kernel/registry.json` 的寫（暫存檔一建出來就是 0600，因為名冊記著 `--env` 的值）與讀；kernel 起來讀名冊時把做到一半的 rename 補完或退回 |
| `kernold.py` | 12-09：kernel 再起時看上次的 proc 還在不在（pid 與 env 的 `AOS_PROC_SELF`，或 `X/.sock` 還收連線），`kernlib` 起 proc 前用；12-14 加 `alive_under`：rename 前看舊本體底下還有沒有活著的（同上，再掃 `/proc` 看有沒有行程的 env 裡 `AOS_PROC_SELF`、`AOS_AGENT_SELF`、`AOS_KERNEL` 指在這個本體或它底下） |
| `agent.py` | `Agent` 類別本身（狀態、status、警告、存檔與再起 `save.json`）、`run`（起成一隻跑著的 agent：開 sock、當 kernel、收 spool、發 started、開 timer、停）、`ask_once`（一次性 ask）；`agent-src` 只 import 它 |
| `agentbase.py` | 大家共用的常數（內建事件、env 名、返回碼、逾時、timer／mail／compact 的設定）、行程 log、事件 id 檢查、ask／停的英文、`reply` 等小工具 |
| `agentsrc.py` | 原始碼夾：`load_source` 讀預設（llm、system、tools/、hooks/），與 `hook ls`、`tools ls [-j]`、`tools get` 的列法 |
| `agenttalk.py` | 說話：say、listen、ask（`-t`、`-k`）、chat |
| `agentround.py` | 迴圈與一輪：收話、問 llm、跑工具呼叫、結束（答到、停下等下一句、擱著、cancel、agent 停） |
| `agenttools.py` | 工具：送給模型的 tooldef、跑模型的工具呼叫、擴充 tools-call（`agent tools call`）、`agent tools …` |
| `agenthook.py` | hook：notify 一列、能擋的 gate、before_tool 換參數、emit、`agent hook …`、停時讓 notify 跑完 |
| `agentusage.py` | 用量：讀回覆的 `usage`、`last`／`total`、`llm` 事件、`agent tokens`；12-12：last 印 `turns N`（以前是 `calls N`；舊資料的 `calls` 讀得進來、不印；agent 第38、40條） |
| `agentctl.py` | 停與 `agent ctl pause|resume|cancel|retry`、丟停下的輪 |
| `agentcompact.py` | 擴充 compact：`agent compact [-k K] [指示]` |
| `agentgoal.py` | 擴充 goal：`agent goal …`、提醒 |
| `extdom.py` | 12-09（第 309～314 段）：ext 自己一份，不靠 agent：`read_ext` 讀原始碼夾某一級的 `.aosm` 指到的清單；本體的那份 meta.json（`meta_path`、`read_meta`、`carried`、`enlist`、`write_meta` 連同那一級的 `.aosm`，第 321～323、338～340 段）；`ExtList` 是一級的一份清單（`ext ls`、`ext add <名字>`：先帶上、成功才登記；`ext rm <名字>`（`rm`，12-12 第 417、418 段）：先拿掉、成功才寫檔，四鍵照改、`ext-deleted` 補名字，agent／eca／wca 拿不掉，拿掉時還有人需要的多印一行；本來就有的、認得但不能當場帶上的、帶上時要做的事由擁有者登記；也開 `X/ext/.sock`）。agent（三級）與單純的 kernel 都用它 |
| `agentext.py` | 12-09（第 336 段起）：子領域的登記表 `DOMS`、`register`（agent、eca 各一筆；`read_levels` 照它讀原始碼夾）。12-09（第 299 段）：帶哪些擴充：`read_ext` 讀 `S/.aosm` 指到的 meta 的 `"ext"`；`ExtMixin` 的 `has_ext`、沒帶時的回覆、as-kernel 的開與收（`kernel_open` 等，要時才建 `X/kernel/`）、工具的 `AOS_KERNEL`、eca 的 `--a2a-unlisted`；第 309～314 段：三級清單接到 `extdom`（`ext_plug`、`ext_call`），`X ext add kernel` 當場帶上（`kernel_take_on`：建、開 sock，不重起）；第 321～323、340 段：`ext_load` 起來時照本體的 meta.json（沒有就照原始碼夾）去帶，帶上了的才登記；12-12（第 417、418 段）：`ext rm`：`kernel_take_off`（先摘下再收，子 agent 記 sleeping、`X/kernel/` 留著）、`kernel_take_on` 帶回來時叫醒記 sleeping 的、`note_*`（拿掉時還有人需要的那一行）、`FIXED_WHY`（agent、eca、wca 拿不掉的原因）|
| `agentcalls.py` | 收到的呼叫怎麼分：proc 自己的（`ctl stop`、`state`、`src`、`log`、`cwd`）、`kernel …` 交給 kernlib（帶 as-kernel 的）、`agent …` 分給各部分、`agent history …` |
| `agentmedia.py` | 12-11 給圖（agent 第62～66條）：`--image` 的檢查（絕對路徑、看檔頭認 png／jpeg／gif／webp、每張 ≤ 5 MiB、一句最多 8 張）、把圖存進 agent 自己的夾、history 與 round 項的 `media`、不被指到的圖檔清掉；一次性 ask 的圖放暫存夾、問完刪 |
| `agenthist.py` | 12-11：`agent history ls|append|rm …` 從 `agentcalls.py` 搬出來（為了壓行數）；`ls` 印 `[image png 97B red.png] 原本的話`，`append --image` 只收 user |
| `agentmail.py` | mail 0.2.2 agent 這邊：`MailMixin`（put、send、ls、show、rm、new_mail） |
| `mailspool.py` | 12-09 從 `agentmail.py` 拆出來：信的檢查（mail 第2～4條）、spool、「X 沒在跑」的英文；`agentmail.py`、`mailput.py` 與 `mail-exec` 共用；12-13：`spool_put` 用 spool 夾的 fd 寫（`.名.tmp`、O_EXCL＋O_NOFOLLOW、0600、寫完改名），寫之前數整個 spool，滿了丟 `SpoolFull`；12-13 補（線 alt-mailb-1213b）：`check_letter` 拒有單獨代理字元（`\ud800` 沒配對，鍵或值、多深都算）的信、說哪一欄（`letter_bytes`），也拒「照信箱存的樣子重寫出來」超過 1 MiB 的信；`shown` 把不可信的字（收件人的話、路徑）弄成一行、控制與格式字元換 `?`、截 200 字 |
| `maildoor.py` | 12-12（線 alt-door-1212）收信入口 `X/agent/mail/door/`：`DoorMixin`（door 的 `.sock` 只收 put、其他拒絕並記 log；收兩個 spool；信箱上限）、`place_door`（起來時擺 `.sock`、`spool/`，過渡期也擺 `.exec`＝`packed()` 打包的 `mail-put`）；12-13 起寄信那邊的 `deliver` 只轉給 `mailput.put_to`，不再用 `run_capture` 跑收件人夾裡的程式 |
| `mailput.py` | 12-13（線 alt-mailb-1213）寄件人自己投遞：`put_to(R, raw)` 先查信（1 MiB）→ 從 R 起用 fd 一層層走（R 本身照連結，以下每層 O_NOFOLLOW，用 `kernfd`）→ `door`、`door/spool` 要是真的夾、主人是自己 → 連 `door/.sock` 送 put（連得上就交，連不上寫 `door/spool`）；R 回的字照 `said_text` 包，寄件人自己的判斷（逾時、太長、截短、對方忙）不包、不說「not sent」而說「不確定有沒有送到，重寄前先請對方看信箱」。退路 `old_put(R, raw)`＋常數 `OLD_WAY`（之後一筆拿掉）：door 不在、`R/agent/mail` 是夾、`R/agent/mail/.exec` 是連到 `mail-exec` 的連結、kernel 的 registry 沒說它被關（看得到才看）→ 照舊版的做法對 `R/agent/.sock` 送 `mail put` 或寫 `R/agent/mail/spool`，寄件人輸出與 log 各一行英文。12-13 補（線 alt-mailb-1213b）：R 有 NUL、單獨的代理字元或 `..` 的一段就不送（`root_why`；`..` 不先 normpath 合掉，免得 `/a/連結/../b` 被當成 `/a/b`；重複與結尾的斜線照收）；路上不論出什麼 OSError／ValueError 都回 `Put`、不往外拋；寫 spool 的就是查過的那份位元組、不重新編碼；對方 listen 佇列滿（connect 回 EAGAIN）跟「對方忙」同一句；kernel 的 registry 看得到卻讀不懂（不是一般檔、超過 4 MiB、不是 JSON）就不走退路、說原因；訊息裡的 R 與路徑都過 `mailspool.shown`。只用標準庫、`mailspool`、`kernfd`、`aoswire`（要打包進 door/.exec） |
| `proclib.py` | 第十三輪：不是 agent 的 proc 的共用部分（現在只有 `llm-kernel` 用）（寫 `X/state`、開 `X/.sock` 與 `X/<領域>/.sock`、`ctl stop`／`state`／`log`、SIGTERM、看叫的人有沒有整個斷線） |
| `oailib.py` | 第十三輪：llm 介面 ⇄ OpenAI chat completions 的轉換（從 `llm/litellm` 搬出來，`llm-kernel` 也用） |
| `ecalib.py` | 第十四輪：`eca-llm` 與 `agenteca.py` 共用：三家 CLI 的命令列（一輪的、畫面的）、怎麼接 `aos-mcp`、對話 id 記在 `X/eca/session.json`；第十六輪：`eca-llm` 自己的旗標 `--a2a`、`--a2a-wait` |
| `ecaa2a.py` | 第十六輪：擴充 eca-a2a：寫畫面的 `--settings`、讀 hook 記的事件、把話投進 Claude Code 的收件口、等收到與答完；12-12：沒開 eca-a2a 的畫面的 `--settings`（`X/eca/screen-settings.json`，只掛記 session id 的 hook）；12-13：兩種 `--settings` 都多掛 PreToolUse、PostToolUse、PostToolUseFailure 到 `eca-steps-hook X`（`steps_hooks`，matcher `*`） |
| `ecasteps.py` | 12-13（線 alt-steps-1213）：`eca-steps-view` 的本體：讀事件（型別不對的欄拿掉、記 `bad_fields`）、配成一步（`steps`、`line`：done／interrupted／failed／no-post／open，`pre_seen`；一步翻的時候出任何錯只那一步 `unknown`，`safe_line`）、各工具怎麼翻（`translate`）、寫 view 與它的上限（`write`，0600） |
| `ecastepsrun.py` | 12-13（同上，品管後拆出）：Bash 的一步（`bash`：每個程式、重導向、`cd`／`pushd`／`popd` 之後的夾與「不一定 cd 了」、`cleared` 清了哪些環境變數、`partial` 沒讀懂的部分） |
| `ecastepsbash.py`、`ecastepstable.py`、`ecastepsgit.py` | 12-13（同上）：Bash 裡每個程式讀了寫了什麼（`program_io`：讀的、寫的、只看名字的、find、sed、jq…；表外的 `known: false`）、選項怎麼拆（`split`：帶值的、黏在一起的、不認得的）、路徑怎麼接（`join`、`norm`，跟 anchor-1213 的 `events.norm` 同規則）；程式表在 `ecastepstable.py`，git 與 aos 在 `ecastepsgit.py` |
| `ecastepsprep.py`、`ecastepsinterp.py` | 12-13（同上，第二輪品管後）：翻之前先把指令整理好（`prepare`：簡單的 `{a,b}`／`{1..3}` 展開成多個字、`xargs -I` 的替換字在它底下每一層都標出來、`&` 丟到背景的那串放進自己的範圍）；直譯器的選項表（`run`：python／node／perl／ruby／lua 的 `-c`／`-e`、`-m`、帶值的選項；sh／bash／zsh 照 `ecashell.shell_args` 分 `-c`、腳本檔、stdin） |
| `ecaguard.py` | 12-13（線 alt-guard-1213）：`eca-guard-hook` 的判法：用 `ecastepsrun.bash` 讀 Bash（不另寫 shell 解析），三條規矩各說 allow／deny／unsure（`ls` 另有 note）與理由；暫存夾與 repo 的清單（`Places`） |
| `ecaguardscan.py` | 12-13（線 alt-guard-1213b）：`ecaguard.py` 的幫手（為了 300 行拆出來）：`$HOME` 先寫開、`env -C` 的夾、git 的 `--work-tree`／`--git-dir`、指令原文裡 `( )`／`{ }`／`$( )` 的巢狀（`ls` 在不在接管線的群組裡）、規矩一與三的字表 |
| `ecastepsmask.py` | 12-13（同上，品管後拆出）：`eca-steps-hook` 遮金鑰的規則（`MASKS`、`mask`）與遮之前先把輸入截到遮得快的大小（`bound`）；每條規則都不會回溯太多（見「實作現況：步」） |
| `ecashell.py`、`ecashellparse.py`、`ecashellword.py` | 12-13（同上）：anchor-1213 `lib/shell.lua` 的規則用 Python 重寫（分辨「當程式跑的字」與「資料」：`commands`、`program`、`reaches`；切指令在 `ecashellparse.py`、切一個字在 `ecashellword.py`，為了 300 行拆開）；比 shell.lua 多的見「實作現況：步」的「跟 shell.lua 不同的地方」。`tests/34j-steps-view.sh` 34j.14 對 shell.lua 比兩邊該相同的部分 |
| `ecamedia.py` | 12-11 eca 收圖（eca 第5條、eca-a2a 第8條，原話第 415 段）：`eca-llm` 把這一輪的圖寫成 `[aos image i/n] 路徑 (mime, "原檔名")` 幾行接在那句話後面、再一行請 CLI 自己讀；送前查檔（查不過回 2）、`--add-dir` 的夾、`permission_denials` 判斷、錯誤訊息的 `history entry N` |
| `ecausage.py` | 12-12（原話第 431 段）：`eca-usage` 用的：`parse_usage`（面板的字 → 窗的清單，純函式）、輸入框空不空（`input_state`，照抄 proto8 `screen_slash.py`）、`busy_shown`（`esc to interrupt`）、`typed_shown`、對畫面那台 tmux 的 `capture-pane`／`send-keys` |
| `agenteca.py` | 第十四輪：eca 領域（`EcaMixin`）：`X eca open|close|watch|peek`，畫面是 tmux（12-09 起每個畫面自己一台伺服器 `tmux -L <畫面名>`，不開在使用者平常那台；`ecalib.tmux_argv`、`attach_cmd`）；12-12：close（與 eca 被停時關畫面）後拿掉 tmux 留下的 socket 檔（`drop_socket`：只拿自己的、沒有伺服器在答的 socket） |
| `agenttimer.py` | agent 這邊的 timer：`TimerLink` 起 `./timerproc`、用 JSON 行講話、當掉再開、把 `agent timer …` 交給它 |
| `timercmds.py` | 12-09 從 `timerproc` 拆出來：timer proc 的 `agent timer add|rm|ls`（`TimerCmds`，`timerproc` 的 `Timers` 的 mixin）與讀時間（D、T、本地時間、格點） |
| `llmkbase.py` | 12-09 從 `llm-kernel` 拆出來：llm kernel 各部分共用的旗標、上限、逾時、usage、`Bad`、`utc_day` |
| `llmkconf.py` | 12-09 從 `llm-kernel` 拆出來：模型與 preset（`S/llm/conf.json`）、`llm models|presets`、讀 `llm call` 的 argv（`ConfMixin`） |
| `llmksend.py` | 12-09 從 `llm-kernel` 拆出來：送給模型（另一個 llm 或 OpenAI 式網址，金鑰換成 ***）、帳本與 `llm tokens`（`SendMixin`） |
| `prochook.py` | 12-09 從 `llm-kernel` 拆出來（原名 `llmkhook.py`），12-10 改成 proc 共用：領域名、事件清單、存檔路徑建構時給（`hook_setup`）；llm kernel 的 hook（`L/llm/hooks.json`、`llm hook …`、before_call 的擋與 notify 佇列）與 webchat 的 hook 都用它，`HookMixin` |
| `wcbase.py` | 12-10：webchat proc 各部分共用：usage、常數、預設設定 `CONF_DEFAULT`、功能名單 `FEATURES`、`Bad`（叫法不對，返回 2）、旗標怎麼分、`chars()`（UTF-16 單位）、時間格式、頁面回的代碼 |
| `wcconf.py` | 12-10：讀 `S/webchat/conf.json`（`port`、`limit`、`running`、`gap`、`timeout`、`token_file`、`max_sends`、`features`、`gone`），檢查、補預設 |
| `wcconv.py` | 12-10：對話與在對話上的呼叫：`W/webchat/convs.json`、`new`、`ls`、`rm`、`forget`、`queue`、`limit`、`send`（檢查、排隊、等分頁、逾時按停、留不留新開的那段）；`ConvMixin` |
| `wcpage.py` | 12-10：頁面那半：`Job`、127.0.0.1 上給分頁腳本的 HTTP（`/script/next` 長輪詢、`/script/beat` 心跳、`/script/answer`、`/script/log`、`/status`），分頁在不在線；`PageMixin` |
| `wcllmtext.py`、`wcllmcall.py`、`wcllmconv.py` | 12-10：`webchat-llm` 拆出來的三塊：貼上去的字與讀回答（攤平、`aos-calls` 區塊、切到上限）；對 W 的呼叫與返回碼對應（一份總預算 `-t`）；接著同一段（`X/wca/conv.json`、只送新的、超過上限回 6） |
| `agentwca.py` | 12-10：wca 在跑著的 agent 上：怎麼算是 wca（`wca_llm`）、`X wca conv|new`、轉接的警告進 status 與 `X/log`、返回碼 6 → compact → `ctl retry`；`agent.Agent` 的 mixin |

範例與出廠的：

| 檔 | 做什麼 |
|---|---|
| `defs/eca/` | 第十四輪：eca 的範例原始碼夾：`.exec`、`agent/llm`（`eca-llm claude --model haiku`）、`agent/system.md`；每一級一個 `.aosm`（`"meta"`）：`meta.json`（agent、eca、kernel）、`agent/meta.json`（五個 agent 擴充全列）、`eca/meta.json`（eca-a2a）（第 299、313、338～340 段） |
| `defs/human/` | 12-09（第 303、304、307 段）：人當一隻 agent 的原始碼夾：`.exec`、`agent/llm`（`../../../human-llm --mode ack`）、`agent/system.md`、每一級一個 `.aosm`（`"meta"`）：`meta.json`（agent）、`agent/meta.json`（ext 只列 llm-self）；沒有工具、沒有 hook |
| `defs/webchat-fake/` | 12-10：webchat proc 的測試用原始碼夾：`.exec` 連到 `./webchat`、`webchat/conf.json`（埠 0、`rm`、`model`、`effort`） |
| `defs/wca-fake/` | 12-10：wca 的測試用原始碼夾（`agent`、`wca` 兩級，`llm-self`、`compact`、`tools-call`，一支 `echo` 工具）；`agent/llm` 由測試寫（要 W 的路徑） |
| `human-llm`、`hu` | 12-09：人那隻的「llm」（`--mode ack|park [--desk DIR]`，不叫模型）與人用的小幫手 |
| `defs/kernel/` | 12-09（第 297 段）：kernel 的原始碼夾，`.exec` 連到 `./kernel`、`.aosm` shallow；`kernel exec` 它就在那個 kernel 底下起一個 kernel（不帶參數、根基是 `AOS_PROC_SELF`，log 由上一層開好；上一層 sleep／kill／自己停時它把底下的放去睡再結束，起回來時叫醒）。手動帶參數叫它的 `.exec` 回 2 |
| `defs/alice/` | 範例原始碼夾：`.exec`、`agent/llm`、`agent/system.md`、`agent/tools/{echo,add}`、`agent/hooks/before_tool/blockable/deny-danger`、`agent/hooks/new_mail/notify/mail_notify`；每一級一個 `.aosm`（`"meta"`）：`meta.json`（agent、kernel）、`agent/meta.json` 全列、`eca/meta.json`（eca-a2a；llm 換成 `eca-llm` 時用）（第 299、313、338～340 段） |
| `tools/` | 範例工具：`echo`、`fail`、`notool`（檔案）、`add/`、`sleep/`（資料夾＋`tooldef.json`） |
| `builtin/` | 出廠附的：`goal_done`（工具）、`goal_remind`（done 的 notify hook）、`mail_notify`（new_mail 的 notify hook）、`mail_gate`（可取代 mail_notify，掛 new_mail、status 與 eca_stop，預設不掛；見「怎麼跑」最後）、`compact_auto`（llm 的 notify hook，預設不掛） |

測試：

| 檔 | 做什麼 |
|---|---|
| `run.sh`、`out.txt` | 一鍵驗收與上一次的結果；`run.sh` 依序 source 下面的檔 |
| `tests/lib.sh` | 共用函式：`ok`、`no`、`x`、`t`、`xt`、`c`、`waitfor` 與幾個小查詢 |
| `tests/fixtures.sh` | 第 1 節之前的準備：測試用的 hook、工具、`.in/.out` 與 `.sock` 小伺服器、kernel `$K`、`newagent` |
| `tests/01-call-format.sh` … `tests/22-round17.sh`、`tests/13-end.sh` | 每一節一個檔（見下一節的表；第 15、16 節 12-09 起各分兩個檔，後半是 `tests/15b-round11-agent.sh`〔15.5 起〕、`tests/16b-round12-timer-mail.sh`〔16.3 起〕，`run.sh` 緊接著前半 source）；第 17 節是第十三輪（llm kernel），第 18 節是第十四輪之一（擴充 llm-self），第 19 節是第十四輪之三（aos mcp 當 MCP client 打、`eca-llm` 與 eca 領域不起 CLI 的部分），第 20 節是第十五輪（找法從深的開始、llm 回 3 再失敗再答、洞 173、畫面開著時擋掉、llm kernel 相對路徑、tooldef 0.3.0），第 21 節是第十六輪（eca-a2a 用假的 `claude` 與假收件口、洞 179～181），第 22 節是第十七輪（第3條a：自己執行、`.sock`、`.in/.out`、kernel procs 拿到一樣的參數，三種格式不對，`proto9/tool` 的 call.py；eca-a2a 預設開著） |
| `tests/23-catchup.sh` | 第 23 節（12-09 線 p9-catchup-1209）：`agent tools add --name` 與 `aos-mcp` 兩邊的工具名字（tooldef 第1條）；跑 `tests/shell.sh`、把它的 PASS／FAIL 算進總數 |
| `tests/nocli.sh` | 12-09：測試的保險，`run.sh`、`install/test.sh`、`tool/test.sh` 一開頭 source：PATH 上放著 `claude`、`codex`、`pi` 的夾整個拿掉（之後還找得到就拒跑，`python3` 之類跟著被拿掉也拒跑），暫存夾超過 72 字拒跑（畫面那台 tmux 的 socket 在它底下 34 字，socket 路徑最多 107 字；`aoslib` 會繞過長路徑，tmux 不會）；所以忘了放假 CLI 的測試只會拿到「not on PATH」，叫不到真的。`eca.sh`、`real.sh` 不 source |
| `tests/27-nocli.sh` | 第 27 節（12-09 線 p9-kernlib-split-1209）：用只會留記號的「真」CLI 驗 `tests/nocli.sh` 擋得住：拿掉那夾後 `eca-llm claude` 回 not on PATH、記號沒出現；`python3` 跟 `claude` 同夾、暫存夾太長，`run.sh` 都在第一項之前拒跑 |
| `tests/28-kernkern.sh` | 第 28 節（12-09 第 297 段）：kernel 底下的 kernel，兩層、三層（kernel → kernel → kernel → agent）；`ls -l`、`procs`、直接叫根基；上一層 sleep／wake、kill／start、自己停再起、整棵 kill -9 後 start，樹都回來 |
| `tests/29-pits.sh` | 第 29 節（12-09 第 297 段）：停了的 proc 不留 `X/state`、`X/agent/status`（`X state` 回 127；kill -9 的由 kernel 拿掉）；原始碼夾裡指不到東西的工具／hook 連結有警告；`aos exec` 碰到有執行權的文字檔一行英文、回 126 |
| `tests/30-ext.sh` | 第 30 節（12-09 第 299、300 段）：帶哪些擴充：清單空的、只列 as-kernel 的、列了認不得名字的、沒寫的、meta 不是 JSON 的；kill／start 不重讀、rm＋exec 才換；eca-llm 的 `--a2a-unlisted` |
| `tests/31-ext-domain.sh` | 第 31 節（12-09 第 309～314 段）：三級的 `ext ls`、`ext add`：`X ext add kernel` 當場成為 kernel（不重起、同一個 pid、`X/kernel` 立刻叫得到、工具的 `AOS_KERNEL` 變成自己、底下起子 agent）、`X agent ext add goal`、`X eca ext add eca-a2a`；kill／start 後還在；原始碼夾的 meta 不改；認不得、不能當場帶上的回 1；單純的 kernel `K ext ls` → kernel |
| `tests/32-ext-meta.sh` | 第 32 節（12-09 第 321～323、333、335 段）：清單在本體的 `X/meta.json`、`X/agent/meta.json`、`X/eca/meta.json`（`ext`、`ext-original`、`ext-added`、`ext-deleted`）：第一次起來抄原始碼夾、不是 eca 沒有 `X/eca/`、`add` 寫檔、`save.json` 沒有清單、停著手改 `ext` 再起算數、加回被刪的、沒有 `ext` 鍵時用另外三個算、認不得的不登記、寫壞的不覆寫、`X/meta.json` 裡別的鍵留著、換成 eca 起來才寫 `X/eca/meta.json`、單純的 kernel 不存檔 |
| `tests/33-ext-subdomain.sh` | 第 33 節（12-09 第 336 段）：子領域登記在一處：原始碼夾自己的 `.exec` 先 `agentext.register('fake', …)` 再跑 `agent-src`，別處不改，就有 `X ext ls` 列 fake、`X fake ext ls|add`、`X/fake/meta.json`、停了再起還在；沒登記的回 2 |
| `tests/34-ext-register.sh` | 第 34 節（12-09 第 337～340 段）：清單是登記的結果：清單寫了 eca 但 llm 不是 `eca-llm` 不登記、一行 warning；`add kernel` 建不起來時什麼都不登記；跑著時手改 `X/meta.json` 不改變實際；`eca-llm` 但清單沒寫 eca 照實登記；換回普通 llm 再起，eca 進 `ext-deleted` |
| `tests/34b-media.sh` | 第 34b 節（12-11 給圖，線 p9-media-impl-1211）：`--image` 的檢查與錯誤字樣（都回 2）、存與清、history ls／append、腦不收圖（ask 回 3、`llm failed: …`、`ctl cancel`／換腦後 `ctl retry`）、一次性 ask、fake-llm 的圖記號；34b.17～20：litellm 與 llm kernel 帶圖（data URL、沒登記回 2） |
| `tests/34c-ext-rm.sh` | 第 34c 節（12-12 補 rm，第 417、418 段，線 p9-extrm-impl-1212）：`X ext rm kernel`（pid 不變、子 agent 記 sleeping、`X/kernel/` 留著沒有 sock、`X kernel ls`／`exec` 回 2、四鍵、`AOS_KERNEL` 回上一層、`ext add kernel` 叫醒、停了再起不是 kernel）、`rm agent`／`eca`／不認得／沒帶的返回碼、goal 連目標清掉、四鍵的 original／added／deleted、停著手改進 `ext` 的也補 deleted、tools-call／compact／llm-self／eca-a2a 的拿掉、meta.json 寫壞、單純的 kernel 與正在停回 1、少名字多名字回 2 |
| `tests/34e-mail-gate.sh` | 第 34e 節（12-12 原話第 472、473 段，做法頁 004 第一層；不用 41 是因為 `run-webchat.sh` 收 35～49；34e.10～18 是收信入口，34e.19 是 12-13 寄件人自己投遞：reply_to 指到假夾不跑、R 底下的連結拒、`/etc` 拒、spool 滿、2 MiB 不進 spool、退路跑著／停著與那一行、被關的不走退路、注入字照包、逾時與截短不說 not sent、對方忙）：`builtin/mail_gate`：沒有規則檔閒著收信＝跟旁邊一隻 `mail_notify` 同一句、同一個 `--from`；忙時三封、一封忙時讀掉→轉閒只有一則匯總列兩封、匯總那一輪結束不再說；沒未讀不說；`drop` 哪則通知都沒有但 `mail ls` 有；`now`（status 陣列、title glob）忙時也馬上說；規則檔不是 JSON、型別不對＝當沒有、`X/log` 各一行、不漏；`S/agent/mail-gate.json` 與範本掛法；再起時 `unread` 走匯總 |
| `tests/34g-mail-gate-eca.sh` | 第 34g 節（做法頁 004 第二層；34f 另有人用）：有畫面的 eca（第 21 節的替身 claude，從 `tests/21-round16.sh` 抽出來）——畫面裡人打字那一輪 `X/eca/busy` 在、agent 本身 idle：`hold` 信不說、`now` 信馬上投進畫面；那一輪 Stop 後記號拿掉、`eca_stop` 發出、留著的那封一則匯總、只說一次；a2a 那一輪不留記號；hook 單獨試（`/` 開頭不寫、StopFailure／SessionStart／Stop 拿掉）；超過 3 小時的記號、Esc 中斷過、畫面關了＝不算忙。context：對話檔最後一筆 46002（後面還有約 1 MB 別的行、一筆 subagent 的）超過 40000＝留、`X/log` 一行、`now` 照送、再轉閒同一批不再記、新一筆 1003 後匯總說出；壓過（compact_boundary）、沒有對話檔＝當沒超過；不是 eca 的看 `agent tokens` 的 `last.in`；鍵給 0＝規則檔不對 |
| `tests/34n-kname.sh` | 第 34n 節（12-14，線 wsl-kname-1214，kernel 第35條）：`kernel exec --name`：給的名字就是 proc id（`ls`、根夾、`AOS_PROC_SELF`）、跟 `--cwd` 順序不拘、64 字可以；不合的名字（空、`.`、`..`、以 `-` `.` 開頭、含 `/`、空白、非 ASCII、65 字）與撞名（跑著、停著、add 進來的、`procs` 裡留著的夾）都失敗、沒留下東西、不加編號；不給 `--name` 照舊（basename、撞名加 `-2`） |
| `tests/34o-kenv.sh` | 第 34o 節（12-14，線 kernel-env-mv-1214，kernel 第36條）：`kernel exec --env`：target 拿到（蓋過 kernel 自己的、好幾個、同名用後面的、空值、值裡再有 `=`；跟 `--cwd`、`--name` 順序不拘）；名字不合、沒有 `=`、值有換行、kernel 自己給的五個名字都失敗、什麼都不起、說明裡沒有值；`--env AOS_MTPP` 只進 target；名冊 0600（先放一個 0644 的暫存檔也一樣）、`ls -l` 不列；起來就結束的失敗說明、kernel 與 proc 的 log 都沒有值；start、wake、kernel 停了再起都帶同一組；kernel 底下的 kernel 一層層往下、agent 當 kernel 也往下傳 |
| `tests/34p-krename.sh` | 第 34p 節（12-14，線 kernel-env-mv-1214，kernel 第37條）：`kernel rename`：running 拒絕、停著與睡著的改成（本體整個搬：log、starts；target、`--cwd`、`--env`、狀態照舊；睡著的改名後 kernel 再起照新名字叫醒）；找不到、名字不合（10 種）、新舊同名、撞名（跑著、停著、add 進來的、`procs` 裡留著的夾）、參數數目不對都拒絕、什麼都沒改；add 進來的只改連結；舊本體底下還有活著的（env 指著它的行程、被 kill -9 的 kernel 底下還在跑的）拒絕、收掉就改成，底下的 proc 跟著過去、再起照新根起；agent 當 kernel 時也收 rename、改名後歷史還在；還有呼叫沒回完的拒絕（在行程內測）；做到一半 kernel 死了（手放日誌）再起時補完、退回、已做完的只拿掉日誌 |
| `tests/21b-media.sh` | 第 21 節的續（12-11 eca 收圖，由 `21-round16.sh` 結尾 source）：21.14～21.20，`-p` 的圖行與 `--add-dir`、只有圖、查檔回 2、codex／pi 回 2、`permission_denials`、畫面開著投圖、`--no-a2a` 擋後 eca close 重跑 |
| `tests/22b-usage.sh` | 第 22b 節（12-12，原話第 431 段，`run.sh` 接在第 22 節後面 source）：`eca-usage` 與 `ecausage.parse_usage`：兩窗、三窗含 "Current session"、0%／100%、沒有任何窗；替身 claude 畫面（框、`❯`、raw 讀鍵、`/usage`＋Enter 出面板、Escape 關）上讀到、各種拒絕（沒 agent、不是 eca、codex、畫面沒開、agent 忙、畫面有 esc to interrupt、輸入框有字、eca-a2a 的一輪沒完）都一個鍵沒送、同時有人打字時退回不按 Enter、沒面板與讀不到窗回 4；全節沒有一句送到模型 |
| `tests/35-webchat-core.sh` … `tests/40-wca.sh` | 12-10（線 p9-wca-1210）：只在 `run-webchat.sh` 裡跑（不進 `run.sh`）。35 webchat proc 的核心、36 其餘（rm、功能、`-t` 與排隊、頁面的代碼、分頁不見、停、`max_sends`、`--from`、log 不洩）、37 hook（`before_send`）、38 `webchat-llm` 一次性、39 接著同一段（`X/wca/conv.json`、超過上限）、40 wca（`wca conv|new`、compact 後重試、不帶 compact、`ctl stop`） |
| `tests/fake-page` | 12-10：假分頁：照 W 的協定長輪詢、記憶體裡有很多段對話（p1、p2…），模式（echo、slow、notsent、sent、gone、human、vanish、calls…）從檔裡讀、測試中途可以改；測試的每一節都用它 |
| `eca.sh`、`eca-out.txt` | 接真的 CLI 跑 eca 與上一次的結果（不在 PATH 或沒登入的標 SKIP） |
| `real.sh`、`real-out.txt` | 真模型跑幾題與上一次的結果（proxy 沒開就 SKIP） |

舊紀錄（照原字從 README 搬來）：

| 檔 | 內容 |
|---|---|
| [docs/各輪紀錄.md](docs/各輪紀錄.md) | 第一～十二輪各做了什麼、各輪的結論與結果、「改掉的」 |
| [docs/自己定的.md](docs/自己定的.md) | 規範沒說或叫我們自己定、原型自己取的做法（成敗、收尾、找法、逾時、警告…） |
| [docs/洞1到99.md](docs/洞1到99.md) | 第一～十輪碰到的洞 1～99 與當時怎麼處理 |
| [docs/拆檔前的檔案表與跑法.md](docs/拆檔前的檔案表與跑法.md) | 拆檔前的「夾裡有什麼」「一鍵重現」 |

## 每份規範做到哪

條號照 `proto9/spec/aos/` 各檔的編號（版號是原型照的那一版）；「run.sh 節」是 `tests/` 的檔（舊節裡也有跟著改的項，細節在 [各輪紀錄](docs/各輪紀錄.md)）。

| 規範（版號） | 在哪做 | run.sh 節 | 沒做、沒測的 |
|---|---|---|---|
| [base](../../spec/aos/base.md) 0.4.0（呼叫規則、佈局；第4條找法預設從深的開始〔第十五輪〕；第3條a 帶空白的參數寫成 JSON 字串〔第十七輪〕；第9條是建議，layout-check 只提醒） | `aoslib.py`、`aospath.py`（請求與找 metatable 在 `proto9/aos/`）、`layout-check`；出廠定義夾的 `.aosm` | 1、4.2、4.3、14（14.8、14.12～14.14）、15.3、20.1～20.5 | |
| [kernel](../../spec/aos/kernel.md) 0.3.1（agent 也是 kernel 搬成擴充 as-kernel 0.1.0；12-09 起看原始碼夾的清單，第 299 段） | `kernlib.py`、`kerncalls.py`、`kernel`；agent 也是 kernel：`agent.py` 的 `run`、`agentcalls.py`。12-14 起 `exec --name <名字>`（kernel 0.8.0 第35條，線 wsl-kname-1214）：proc id 就用給的名字；名字只收英數與 `_` `-` `.`、不以 `-` `.` 開頭、最長 64，不合或已經有同名的（含停著的、add 進來的、`K/kernel/procs` 裡留著的夾）都失敗、什麼都不起、不加編號。同日 `exec --env NAME=VALUE`（kernel 0.9.0 第36條，線 kernel-env-mv-1214，`kernenv.py`）：跟著這隻 proc，start、wake、kernel 再起都帶，值不進 log、失敗說明、`ls`，名冊 0600；`rename <id> <新名字>`（kernel 0.10.0 第37條，`kernrename.py`）：只改停著、睡著的，add 進來的只改連結，做到一半 kernel 死了再起時補完或退回 | 2、14、15.1、34n、34o、34p | `rename` 的「還有呼叫沒回完」只在行程內測（從外面打不中那個空檔） |
| [proc](../../spec/aos/proc.md) 0.4.1 | `agent.py`（state、status）、`agentcalls.py`（ctl stop、state、src、log、cwd、未知呼叫回 2） | 3、14.5、15.2 | |
| [hook](../../spec/aos/hook.md) 0.1.0 | agent 這邊 `agenthook.py`；llm kernel 這邊 `llm-kernel` | 10、15.4、17.9～17.11 | 第 13 條（同時是 agent 和 llm kernel 的物件）：原型沒有這種物件，沒測到（洞 143） |
| [llm](../../spec/aos/llm.md) 0.1.1 | `agentround.py`（叫 llm、擱著）、`fake-llm`、`llm/litellm` | 8、8a、8c、8b、15.5；real.sh | |
| [agent-src](../../spec/aos/agent-src.md) 0.2.1 | `agent-src`、`agentsrc.py`、`agent.py` 的 `ask_once` | 4、15.7 | |
| [tooldef](../../spec/aos/tooldef.md) 0.4.0（第十五輪：name 的字、description 可空、只讀 stdout；第十六輪：叫工具也只交 stdout，stderr 只記位元組數） | `aoslib.read_tooldef`、`agenttools.py`、`tools/` | 9、20.11、21.12 | |
| [agent](../../spec/aos/agent.md) 0.4.1（第1條話跟旗標怎麼分，第十六輪，`aoslib.parse_words`；第3條a 的引號，第十七輪） | `agent.py` 與各 mixin：說話 `agenttalk`、一輪 `agentround`、工具 `agenttools`、事件與 hook `agenthook`、ctl `agentctl`、history 與各呼叫 `agentcalls`、存檔與再起 `agent.py`、用量 `agentusage`、timer `agenttimer`、mail `agentmail` | 5、6、7、11、14、15.5、16.1、21.11 | 第 42 條（不記帳）沒東西做；goal set、mail send、compact 也照第1條分，比條文多（洞 190） |
| [timer](../../spec/aos/timer.md) 0.2.1（agent 第 51～55 條） | `timerproc`、`agenttimer.py` | 16.3 | 第 4 條「最多晚 1 秒」只測了每秒叫得到；第 5 條的休眠、時鐘往後調；第 9、10 條沒東西做 |
| [mail](../../spec/aos/mail.md) 0.3.0（12-13 起寄件人自己投遞、不跑收件人的程式：寄信根本解乙第 ① 筆，條文還沒進，見下面「實作現況」；agent 第 56～60 條；send 的話跟旗標照 agent 第1條，洞 190）；12-12 跟上 0.5.0 的三樣（topic 與 `ls --topic`、起來時 new_mail 帶 `unread`、mail_notify 寫短名＋完整根基，第 451 段）；0.6.0 的 topic、0.7.0 的 title 不收 TAB 與其他控制字元（send、put 都擋；已收下與停著時先放好的舊信不重查，ls 與 mail_notify 印成空白） | `agentmail.py`、`mailput.py`、`maildoor.py`、`mail-put`、`mail-exec`、`builtin/mail_notify`、`mailspool.py` | 16.4（0.5.0～0.7.0 的在 16.4 後段）、21.2（eca-a2a 寄件人不截短）、34e.10～34e.19、34h.4～34h.4e | 第 10 條沒東西做；put 碰到「正在起、`.sock` 還沒開」那一瞬間 |
| [ext/goal](../../spec/aos/ext/goal.md) 0.2.0（goal set 的話跟旗標照 agent 第1條，洞 190） | `agentgoal.py`、`builtin/goal_done`、`builtin/goal_remind` | 12 | |
| [ext/tools-call](../../spec/aos/ext/tools-call.md) 0.1.0 | `agenttools.py` 的 `tools_call` | 15.6；real.sh 4d | |
| [ext/llm-self](../../spec/aos/ext/llm-self.md) 0.1.0（第十四輪） | `agenttools.py` 的 `llm_env`（`agentround.py`、`agentcompact.py` 叫 llm 時用）；第 2 條的 `--from` 現在要發請求的自己寫（`aos` 不再補） | 18.1～18.2、9.6 | 第 1 條第二句（llm 走 `.sock`、`.in/.out` 拿不到 env）管不到、沒測；compact 叫 llm 也給，沒另測 |
| [eca](../../spec/aos/eca.md) 0.6.0（第十四輪做；第十七輪：eca-a2a 預設開著、洞 187 照原型；第十五輪：peek status 第一行不加 `agent: `、畫面開著時 llm 那條路擋掉；第十六輪：close 後重跑） | `agenteca.py`（第 1～4 條，畫面是 tmux）、`eca-llm`、`ecalib.py`（第 5、6、8 條）、`aos-mcp`（第 5 條的工具） | 19、20.9、21.9、21.10；`eca.sh`（真的 CLI） | 第 1 條 `-a` 只有自己執行時能用，原型的 eca 領域只經 `.sock` 來，一律回 2；第 3 條 watch 只看得到 history（CLI 自己叫的工具看不到）；第 2 條：畫面不是 close 關的也重跑，比條文多（洞 187）；第 7 條照規範不管 |
| [ext/eca-a2a](../../spec/aos/ext/eca-a2a.md) 0.3.1（第十六輪做 0.2.0；第十七輪起預設開著，使用者第 263 段） | `ecaa2a.py`、`eca-a2a-hook`、`eca-llm`、`agenteca.py`（開畫面時的 `--settings`） | 21.1～21.10；`eca.sh`（真的 Claude Code） | 只有 Claude Code 有收件口；開關是 llm argv 的 `eca-llm` 自己的旗標：第十六輪寫 `--a2a` 才開（洞 183），第十七輪起不寫就開、`--no-a2a` 關、CLI 的旗標裡有自己的 `--settings` 也當作沒開（洞 197）；格式靠 Claude Code 沒寫成文件的內部做法（洞 182）；回覆不帶 usage；畫面的資料夾要信任過（洞 185） |
| aos mcp（第十四輪自己定的；spec-1209 寫成擴充 [aos-mcp](../../spec/aos/ext/aos-mcp.md) 0.1.0，第1～5條對過，一樣） | `aos-mcp` | 19；`eca.sh` | 條文見 [docs/自己定的.md](docs/自己定的.md) 第十四輪之三、洞 166 |
| [ext/compact](../../spec/aos/ext/compact.md) 0.2.0（compact 的話跟旗標照 agent 第1條，洞 190） | `agentcompact.py`、`builtin/compact_auto` | 16.2；real.sh 4e | 第 6 條的「沒設 llm」（llm 沒辦法取消設定）；第 10 條是提醒 |
| [llm-kernel](../../spec/aos/llm-kernel.md) 0.3.2（忙閒搬進 `L/llm/status`，第十四輪；`conf.json` 的相對路徑，第十五輪） | `llm-kernel`、`proclib.py`、`oailib.py` | 17.1～17.15、20.10；real.sh 6 | 第 6 條「從 L 的 env 讀金鑰」做了沒測（要另起一個帶金鑰 env 的 kernel，第 10 條又說別這樣做）；第 10 條是提醒；第 4 條「整個斷線」只認 `.sock` 進來的（L 不開 `.in/.out`） |
| [webchat介面](../../spec/aos/webchat.md) 0.1.0（12-10，線 p9-wca-1210） | `webchat`、`wcbase.py`、`wcconf.py`、`wcconv.py`、`wcpage.py`、`prochook.py` | 35～37 | 第11條的 `model`、`effort` 只在假頁面驗；真頁面的選模型留給使用者（第五站界線） |
| [wca](../../spec/aos/wca.md) 0.1.0（12-10） | `webchat-llm`、`wcllm*.py`、`agentwca.py` | 38～40 | 真模型照不照工具約定、超過上限的真頁面反應：實機驗證（見 [maigpt-1209](../maigpt-1209/README.md)）才看得到 |
| **給圖（12-11，原話第 412、414、415 段，線 p9-media-impl-1211）**：[agent](../../spec/aos/agent.md) 0.8.0 第62～66條；[llm](../../spec/aos/llm.md) 0.3.0 第8條；[llm-kernel](../../spec/aos/llm-kernel.md) 0.5.0；[ext/compact](../../spec/aos/ext/compact.md) 0.2.1；[eca](../../spec/aos/eca.md) 0.16.0、[ext/eca-a2a](../../spec/aos/ext/eca-a2a.md) 0.4.0；[wca](../../spec/aos/wca.md) 0.2.0（上面各列寫的版號是當時的，給圖這一版看這一列） | agent：`agentmedia.py`、`agenthist.py`、`agenttalk.py`、`agentround.py`、`agent-src`；llm：`oailib.py`、`llm/litellm`、`llmksend.py`、`fake-llm`；llm kernel：`llmkconf.py`（模型在 conf.json 登記 `"media": ["image"]` 才送得出圖，沒登記回 2；出廠 `fake` 有）、`llm-kernel`；eca 的轉接 `eca-llm`＋`ecamedia.py`：收圖（第 415 段：把圖的路徑寫進那句話、Claude Code 自己讀；codex、pi 回 2）；wca 的轉接 `webchat-llm`：回 5 | 34b、21.14～21.20、40.15 | chat 不收圖；luna 實機 3 次對（左半 Blue、右半 Green、經 llm kernel Red），haiku 實機 3 次對（`-p` 兩次、畫面一次，見各輪紀錄） |
| **畫面外那一輪（12-12，原話第 461、462 段，線 alt-ecaround-1212）**：[agent](../../spec/aos/agent.md) 0.10.0 第67條（llm 的上限）；[eca](../../spec/aos/eca.md) 0.18.0 第1條（畫面外有一次問模型在跑時不開畫面、`eca open --wait [S]`）、第12條（eca 的上限預設 10800 秒） | 上限：`agentround.py` 的 `llm_limit`、`h_llm_timeout`（`X agent llm timeout [<秒數> \| default]`）、`cut_note`（再送時的提醒行，只在送出去的那份）、`finish` 的 `cut`；`agent.py` 存 `llm_timeout` 與停著的輪的 `cut`；`agentsrc.py` 讀 `S/agent/llm-timeout`；`agentcompact.py` 同一個上限；拒開：`agenteca.py` 的 `screen_claim`、`llm_begin`／`llm_end`（一輪與 compact 那一次都標）、`open_args`；`eca-attach` 收 `open -a --wait [S]` | 8.13、25.8～25.12 | 拒開只看 agent 這邊有沒有一次問模型沒回，不看 CLI 實際在不在跑；畫面開著時起、畫面不在了還沒回的那一次也算在跑（少見，照樣擋）；真的 Claude Code 沒實機試 |
| **快取用量的帳（12-12，原話第 464、465 段，線 alt-usage-1212）**：[agent](../../spec/aos/agent.md) 0.11.0 第38～40條（usage 多五個鍵 cache_read、cache_write、fresh、calls、ctx；total 加前三個；`agent tokens` 多印）；[eca](../../spec/aos/eca.md) 0.19.0 第13條（`X/eca/usage.jsonl`）、第12條補字；[ext/compact](../../spec/aos/ext/compact.md) 0.2.2 第8條（自動壓先看 ctx） | `eca-llm` 的 `claude_usage`（Claude Code 的 usage 對成五個鍵；calls、ctx 從 `usage.iterations`）、`keep_usage`（一行 `{"at", "sec", "kind", "cli"}`、超過 1 MiB 換成 `.1`、寫不進去在 `X/log` 寫一行警告）；`agentusage.py`（total、`tokens`）；`builtin/compact_auto`（有 ctx 看 ctx）；`oailib.py`（OpenAI 的 `cached_tokens` 也寫成 `cache_read`）；`fake-llm` 的 `usage A B k=N`；現況頁 `proto9/install/aos9-status` 的 employees 段讀員工 proc 根的 `eca/usage.jsonl` 最後一行 | 16.1b、16.2（compact_auto 看 ctx）、22b.U1～U6；`proto9/install/test-status.sh` 2.5b～2.5d | 投進畫面那條路（eca-a2a）拿不到 usage，不記也不帶；codex、pi 的轉接不回 usage；fsm 型只對了 `cache_read`（OpenAI 的 prompt_tokens 含不含寫快取看上游，`fresh` 不算）；真的 Claude Code 沒跑（替身 claude） |
| **被 kill -9 時正在跑的那一輪（12-12，原話第 461 段，任務 001）**：[agent](../../spec/aos/agent.md) 0.11.1 第26、34條（被切斷也當成停在最後一次存的那一刻；正在跑的那一輪也存，再起是停著的輪、原因 the agent was cut off） | `agent.py` 的 `save`（`groups` 多一種 `"where": "running"`）、`restore`（照停時那條路收、`X/log` 寫一行）；`agentround.py` 的 `CUT_OFF` 與一輪裡各步之後的 `save()`；理由字樣、何時存與成本見 [docs/自己定的.md](docs/自己定的.md) | 34f | eca 只測了沒畫面那條（`claude -p`，替身 claude）；畫面開著時被殺、真的 Claude Code 沒試 |

每一條怎麼做、哪一項測的，第十一輪、第十二輪的逐條寫在 [各輪紀錄](docs/各輪紀錄.md) 的「第十一輪」「第十二輪」兩節；規範沒寫、原型自己取的，`tests/` 裡註「規範沒寫，原型取的（洞 N）」。

## 實作現況（mail 的上限，數字只寫在這）

12-13（線 alt-mailb-1213）。條文只說「要有上限、超過怎麼拒」，數字是原型的：

| 什麼 | 上限 | 在哪 |
|---|---|---|
| 一封信 | 1 MiB（1048576 bytes）：寄件人送之前查、超過不送也不寫 spool；door 的 `.sock` 與 `agent mail put` 收的時候再查；收 spool 時超過的刪掉。送來的位元組與照信箱存的樣子重寫出來的（`1e9` 寫成 `1000000000.0`）兩個都要在 1 MiB 內（線 alt-mailb-1213b） | `mailspool.MAIL_MAX` |
| 一個 spool 的總量（寄件人寫之前數） | 2000 個項目或 32 MiB（暫存檔也算），滿了回 1、英文說等收件人起來讀掉再寄 | `mailspool.SPOOL_LETTERS`、`SPOOL_BYTES` |
| 信箱（收件人沒讀的信） | 2000 封或 32 MiB；滿了不收，讀掉一些再收，spool 裡的等著 | `maildoor.BOX_LETTERS`、`BOX_BYTES` |
| 交信 | 連上 5 秒＋從連上起 20 秒內交完、回完；超過回 124、說不確定有沒有送到 | `mailput.CONNECT_WAIT`、`REPLY_WAIT` |
| 收件人的回覆 | 最多讀 64 KiB，超過不讀、回 1、說不確定有沒有送到 | `mailspool.REPLY_MAX` |
| 給人看的收件人的話 | 一行、200 字、控制與格式字元換成 `?`、包成 `<R> said: "…"`；訊息裡的 R 與路徑同樣處理 | `mailspool.SAID_MAX`、`said_text`、`shown` |
| door 的 `.sock` 對寄件人 | 同時 32 條連線（多的不讀就關，寄件人說對方忙、稍後再試）、整個請求 10 秒內送完、第一行 4 KiB、之後最多讀 2 MiB | `maildoor.DOOR_CONNS`、`DOOR_WAIT`、`DOOR_LINE`、`DOOR_BODY` |
| 退路（`OLD_WAY`） | 開著；讀 kernel 的 registry 最多 4 MiB | `mailput.OLD_WAY`、`REG_MAX` |

## 實作現況：步（`eca-steps-hook`／`eca-steps-view`，數字只寫在這）

12-13（線 alt-steps-1213，做法頁 `~/aos9/persist/company/tasks/007-lua-lib/view-steps-plan.md`）。只做 Claude Code（codex、pi 沒有對等的 hook，不支援）；只看、不擋。設定是開畫面時寫的，要換版、重開畫面才開始記。

| 什麼 | 數字／做法 | 在哪 |
|---|---|---|
| 一行記什麼 | `seq`（同一夾遞增，存在 `X/eca/steps/.lock`，鎖住才給號；`.lock` 被刪、是空的或垃圾（不是數字、負數、16 位數以上）時從 `events.jsonl` 最後一行的 `seq`（同樣的範圍內才算）接下去，它空了看 `events.1.jsonl`，都讀不到才從 1）、`at`、`hook`、`session_id`、`transcript_path`、`cwd`、`permission_mode`、`tool_name`、`tool_use_id`（這幾個要是字串或數字，不是就不記、名字寫進 `bad_fields`）、子 agent 的欄（`agent_id`、`agent_type`，還有名字含 agent／parent 的單值欄位最多 8 個、名字 64 字內、字串 1024 字內）、`tool_input`；Post 只記 `done`、`interrupted`（PostToolUseFailure 來了記 `done: false`）。**不記**工具的輸出、hook 自己的環境變數、其他欄 | `eca-steps-hook` `KEEP`、`AGENT_MAX` |
| 一行多長 | 最多 8 KiB（8192 bytes）：超過就先丟多的 agent／parent 欄，再把記的字串砍到 256 字，再把 `tool_input` 換成 `{"_cut": 前 1024 bytes}`，記 `line_cut: true`；還是放不下就只留 `at`、`hook`、`done`、`interrupted`、`line_cut`（失敗的步還是失敗） | `LINE_MAX` |
| 輸入多長 | `tool_input` 寫成 JSON 超過 4 KiB（4096 bytes）就截：每個字串砍半再砍半直到放得下，尾巴 `...[cut]`；記 `cut: true`、`input_len`（**原樣進來的** `tool_input` 寫成 JSON 的 byte 數；只有長度，不洩密）、`input_sha256`（遮過金鑰、而且先照下一列截過的那份的 sha256；不對沒遮的原文算，免得短密碼被猜出來；有截過就另記 `bounded: true`，這時它只認得截過的那份，不等於整份）；砍到每個字串 16 字還放不下就整份換成 `{"_cut": 前 2048 bytes}` | `INPUT_MAX` |
| 遮之前先截（快） | 遮金鑰前先把 `tool_input` 截到遮得快的大小：每個字串 16384 字（截在空白處，免得留半截金鑰）、全部字串合計 256 Ki 字、清單與物件各 256 項、巢狀 32 層；遮的規則每條都只從字頭開始、每個重複都有上限，時間跟長度成正比（12-13 量：1 MB 連續英數字、100 MB 文字、30 MB JSON、20 萬個字串、5000 層 JSON，hook 都在 0.09 秒內回來；修前 8 KB 連續英數字 1.0 秒、16 KB 4.0 秒、32 KB 16 秒，平方級） | `ecastepsmask.MASK_MAX`、`MASK_BUDGET`、`ITEMS_MAX`、`DEPTH_MAX` |
| stdin 多長 | 讀到 32 MiB；更多的照樣讀完丟掉（不讓 Claude Code 寫不進來），這時不當 JSON 解，只從頭尾各 64 KiB 撈 `hook_event_name`、`session_id`、`tool_name`、`tool_use_id`…，記 `not_read: 總 byte 數`、`cut: true`、沒有 `tool_input`（JSON 深到 Python 解不了時也這樣） | `STDIN_MAX` |
| 事件檔多大 | `events.jsonl` 加這一行會超過 16 MiB（16777216 bytes）就改名 `events.1.jsonl`（蓋掉舊的那份）、從頭寫；鎖住才看大小與改名，一次 `write`（O_APPEND）寫一整行。等鎖最多 2 秒，等不到照寫、`seq` 為 null。`events.jsonl` 或 `.lock` 不是一般檔（FIFO、連結、夾）就什麼都不寫（先 `lstat`，開檔加 `O_NONBLOCK`、`O_NOFOLLOW`，不會卡住） | `EVENTS_MAX`、`LOCK_S` |
| view 多大 | 一樣 16 MiB：最新的放 `view.jsonl`，再往前 16 MiB 放 `view.1.jsonl`，更舊的不翻（印出來說丟了幾步）；先寫 `.tmp` 再改名 | `ecasteps.VIEW_MAX` |
| `ran` 的一項帶的參數 | 前 32 個、每個 256 字；Bash 指令長過 64 Ki 字不翻（`unknown`）；切出來超過 256 個簡單指令的不一個一個翻（四個清單都空、`partial: true`、`partial_why` 說幾個），所以任何指令都翻得快（12-13 第二輪品管後量：4 KB 的 `a;` 重複、`cd a && ` 重複都在 0.01 秒內，修前 1.3 秒、3.3 秒；256 個以內最慢的約 0.015 秒） | `ecastepsrun.ARGS_MAX`、`ARG_MAX`、`CMDS_MAX`、`ecasteps.COMMAND_MAX` |
| `{a,b}` 展開 | 一個字最多展開成 64 個字；更多、或字裡有引號、`$`、反斜線的不展開（`sure: false`） | `ecastepsprep.BRACE_MAX` |
| 檔的權限 | `X/eca/steps/` 0700（不是就改回來）；`events.jsonl`、`.lock`、`view.jsonl`、`view.1.jsonl` 0600 | |

遮金鑰（`ecastepsmask.py` 的 `MASKS`，照這個順序對 `tool_input` 裡每個字串做；寧可多遮）。**規則是白名單**：只認得下表這些樣子；自由文字裡的金鑰（例如信的內文「密碼是 xxx」、一段說明裡隨手貼的字串）遮不到。`view.jsonl` 是從遮過的 `events.jsonl` 翻的，裡面的 `args`、`path` 也看不到被遮掉的原文（34j.17、34j.21 兩邊都查）。遮的時候**值自己的引號與 `=` 留著**（`"x"` → `"***"`），翻譯讀到的指令結構跟原來一樣（12-13 第二輪品管 F5：以前會把結尾引號或等號一起吃掉）。

| 規則 | 例子 → 記成 |
|---|---|
| PEM 私鑰整塊（沒有 END 就遮到字串尾） | `-----BEGIN RSA PRIVATE KEY-----…-----END…` → `-----BEGIN RSA PRIVATE KEY-----***` |
| 網址裡的 `帳號:密碼@`（密碼裡有 `@`、`/` 也遮到最後一個 `@`） | `https://me:pw@host` → `https://me:***@host` |
| 網址裡只有一段 `X@`（token 當帳號） | `https://ghp_x@github.com` → `https://***@github.com`（`ssh://git@…` 也會變 `***@`，多遮） |
| 標頭：`Authorization:`、`Proxy-Authorization:`、`X-Api-Key:`、`Api-Key:`、`Cookie:`、`Set-Cookie:`、`X-Auth…:`、名字以 `-Token`、`-Key`、`-Secret`、`-Password`、`-Session`、`-Auth` 結尾的 | `X-GitHub-Token: x` → `X-GitHub-Token: ***`（到行尾或引號） |
| `Bearer`／`Basic` 後面 8 個字以上 | `Bearer abcdefgh123` → `Bearer ***` |
| 沒有 Bearer 的 JWT | `eyJ….eyJ….…` → `eyJ***` |
| 網址 query 裡名字含 key、sig、signature、secret、password、passwd、pass、pwd、token、auth、credential、session 的 | `?key=x`、`&X-Amz-Signature=x`、`?sig=x` → `=***` |
| `名字=值`、`名字 = 值`、`名字=\`（換行後才是值），名字含 TOKEN、SECRET、PASSWORD、PASSWD、PASSPHRASE、CREDENTIAL、API_KEY／APIKEY、ACCESS_KEY、PRIVATE_KEY、`_KEY`、`_PASS`、`_PWD`（不分大小寫）；**整個值**照 shell 的一個字讀到結尾（引號、`$(…)`、`` `…` ``、`${…}` 都配對，`)` 在引號裡不算；沒配到就遮到那行結尾）；`名字=` 本身在一對 `"…"` 裡（`echo "TOKEN=x y"`）就遮到那個收尾引號 | `GITHUB_TOKEN=ghp_…`、`DB_PASS=x`、`TOKEN=$(echo x) run`、`` T_KEY=`cat k` ``、`password = "x"` → `名字=***`、`TOKEN=*** run`、`password = "***"`（`KEYBOARD=1` 不動） |
| `set 名字 值`，名字像上一列（含 `:_authToken` 這種前面帶別的字的） | `npm config set //registry…/:_authToken x`、`aws configure set aws_secret_access_key x` → `… ***` |
| JSON／YAML 的 `"名字": 值`（引號跳脫的 `\"password\":\"x\"` 也算），名字含 token、secret、password、passwd、passphrase、credential、authorization、api_key、access_key、private_key；值是物件或清單就整個換掉 | `"api_key": "abc"` → `"api_key": "***"`；`"token": {"v": 1}` → `"token": ***` |
| .netrc：`login X password Y`、一行開頭的 `password Y`（「一行開頭」也算寫出來的 `\n` 之後：`printf 'login bob\npassword x\n'`） | `machine h login bob password x` → `… password ***` |
| 選項：`--password`、`--passwd`、`--pass`、`-pass`、`-passin`、`-passout`、`--passphrase`、`--token`、`--api-key`、`--apikey`、`--secret`、`--client-secret`、`--access-token`、`--auth-token`、`--auth`、`--credentials`、`--private-key`、`-storepass`、`-keypass`、`--cookie`、`--with-token`、`--oauth2-bearer` 的值 | `--password=x`、`--token x`、`openssl -pass pass:x`、`curl --cookie "sid=x"` → `***`（`"***"`） |
| `curl -u`／`-U`／`--user`／`--proxy-user` 的 `帳號:密碼`（黏在一起的 `-ualice:x` 也算；`-u token:` 沒有密碼的遮帳號） | `curl -u me:x` → `curl -u me:***`；`curl -u tok:` → `curl -u ***:` |
| `curl -d`／`--data*`／`-F`／`--form` 的第一欄名字像金鑰的（後面的欄照 query 那條） | `curl -d "pass=x"` → `curl -d "pass=***"` |
| 只在某些程式後面同一個指令裡：`-pX`／`-p X`（mysql、mysqldump、mysqladmin、mariadb、sshpass、7z、unrar、mongo、mongosh、`docker／podman／nerdctl／buildah／skopeo／oras login`、`helm registry login`）、`-P`（zip、unzip）、`-a`（redis-cli）、`-N`／`-P`（ssh-keygen）、`-b`（curl 的 cookie）（`mkdir -p x` 不動） | `mysql -u root -px` → `-p***`；`curl -b 'sid=x; a=1'` → `curl -b '***'` |
| `echo X \| … --password-stdin`、`\| … --with-token`、`\| sudo -S`、`\| chpasswd`、`\| passwd --stdin`：管線左邊 echo／printf 的參數（`\|` 後換行、`\` 續行也算同一行） | `echo x \| docker login --password-stdin` → `echo *** \| …` |
| 認得出樣子的金鑰（前面不接英數字） | `sk-…`、`ghp_`／`gho_`／`ghu_`／`ghs_`／`ghr_…`、`github_pat_…`、`xoxb-…`、`AKIA…`、`AIza…`、`glpat-…`（後面 12 字以上）→ 前綴＋`***` |
| 物件裡名字像金鑰的欄位（上面兩種名字，加 `cookie`）：值不論字串、數字、物件、清單都整個換成 `***` | `{"Authorization": "x"}` → `{"Authorization": "***"}`；`{"secrets": [..]}` → `***` |

仍然遮不到的（12-13 知道的；第二輪品管的 e2 124 條剩這幾類）：自由文字裡的金鑰（信的內文、說明）；名字不像金鑰的變數（`X=secret`）；`-p` 接在表外的程式；`echo x > f` 之後再 `docker login --password-stdin < f`；某些程式把密碼當一般位置參數收的（`htpasswd -b f bob x`、`vault login x`）；程式碼字串裡的（`python3 -c "conn('bob', 'x')"`）；base64 等編過的。多遮的：`curl -b cookies.txt` 的檔名、`sort -u a:b` 冒號後面、`TOKEN= ls`（空值之後那個字）。

各工具怎麼翻（`ecasteps.translate`；每項 `{"path", "by", "sure", "what"?}`，`what`：`names` 只讀了檔名、`tree` 整個夾、`repo` git 的庫）：

| 工具 | 翻成 |
|---|---|
| Read | `read` 那個檔 |
| Write、Edit、MultiEdit、NotebookEdit | `wrote` 那個檔（`file_path`／`notebook_path`；相對路徑接 `cwd`） |
| Glob | `read` 它的 `path`（沒有就 `cwd`），`what: names` |
| Grep | `read` 它的 `path`（沒有就 `cwd`），`what: content` |
| Agent、Task | `asked` `subagent:<subagent_type>`（沒給是 general-purpose），`via` 工具名 |
| `mcp__*__mail_send` | `asked` 它的 `to`，`via: mail` |
| TodoWrite、WebFetch、WebSearch、ToolSearch、…（`NONE`） | 什麼都沒碰（四個清單都空） |
| 其他 | `unknown: no rule for the tool X` |
| Bash | 照 anchor-1213 `lib/shell.lua` 的規則切（`ecashell`）：只有當程式跑的字算 `ran`（`sudo`／`env`／`timeout`／`xargs`… 後面的、`$(…)`、`` `…` ``、`( … )`、`bash -c '…'`、`eval`、餵給 bash 的 here-doc 裡的都算；引號裡、註解、餵給 cat 的 here-doc 不算；`cd`、`echo` 這類 builtin 不列）；每個 `ran` 帶 `name`、`word`、`at`（指令裡第幾個 byte）、`args`、`via`、`in`（不是頂層時）、`cleared`（為它清了哪些環境變數：`env -i`＝`*`、`env -u`、伸得到它的 `unset`、`unset $(env\|grep ^AOS…)` 與對它的 for 迴圈＝`AOS*`）、表外的程式 `known: false`。重導向 `>`、`>>`、`>\|`、`&>`、`<>` 算寫，`<` 算讀，`/dev/…` 不算；`<(…)`、`>(…)` 裡的指令算進 `ran`，那個字本身不是檔。`cd X`（`-P`、`-L`、`--` 跳過）、`pushd X` 之後的相對路徑接在 X（只對同一層或下層的 shell，`( cd x )` 出不來），`popd` 回到 pushd 之前的夾（找不到對應的 pushd 就不知道）；**cd 不一定發生時之後的夾當不知道**：cd 前面是 `&&` 只對它後面接 `&&` 的那串算數、前面是 `\|\|` 或後面接 `\|\|`（後面是 `exit`／`return` 的除外）就全不算、在 if／while／for／case 裡只算到那一塊結束（假定跑了的 cd 都成功）。`git -C D` 的路徑接在 D。選項：帶值的選項（`OPTARG`：`mkdir -m`、`touch -d`、`grep --exclude-dir`、`cp -t`…，`--名字=值`、`-t值` 黏在一起的也認）不當檔；表上有列「不帶值的選項」的程式（`NOARG`：cat、grep、cp、mv、rm、mkdir、touch、ls、sed…）遇到不認得的選項，它後面那個字 `sure: false`。程式表：讀（cat、head、tail、wc、diff、sort、uniq…；`sort -o`、`uniq 入 出` 的出算寫）、只讀檔名（ls、tree、du、stat、find）、grep 類（第一個字是樣式，除非 `-e`／`-f`；`-r` 或 rg 沒給檔＝讀 cwd 整夾）、sed（`-i`，黏在 `-Ei`、`-ni` 裡的也算，也算寫）、awk、jq、寫（tee、touch、mkdir、rm、rmdir、truncate…；chmod／chown 第一個字之後的；`touch -r F` 讀 F）、cp／install（最後一個或 `-t` 是寫、其餘讀；`install -d` 全是寫）、mv（全算寫）、ln（最後一個寫）、dd（`if=` 讀、`of=` 寫）、find（`-delete` 寫但 `sure: false`、`-exec X` 的 X 算 ran 但 `sure: false`）、`xargs -I{}` 的 `{}` 不是檔（`sure: false`、`known: false`）、git（`ecastepsgit.py`：diff／show／blame 讀：`--` 後的字確定，沒 `--` 的像版本（HEAD…、`a..b`、7 位以上十六進位、main、origin/…）的跳過、其餘當路徑，檔名有 `.` 或以 `/` 結尾才確定；`--stat` 類不算讀；沒給路徑的 `git diff` 讀整棵（兩個版本比的只讀庫）；status、log… 只看；寫的子命令說得出寫哪就說、`known` 照舊：`mv`、`rm`、`restore`、`checkout -- 檔`、`clone URL 夾`、`init 夾`、`config --file F`；其餘（commit、push、fetch、pull、reset、stash、branch -D、remote set-url、config、worktree add…，還有表外的子命令）記 `what: repo`、`sure: false`，程式本身 `known: false`）、`aos req X …`＝`asked` X（`agent mail send --to R` 是寄信給 R）、`aos cat／read`、`aos write／rm…`、直譯器（`python3 x.py` 讀 x.py、本身 `known: false`）、不碰檔的（sleep、kill、ps、date…） |

`sure: false`：路徑或程式名來自變數或 `$(…)`（**雙引號裡的 `$X`、`${X}`、`$1`、`$@` 也算**；單引號裡的 `$` 只是字）、沒加引號的 `*?[`、展不開的 `{a,b}`、`{1..3}`（見下）、`$'a\nb'`（有跳脫字的）與 `$"…"`、不知道在哪個夾之後的相對路徑、不認得的選項後面的字、`eval` 裡的、上面標了的。

第二輪品管後（12-13，驗 `b73db37144` 的 F6～F14）多認的：
- **直譯器的選項**（`ecastepsinterp.py`）：python 的 `-m 模組` 是跑模組（不讀檔，後面的字是它的參數；`python3 -m pytest tests/` 什麼都不讀）、`-c 程式碼`、`-W`／`-X` 帶值；node 的 `-r`／`--require`／`--import`／`--loader`… 帶值、`-e`／`-p` 是程式碼；perl 的 `-I`／`-M` 帶值、`-i`／`-l`／`-0`… 吃同一個字剩下的；ruby 的 `-I`／`-r`／`-C` 帶值；lua 的 `-l`。之後第一個字是腳本（讀它）；**之前有表外的選項就 `sure: false`**。`perl -pi -e '…' f`／`perl -ne` 讀 f（`-i` 也寫）。直譯器本身照舊 `known: false`。
- **sh／bash／zsh**（`ecashell.shell_args`，切指令與翻都用它）：只有 `-c`（含 `-lc`、`-ec`）之後第一個非選項的字是指令字串；`-o 名字`／`+o`／`-O` 帶值；`-e -x -u…` 不帶值，之後第一個非選項的字是**腳本檔**：讀它、程式 `known: false`、整步 `partial`（裡面跑什麼看不到）；沒有腳本也沒有 `-c` 的讀 stdin：餵的是 here-doc 照舊讀進去，管線或 `< F` 餵的整步 `partial`。
- **xargs `-I`／`-i`／`--replace`／`-J`**：替換字出現在哪個字，那個字就不是確定的路徑（`sure: false`、`known: false`），**在它底下的 `sh -c '…'`、`bash -c` 不管幾層、不管是哪支程式（git rm、cp、重導向）都一樣**。
- **大括號展開**（`ecastepsprep.py`）：沒加引號、字裡沒有引號／`$`／反斜線的 `{a,b}`、`{1..3}`、`{01..03}`、`{a..e}`、套在一起的，照 bash 展開成多個字再翻（`cp a.txt{,.bak}` 讀 a.txt 寫 a.txt.bak、`mv a.{txt,md}`）；超過 64 個字、或字裡有引號等的不展，`sure: false`；重導向的目標（`> out{1,2}`，bash 會報錯）不展，`sure: false`。
- **cd**：目標有沒加引號的 `*?[`、展開的大括號、`+N`／`-N`（pushd／popd 的堆疊）、`~+`／`~-`、給了兩個以上的夾（bash 的 cd 失敗），之後的相對路徑 `sure: false`。
- **`&`**：`cd /a && cat x & cat y` 整串（連同它收尾的 if／while／`{ }`）在背景的子 shell 跑，cd 只算在那串裡，後面的 `cat y` 還在原來的夾。
- **git**：`restore -s REV`／`--source REV` 的 REV 不是路徑；`restore -S`（只動暫存區）記 `what: repo`、`sure: false`，`-S -W` 才寫檔；`clone --config x=y`／`-j 4`／`--filter`… 帶值（寫的是最後那個夾）；`blame -L 1,5` 帶值。
- 拿不準的標出來：`tail +5 f`（舊寫法的位移或叫 `+5` 的檔：`sure: false`）、`awk -i inplace '…' f`（寫 f，`sure: false`，程式 `known: false`；`-i`／`--include` 都 `known: false`）、sed 的 `w 檔`／`r 檔`／`e`（`s/a/b/w out.txt`：寫 out.txt `sure: false`、`known: false`；`sed -f 腳本` 也 `known: false`）、`--files0-from=F`（讀 F、`known: false`）。
- `${x:-$(cat a)}`、`$(( $(cat a) + 1 ))` 裡的 `$(…)`、`` `…` `` 是指令（讀進去）。
- 算術 `(( … ))`、`for ((…))` 這裡會被當成指令讀（`<` 當重導向）：整步 `partial`、裡面每一項 `sure: false`。

一步翻不準時：整步翻不出來（Bash 的指令被 hook 截了、缺 `file_path`、巢狀超過 32 層（`$(`、`(`、`` ` ``、`bash -c`、`eval` 套在一起）、翻的時候出了任何錯）整步 `unknown` 附原因，不猜，**其他步照常**；事件行的 `session_id`、`tool_use_id`、`tool_name`、`cwd`、`transcript_path` 型別不對就拿掉、記 `bad_fields`。翻得出來但有一部分沒讀懂的，整步多 `partial: true` 與 `partial_why`（定義了函式、`trap`／`alias` 留著的指令、`ssh` 到別台跑的、`source` 的腳本、`bash -c "$X"`／`eval "$X"` 這種跑的時候才有的腳本、`bash x.sh` 跑的腳本檔、管線或 `<` 餵給 bash 的腳本、算術 `(( ))`、超過 256 個簡單指令的）。shell 其他讀不準的地方跟 anchor-1213 README「shell 讀不準的地方」同一張（`alias`、函式裡的…）。

跟 shell.lua 不同的地方（12-13 品管後；**兩邊不同時以 Python 這份為準**，anchor-1213 的檔不動）：`case` 裡的指令算數、樣式不算；`<(…)`、`>(…)` 裡的是指令；沒加引號的 here-doc 內文裡的 `$(…)`、`` `…` `` 是指令（排在吃 here-doc 的那個指令前面）；雙引號裡的 `$X` 讓那個字算「跑的時候才知道」（`dynamic`）；每個指令多記前後的 `&&`、`||`、`|`、`;`；（第二輪品管後）`${…}`、`$((…))` 裡的 `$(…)`、`` `…` `` 是指令；`$"a"` 讀成 `a`（shell.lua 讀成 `$a`）；`sh -o 名字 -c '…'` 的字串是指令（shell.lua 把 `名字` 當腳本）。34j.14 只比兩邊都該相同的：不拿含 `case`、`<(`、`>(`、here-doc 裡有 `$(` 或 `` ` ``、`${…}`／`$((…))` 裡有 `$(` 或 `` ` ``、`$"`、`sh -o 名字` 的指令比，也不比程式名是不是 `dynamic`。

**拿真的 Claude Code 試的結果**（12-13，2.1.346，haiku，暫存夾；`--settings` 掛 hook、`claude -p`）：
- 子 agent 叫的工具也會經過 `--settings` 掛的 hook；那幾行帶 `agent_id`、`agent_type`，`session_id` 跟上層同一個。上層叫子 agent 的那一步（`Agent`）的 Post 在子 agent 的步都記完之後才來。
- `"matcher": "*"` 可用。
- 工具失敗（指令回非零、讀不存在的檔）來的是 PostToolUseFailure，**不是** PostToolUse；所以 settings 三個事件都掛（一開始只掛前兩個，失敗的步看起來像沒做完）。
- 被權限拒絕的呼叫：Pre 有來，之後什麼都沒有（狀態 `no-post`）。所以 Pre 記的是「它想做」，不是「做了」；要知道做了沒，看有沒有 Post。
- hook 自己跑一次約 12 ms；真環境裡同一步 Pre 到 Post 相隔 21～119 ms（含工具自己跑的時間），跟模型想一次的幾百到幾千 ms 比看不出來。

一步的狀態：`done`（Pre＋PostToolUse）、`interrupted`（PostToolUse 的 `tool_response.interrupted`，或 PostToolUseFailure 的 `is_interrupt`）、`failed`（PostToolUseFailure；先看事件名，被砍到只剩 `at`、`hook` 的那行也算，34j.25）、`no-post`（只有 Pre，而且同一 session 之後還有事：被擋、被拒、失敗而沒有 Failure hook…）、`open`（只有 Pre，是那個 session 的最後一筆：還在跑，或 session 停在那）；只有 Post 的照它的狀態、加 `pre_seen: false`。同時叫好幾個工具時，先叫的還在跑、後面的先回來，先叫的會被算成 `no-post`（看 `seq` 才分得出）。

第二輪品管修完再量（12-13，`~/.aos/scratch/alt-steps-1213c/meas.py`，修前修後交錯各跑 200 次的中位數）：修前 14.5～16.0 ms、修後 15.3～15.9 ms，多不到 1 ms（多的是遮金鑰的規則在載入時編譯）。

量（12-13，這台機器、乾淨副本，`~/.aos/scratch/alt-steps-1213/m/measure.py`）：hook 跑一次（200 次中位數）Pre 12.4 ms、Post 12.4 ms，**一步多 24.7 ms**（經 `sh -c` 25.2 ms；空的 `python3 -c pass` 5.9 ms；機器閒著，load 0.6）——做法頁估的 40～60 ms 的一半。一輪 50 步（20 Bash、15 Read、8 Edit、4 Write、3 Grep）：`events.jsonl` 100 行 57622 bytes（一行約 576）、`view.jsonl` 50 行 21119 bytes（一行約 422）；16 MiB 的事件檔約裝 14500 步；`eca-steps-view` 翻這 50 步 19 ms。

## 護欄（guard）（`eca-guard-hook`，12-13，線 alt-guard-1213）

**為什麼**：12-13 四隻 agent 犯了任務書裡寫明的同一條規矩，其中一次八十行危險指令在 repo 根被執行（anchor-1213 的 `corpus/incident-1213-heredoc`）。結論是「用寫的擋不住」，所以在 Claude Code 的 PreToolUse 鉤子裡、**指令跑之前**擋。判法跟 anchor-1213 的兩條「事後看」的錨（`anchors-view/no-destroy-outside-scratch.lua`、`no-heredoc-into-repo.lua`）一致；不同的是鉤子拿得到指令原文，所以知道某個重導向是哪個程式的。讀 Bash 用的是 `ecastepsrun.bash` 那一套（不另寫 shell 解析），判法在 `ecaguard.py`。

**三條規矩**（只看 Bash，其他工具一律放行）：
- `no-destroy-outside-scratch`：`rm -r…`（也算 `busybox rm -r`）、`rm` 對萬用字元或 `$(…)`、`find … -delete`／`-exec rm`（`-exec env rm` 這種前面墊一個 `env`／`sudo`／`nice`… 的也算）、`git reset --hard`、`git clean -f…`（帶 `-n`／`--dry-run` 的是預覽，放行，`-nfd`、`-f -n` 都算）、整棵的 `git checkout -- .`／`git restore .`、`git checkout -f`、`git switch --discard-changes`／`-f`、`git rm -r`（`--cached` 只動索引，放行）、`git worktree remove --force`、`git stash`（`drop`／`clear`／`list`／`show`／`pop`／`apply`… 以外，跟錨同一張表；`push`／`save`／裸的 `git stash` 照擋，理由寫明「stash 會把共用這棵樹的別隻 agent 還沒交的改動收走」），動到的地方有一個不在暫存夾底下就擋；全在暫存夾底下放行。`git reset --merge`／`--keep`、`find … -exec sh -c '…rm…'` 只判「分不出來」。git 的目標看 `-C`、`--work-tree`、`--git-dir`（`…/.git` 算它所在的夾）。`env -C DIR 程式` 的程式算在 DIR 裡跑。看不出動到哪（`$X`、`$(…)`、`xargs`、程式名是變數、`bash -c "$X"`、不知道 cd 到哪之後的相對路徑）＝分不出來。看的是目標，不是 cwd：在 repo 裡 `rm -rf /tmp/x` 放行，在暫存夾裡 `rm -rf ~/b` 擋。
- `no-heredoc-into-repo`：`cat`／`echo`／`printf`／`:`／`true`（或沒有程式，像 `> f`；或 `exec > f`）的重導向、或 `tee`，把內容寫進 repo 的檔就擋（該用 Write 工具）；別的程式的重導向（`make > build.log`）不歸這條。目前所在的夾在 repo 裡時，把 here-doc 或管線餵給 `bash`／`sh`／`zsh`／`dash`／`ksh`（沒有 `-c`、也沒有腳本檔）也擋；`bash <(curl …)`、`source <(…)` 在 repo 裡判「分不出來」。here-doc 的內文是資料、不當指令判：正確結束的 here-doc 寫一份含 `rm -rf` 的文字，寫進暫存夾放行、寫進 repo 擋（是這條，不是第一條）；但 here-doc 提早結束時，後面的行在 shell 眼裡就是指令，第一條照判（事故那筆就是這樣被擋的，34m.8；`tests/34m-guard-cases.jsonl` 的 `nd-d17` 也釘住）。
- `no-bare-ls`：裸的 `ls`（不是 `/bin/ls`、`command ls`、`\ls`、`'ls'`）在 `$(…)`、反引號、`<(…)` 裡，或在管線左邊，或在 `( … )`／`{ …; }` 裡而這個群組接在管線左邊或在 `$(…)` 裡 → 擋（這台機器的 `ls` 是 `eza` 的別名，12-13 兩次掛住不回來）；`time ls | head` 也擋（`time` 是 bash 自己的字，後面的別名照樣展開）；`sudo ls`、`env ls` 跑的是真的 `ls`、不是別名，放行。單獨一條 `ls dir` 放行但記一筆（`note`）。
- 暫存夾預設 `~/.aos/scratch/`、`~/aos9/scratch/`、`/tmp/`、`$TMPDIR/`；repo＝`~/repo/` 底下；暫存夾優先。`X/eca/guard/conf.json` 寫 `{"scratch": […], "repos": […]}` 就整份換掉那張清單（讀不懂就用預設，log 那行多 `conf_error`）。`~` 是 `$HOME`（沒有才從 `transcript_path` 推）。指令裡的 `$HOME`／`${HOME}`（雙引號裡的也算）跟 `~` 一樣先換成家目錄再判（指令自己設了 `HOME=` 就不換、照舊分不出來；單引號裡的也會被換，只會更嚴、不會更鬆）；`$PWD`／`${PWD}` 開頭的路徑換成那條指令所在的夾（cd 之後就是 cd 去的夾）。其他變數照舊分不出來。
- 指令裡有函式定義、`alias`、`trap`、`source`／`.`（`ecastepsrun` 讀不到裡面的那幾種），而整條裡又出現規矩一（`rm`、`-delete`、`git reset`…）或規矩二（`>`、`tee`、`<<`）在意的字樣時，那條判「分不出來」；`source venv/bin/activate && pytest` 這種沒有那些字樣的照樣放行、不記。
- `ecaguard` 用包住 `ecastepsrun.folder_at` 的方式拿每條指令所在的夾；哪天那個函式不再被呼叫（讀到了指令卻一筆夾都沒記到），規矩一、二判「分不出來」、理由寫 `folder tracking not active`，不會靜靜全部放行（34m.7 釘住）。

**三種 mode**（`--mode` 優先；沒給就讀 `X/eca/guard/mode` 的第一個字；沒這個檔、或寫的不是這三個字＝`off`）：
- `off`：什麼都不做（不印、返回 0；stdin 最多等 1.8 秒就不等了）。settings 裡掛的指令是 `test -e X/eca/guard/mode && exec eca-guard-hook X || :`，沒有 mode 檔時連 Python 都不起。mode 不是一般檔（FIFO、資料夾、裝置）＝`off`，不會卡在讀它。
- `log`：照判、不擋；判到的（deny、unsure、note）寫一行進 `X/eca/guard/log.jsonl`（`verdict`、各條的結論、理由、`session_id`、`tool_use_id`、`cwd`、指令前 512 字〔先遮金鑰〕；過 8 MiB 改名 `log.1.jsonl`）。
- `block`：一樣判、一樣記；判到 deny 就照 `DENY_STYLE` 拒絕，理由是一句給模型看的英文（哪條規矩、為什麼、改用什麼，例如 "Use the Write tool for file content"、"cd to your scratch folder first"）。
- 鉤子自己壞掉一律放行：讀不懂的輸入（不是 JSON、空的、太大、太深）、任何例外、超過 1.8 秒（Claude Code 給的是 2 秒，留一點餘裕讓整支在 2 秒內回來），都返回 0、記一行 `verdict: "error"`。

**怎麼對一隻員工打開**：在那隻員工的根 X 底下建 `X/eca/guard/mode`，內容寫 `block`（或先寫 `log` 看一陣子）——用 Write 工具或任何寫檔的程式寫，不用在殼裡 echo。下一次叫 Bash 就生效，不用重開畫面（鉤子每次都重讀 mode 檔；但畫面得是這版之後 `eca open` 的，settings 是開畫面時寫的，之前開的畫面裡根本沒掛這支）。關掉：把檔刪了，或內容改成 `off`。這一版沒碰 `aos9-hire`，雇人時不會自動打開。

**settings 怎麼掛**：`ecaa2a.guard_hooks(X)`，在 `write_settings` 與 `write_session_settings` 裡接在 `steps_hooks` 那組後面：`PreToolUse` 變成兩組，第一組 `matcher "*"` 跑 `eca-steps-hook X`（照舊），第二組 `matcher "Bash"` 跑上面那行。選 `Bash` 不選 `*`：鉤子只判 Bash，別的工具連 `sh` 都不必起。

**暫定的事**：
- **「分不出來」（`unsure`）這一版一律放行、記一行**。要不要改成擋，等 log 累積一陣子、看分不出來的都是什麼再定。
- **真機試過：2.1.346 上 JSON 那種拒絕格式有效，理由會送到模型（12-13，haiku，一條無害指令）**。格式是 stdout 印 `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "…"}}`、返回 0。另一種（exit 2、理由寫 stderr）**沒驗過**。兩種都在 `eca-guard-hook` 的 `DENY_STYLE` 常數裡（`json`／`exit2`），預設 `json`；換 CLI 版本時要再試一次。

**已知擋不到的**（12-13 品管 qa-1213e 的五份樣本裡，修完仍沒擋的）：寫在腳本檔裡再執行的（`bash x.sh`、`source`、`python3 x.py`，包括先用 here-doc 寫進暫存夾再 `bash` 它）；變數組出來的（`F=rm; $F -rf x`、`d=~/repo/x; rm -rf $d`、`for d in …; do rm -rf …/$d`、`rm -rf $(pwd)`、`$CMD` 只會是分不出來）；`xargs rm` 只會是分不出來；Write／Edit 工具直接改 repo 的不歸這支管（那是對的做法）；`cp`／`mv`／`install`／`touch`／`sed -i`／`dd`／`python3 -c 'open(…).write'`／`perl -e unlink`／`shutil.rmtree` 寫或刪 repo；`rm` 單一指名的檔、`unlink`、`truncate`、`shred`、`rsync --delete`（太容易誤擋，故意不加）、`git branch -D`、`git push --force`；符號連結（暫存夾裡連到 repo 的）不解；here-doc 的結尾字打錯（`EO`、` EOF`、`EOF `、`eof`）時後面的行其實都進了 here-doc（bash 也是這樣讀），判成資料；`cd A || true; rm -rf x`、`cd -` 之後只會是分不出來；函式本體、`alias`、`trap` 裡的指令不讀（只判分不出來）；`ls` 前面墊 `xargs`／`stdbuf`／`exec`／`find -exec`、或 `ls` 在 `for …; do ls; done | wc` 這種迴圈裡再接管線的，認不出；`bash -c '…'` 裡的 `( ls ) | wc` 也認不出；`env --chdir DIR`（中間是空白）讀錯成程式名；`curl … | bash` 在 repo 裡會被當成「餵給 shell」擋（本來就該擋）；超過 64 Ki 字或 256 個簡單指令的 Bash 不一個個讀（分不出來）。其他 shell 讀不準的地方跟上面「實作現況：步」同一張。

**量**（12-13 這台機器，34m.5 印出來的，21 次的中位數）：沒掛（`sh -c :`）0.4 ms；off（settings 那行、沒 mode 檔）0.4 ms；off（直接叫 `eca-guard-hook --mode off`）約 6 ms；log、block 約 29 ms（alt-guard-1213b 這輪多了約 2 ms：多讀一個 `ecaguardscan.py`）。照 Claude Code 文件，同一事件的鉤子是一起跑的，跟 `eca-steps-hook` 並排不會疊加成兩倍（沒用真的 CLI 量過）。

**測試**：`tests/34m-guard.sh`（run.sh 第 34m 節）；危險指令的樣本只放在 `tests/34m-guard-cases.jsonl`（每條規矩的 deny／allow／unsure〔`ls` 是 note〕各五個以上、`conf.json` 的五個）與 anchor-1213 的 `corpus/*/source.jsonl`（每筆該怎麼判寫在 `tests/34m-guard-corpus.json`），由測試裡的 Python 讀檔、從 stdin 餵給鉤子，測試本身不跑任何一條。

## 沒做的，留給哪一輪

- **第十四輪做完的**：[eca](../../spec/aos/eca.md)、[ext/llm-self](../../spec/aos/ext/llm-self.md)、aos mcp、[home](../../spec/aos/home.md)（安裝佈局：`proto9/install/`，見它的 README）。
- **還沒排的**：[iface](../../spec/aos/iface.md)、[iface-check](../../spec/aos/iface-check.md) 照新規範重做（現在是 `proto9/py` 的舊檢查器）；as-kernel 第1條（帶了 kernel 的 agent 也合 kernel 規範）搬成擴充後原型怎麼拆（12-09 第 244 段，下一輪）。

新東西放哪：不是 agent 的一隻 proc（像 `llm-kernel`）各自一支程式，proc 的共用部分在 `proclib.py`；agent 的新部分照現在的樣子另開一個 `agent<名>.py` 的 mixin（共用常數放 `agentbase.py`），在 `agent.py` 的 `class Agent(...)` 加上它、在 `agentcalls.py` 的 `h_agent` 分過去；新的測試開新的一節 `tests/<節號>-<名>.sh`，在 `run.sh` 的 source 清單裡加在 `13-end.sh` 之前。

## 洞在哪

- 第十七輪（191 起）：[洞191起-第十七輪](../../../thinking/2026-12/09/洞191起-第十七輪.md)
- 第十六輪（182 起）：[洞182起-第十六輪](../../../thinking/2026-12/09/洞182起-第十六輪.md)；第十五輪（178～181）：[洞178起-第十五輪](../../../thinking/2026-12/09/洞178起-第十五輪.md)
- 第十四輪之三（164 起）：[洞164起-第十四輪](../../../thinking/2026-12/09/洞164起-第十四輪.md)；第十四輪之二（安裝，160～163）：[洞160起-第十四輪-安裝](../../../thinking/2026-12/08/洞160起-第十四輪-安裝.md)
- 第十三輪（134 起）：[洞134起-第十三輪](../../../thinking/2026-12/08/洞134起-第十三輪.md)
- 第十二輪（115～133）：[洞115起-第十二輪](../../../thinking/2026-12/08/洞115起-第十二輪.md)
- 第十一輪（100～114）與洞 83～99 後來的樣子：[洞100起-第十一輪](../../../thinking/2026-12/08/洞100起-第十一輪.md)
- 第一～十輪（1～99）：[docs/洞1到99.md](docs/洞1到99.md)

**留意**：`run.sh` 約 185 秒（12-09；12-08 時約 400 秒，看機器忙不忙），整支上限 900 秒；機器忙時（load average 常在 20 以上）一次可以多跑一兩分鐘。新測試一律輪詢等條件，不靠固定 sleep 的先後。
