這夾是「before_shell」的調查與擬稿（agent 第 38 段使用者說「之後可以開新版本，做before_shell這種」，第 122 段派正規流程去擬，第 136～140 段改向，第 146 段答完、已定案），這份是給使用者看的入口：答案、寫進 user-advice 的條文、攔截程式的說明與範例、各檔連結。

題目原話：
- 第 38 段（題單頁 B4：能執行任意指令的工具，選乙＝規範不限、要擋就在 `before_tool` 掛 `-b` 的 hook）：「乙。之後可以開新版本，做before_shell這種」
- 第 122 段：「before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式 <- 逐一派正規流程去擬，擬好一個就弄一個html」
- 第 136 段：「Hmmm，這可能是一個before_tool事件，然後我們寫個程式，用於攔截指定的shell工具。」
- 第 137 段：「等等，hook啓動後，不是會把一些東西丟給這個程式嗎？我記得是把工具呼叫丟給stdin？然後吃他的stdout結果，這個stdout結果可以設計一下，我認爲需要包含"呼叫失敗"，"修改過的工具呼叫"等。」
- 第 138 段：「1.併。2.好。」（改寫併進 `-b` 的 stdout、不另開 `-r`；重擬這份與 hook補事件）
- 第 139 段：「不用讓模型知道。」（參數被 hook 改了）
- 第 140 段：「乙」（對照表只放攔截程式，tooldef 完全不動）
- 第 146 段：「都按推薦。但2.stdout寫壞的話就放行，風險自己承擔。3.我會希望可選...但這塊以後再做吧。4.先甲就好，以後有需要再做別的。」（第 1 題「攔截程式算規範還是範例」照推薦甲；2～4 是 hook補事件那份的題）

**這版是定案版。** 第 136～140 段改向後重擬，第 146 段答完唯一的拍板題，條文寫進 `proto9/user-advice/20261207-aos呼叫格式.md` 的**執行中的本體 v0.1.14**（跟 hook補事件那份同一版）。改了什麼看 [06-第146到147段定案](06-第146到147段定案.md)；下午那版（加 `before_shell` 事件、tooldef 加 `"shell"` 鍵、4 題拍板）留底在 [05-第136到138段改向](05-第136到138段改向.md)。01～04 是下午的調查過程，沒動。原型還沒動。

網頁：[`proto9/docs/pages/drafts-1207/before_shell.html`](../../../../proto9/archive/docs/pages/drafts-1207/before_shell.html)。

## 使用者第 146 段已答完（12-07 晚上在家）

| 題 | 答案 | 跟推薦一樣嗎 |
|---|---|---|
| 1 攔截程式算規範還是範例 | 甲：只當範例，出廠附一支（像下面的 `shell-guard`）、預設不掛，不寫進規範（第 146 段「都按推薦」） | 一樣 |

連帶在 hook補事件那份答的、跟攔截程式有關的三題：

| 題 | 答案 | 對攔截程式的影響 |
|---|---|---|
| stdout 寫壞 | 「stdout寫壞的話就放行，風險自己承擔」（**不是推薦**；推薦是擋） | 攔截程式 stdout 印錯，指令照原樣跑，不會被擋；`X/log` 會多一行英文警告 |
| 改過的要不要再驗 inputSchema | 「我會希望可選...但這塊以後再做吧」（**不是原選項**） | 這一版不驗：攔截程式改壞的參數會直接交給工具 |
| 改寫能用在哪些事件 | 甲：只有 before_tool | 攔截程式只能掛 before_tool，本來就是 |

## 結論

1. **已定（第 136、138 段）：不加 `before_shell` 事件。** 要擋 shell 指令，就在現有的 `before_tool` 上掛一支一般的 `-b` hook，叫它「攔截程式」。
2. **已定（第 140 段）：攔截程式自己帶對照表**，寫明「哪支工具會跑指令、指令在參數的哪一欄」。tooldef 不動，不加 `"shell"` 鍵，`tools add` 也不加 `--shell`。代價是每加一支會跑指令的工具，都要記得補進表裡；沒補的工具，攔截程式看不出它會跑指令，就放行。
3. **已定（第 137、138 段）：攔截程式能擋，也能改指令。** 改法是 `-b` hook 的 stdout 印 `{"args": {...}}`，條文擬在 [hook補事件](../hook補事件調查-1207/README.md)。這份只講攔截程式怎麼用那套格式。
4. **已定（第 139 段）：指令被改了，模型不知道。** 模型拿到的是改過的指令跑出來的結果，前面不加說明。
5. **已定（第 146 段）：攔截程式只是範例。** 規範只在執行中的本體 v0.1.14 第 3 條留一句指路；範例 `shell-guard` 與它的設定檔格式都不進條文。
6. **它不是牆**（這句寫在攔截程式的說明裡）：沒列進表的工具、工具裡面再跑的指令、直接叫 `kernel exec` 的、hook 與 llm 自己跑的，都不經過它。比對指令字串只擋得住失手，擋不住有心繞過的；要隔離，用執行環境（第 61 段）。

## 攔截程式怎麼運作

模型叫一支工具時，照執行中的本體 v0.1.14 第 2 條的順序：驗 inputSchema（驗模型給的那一份）→ `before_tool` 上的 `-b` hook 照 ls 順序一支接一支 → 執行。改過的這一版不再驗。攔截程式就是其中一支 `-b` hook。

它從 stdin 收到 `before_tool` 的事件 JSON（鍵名照 v0.1.14 第 2 條），例如：

```
{"agent": "/home/u/.aos/k/kernel/procs/3", "name": "sh", "id": "c7", "args": {"command": "make test"}}
```

它做三件事：

1. 查自己的對照表：`sh` 這支工具，指令在 `command` 那一欄。表裡沒有這支工具就放行（返回碼 0、stdout 空）。
2. 指令碰到禁止清單就擋：返回碼 1，stdout 寫理由。理由會當這次呼叫的結果回給模型。
3. 要改就改：返回碼 0，stdout 印 `{"args": {...}}`（整份新參數）。不改就什麼都不印。

| 攔截程式的反應 | 意思 |
|---|---|
| 返回碼非 0，stdout 是文字 | 擋下，文字當理由回給模型 |
| 返回碼 0，stdout 空 | 放行，不改 |
| 返回碼 0，stdout 是 `{"args": {...}}` | 放行，改成這份參數去跑；模型不知道被改過 |
| 返回碼 0，stdout 是別的（寫壞了） | 放行，照它之前的參數跑，當它沒改；agent 往 `X/log` 記一行英文警告，模型不知道（第 146 段「風險自己承擔」） |

## 範例（示意，不是規範；第 146 段定了出廠附一支這樣的、預設不掛）

設定檔 `shell-guard.json`，跟程式放在同一個資料夾：

```json
{
  "tools": {"sh": "command", "run": "cmd"},
  "deny": ["rm -rf /", "git push"],
  "prefix": "timeout 300 "
}
```

- `tools`：對照表。鍵是工具名（`tools ls` 看到的名字），值是參數裡放指令的那一欄。
- `deny`：指令裡出現這些字串就擋。
- `prefix`：每條指令前面補上這段（示範改寫：每條指令最多跑 300 秒）。

程式 `shell-guard`（Python；輸出英文）：

```python
#!/usr/bin/env python3
# shell-guard: example before_tool -b hook that checks (and may rewrite) shell commands. Not part of the spec.
import json, os, sys

here = os.path.dirname(os.path.realpath(__file__))
with open(os.path.join(here, 'shell-guard.json'), encoding='utf-8') as f:
    conf = json.load(f)
ev = json.load(sys.stdin)
name, args = ev['name'], ev['args']

key = conf['tools'].get(name)            # which field holds the command, e.g. "command"
if key is None or not isinstance(args.get(key), str):
    sys.exit(0)                          # not a shell tool we know: let it run, unchanged
cmd = args[key]

for bad in conf.get('deny', []):
    if bad in cmd:
        print(f'blocked by shell-guard: "{bad}" is not allowed here; ask the user first')
        sys.exit(1)

pre = conf.get('prefix', '')
if pre and not cmd.startswith(pre):
    print(json.dumps({'args': {**args, key: pre + cmd}}))
sys.exit(0)
```

掛上去：

```
$ aoscall X agent hook before_tool add -b /home/u/hooks/shell-guard
shell-guard
```

跑起來的樣子（在 scratchpad 用假的事件 JSON 實際跑過）：

| 模型叫 | 攔截程式 | 結果 |
|---|---|---|
| `sh {"command": "make test"}` | 返回碼 0，印 `{"args": {"command": "timeout 300 make test"}}` | 工具跑的是 `timeout 300 make test`；模型只看到結果 |
| `sh {"command": "git push origin main"}` | 返回碼 1，印 `blocked by shell-guard: "git push" is not allowed here; ask the user first` | 不執行；模型拿到那句理由 |
| `sh {"command": "timeout 300 ls"}` | 返回碼 0，不印 | 照原樣跑 |
| `write {"path": "a"}` | 表裡沒有 `write`，返回碼 0，不印 | 照原樣跑 |

## 條文（已寫進 user-advice）

寫進 `proto9/user-advice/20261207-aos呼叫格式.md` 的是**執行中的本體 v0.1.14**（版號 AI 取的；跟 hook補事件那份同一版）。跟這份有關的是第 2、3 條；第 1 條 started 在 [hook補事件](../hook補事件調查-1207/README.md)。tooldef、呼叫格式、kernel、proc、原始碼都不開新版。

```
aos agent規範v0.1.14・執行中的本體（依呼叫格式v0.0.11、proc規範v0.1.4；started事件、before_tool的-b能改參數）：
    1.started：（略，全文在hook補事件的README）
    2.before_tool的-b能改參數（不另加旗標）：
        before_tool的事件JSON：{"agent", "name": 工具名, "id": 這次呼叫的id, "args": 這次的參數}；前面有hook改過時多帶 "orig_args"：模型原本給的那一份。
        順序：驗inputSchema（v0.1.4，驗的是模型給的那一份）→ before_tool的-b → 執行。
        掛在before_tool的-b，看返回碼與stdout：
            非0、當掉、逾時：擋，照v0.1.5（stdout當理由，當這次呼叫的結果回給模型）。
            0，stdout是空的（只有空白也算）：放行，不改。
            0，stdout是 {"args": {...}}：放行，這次呼叫的參數整份換成它。
            0但stdout是別的（不是JSON物件、有 "args" 以外的鍵、"args" 不是物件）：放行，照進這支hook之前的參數，當成它沒改；風險由掛hook的人自己承擔。
                agent往自己的stderr印一行英文警告（照proc v0.1.4第2、5條進 X/log），例如 <時間> agent: before_tool hook <名字> printed something other than {"args": {...}}; ignored it。不告訴模型。
                自己執行的hook，stderr預設混進stdout（呼叫格式第7條）：放行時印了字、或stderr有東西，這支的改寫就不算數。要印別的東西，自己導開。
        同一個事件上好幾支-b：照ls的順序一支接一支，後一支拿到的 "args" 是前一支改過的；任何一支擋下就停，後面的不跑。
            排在前面的hook只看到它之前改過的那一份，後面的hook可以把參數改成它本來會擋的樣子。要看最後那一份，就最後掛（調順序就rm再add）。
            只通知的hook照舊：事件一發生就排進去，拿到的是改之前的。
        改過的參數，這一版不再驗inputSchema：直接交給工具，工具自己要防。
        只能換參數；工具名、id換不了。
        誰看到哪一份：
            工具：收到改過的。tool事件："args" 是改過的，有改過時多帶 "orig_args"。
            模型：不知道被改過。回給它的照工具的輸出，不加說明；history裡它那次呼叫照它原本給的。
        只有before_tool的-b看stdout。別的before_事件（before_received、before_llm）照v0.1.5：-b返回碼0時stdout不看，改不到。emit發的事件不經過before_tool。
    3.v0.1.5「能執行任意指令的工具…要擋就在before_tool掛-b的hook，由它決定放行哪些」：要看指令、改指令也在這裡（第2條）。哪支工具會跑指令、指令在參數的哪一欄，由那支hook自己認，tooldef不動。這種hook規範不管；出廠可以附一支當範例，預設不掛。
```

版號：下午那版佔的「執行中的本體 v0.1.13」與「tooldef v0.1.1」都不用了；重擬時 hook補事件佔位的 v0.1.17 也不用，進 UA 時照順序是 v0.1.14。tools call 擬稿佔的版號要它進 UA 時再排。

## 拍板題（1 題，第 146 段已答：甲）

下面是答題前的原文，留著當過程。

**第 1 題　攔截程式算規範，還是只是範例**（第 146 段「都按推薦」＝甲）

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 只是範例：proto9 出廠附一支（像上面的 `shell-guard`），設定檔的格式是它自己的，不寫進規範，也不預設掛上 | 規範一個字不加；每個人照自己要擋的東西改它或另寫一支 | 別人寫的攔截程式，表的格式可能各不一樣 |
| 乙 | 寫進規範：固定名字、設定檔的位置與格式（對照表、禁止清單、改寫規則），出廠預設掛上 | 每隻 agent 一起來就有同一套攔截；別的工具可以照固定格式補表 | 要多一份規範；「改寫規則」要定成一套小語言；預設掛上會讓沒設定的人也被擋 |

理由：要擋什麼每個人不一樣；proto8 逐條擋指令的 guard 一直被繞、最後沒出廠。規範只管介面（`-b` 的 stdout），攔截的規則留給程式自己。

**已定、不再問**（第 136～140、146 段）：
- 不加 `before_shell` 事件；用 `before_tool` 掛 `-b` 的攔截程式（第 136、138 段）。
- 改寫併進 `-b` 的 stdout，不另開 `-r`（第 137、138 段）。
- 指令被改了，模型不知道（第 139 段）。
- 對照表只放攔截程式，tooldef 不動、不加 `--shell`（第 140 段）。
- 攔截程式只當範例，出廠附一支、預設不掛（第 146 段）。
- 舊稿第 2 題（工具裡面再跑的指令）、第 4 題（agent 自己的 `kernel exec`）因第 136～138 段不再問：沒有 before_shell 事件，這兩題就沒有東西可以接。舊稿第 3 題（能不能改）由第 137、138 段答了。

**不問，AI 取的**：
- 名字 `shell-guard`、設定檔 `shell-guard.json` 放在程式旁邊、三個鍵 `tools`、`deny`、`prefix`。
- 對照表的值只寫一層鍵名（`"command"`），不用 JSON Pointer；參數更深的工具，自己的攔截程式自己處理。
- 範例只看字串指令；指令是字串陣列（argv）的工具，範例直接放行。要管就改程式。
- 範例用 Python；也可以是 sh 加 jq，hook 照呼叫格式呼叫就好，不限語言。
- 一次性的 `S agent ask`（事件的 `"agent"` 是 null）照樣能用：範例不靠 `"agent"`。
- 想要攔截程式看到「別的 hook 改完的最後版本」，就把它最後掛（hook補事件第 6 題，第 146 段照推薦）。
- 範例要不要真的放進 proto9 出廠、放在哪個夾（例如 `$AOS_HOME/tool/` 底下）還沒定；條文只寫「出廠可以附一支當範例，預設不掛」。

## 留意與證據不足

- **沒補表的工具直接放行。** 這是第 140 段乙的代價：新加一支會跑指令的工具卻忘了補表，攔截程式不會擋它。
- **stdout 印錯就放行**（第 146 段「風險自己承擔」）。攔截程式想擋卻返回 0、或想改卻把 JSON 寫壞，指令都會照原樣跑；只有 `X/log` 會多一行警告。要擋就一定返回非 0。
- **改過的不再驗**（第 146 段）。攔截程式改壞參數（例如拿掉必填欄），工具會直接收到；`prefix` 這種只改字串內容的不受影響。
- **模型不知道指令被改了**（第 139 段）。下午推薦告知一行的理由是：結果跟模型給的指令對不上時（例如 `timeout` 砍掉了），模型不知道為什麼，可能一直重試。範例的 `prefix` 就是這種情形；真要這樣改，最好改得不影響結果，或乾脆擋下、在理由裡叫模型自己改。
- 範例只在 scratchpad 用假的事件 JSON 跑過四種情形，沒有掛到原型的 agent 上跑；原型現在的 `-b` 也還不會讀 `{"args": {...}}`（條文已進 v0.1.14，原型還沒照改）。
- 比對字串只擋失手。`sh -c "$(echo Z2l0IHB1c2g= | base64 -d)"` 這種就繞過去了；這不是這支程式能解的。
- 業界那份（01）全憑記憶，沒有上網查。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| [06-第146到147段定案](06-第146到147段定案.md) | 第 146 段的答案、草擬原本是什麼、他改了什麼、寫進 UA 的哪一條 | opus |
| [05-第136到138段改向](05-第136到138段改向.md) | 下午舊擬稿全文留底、為什麼改、新舊對照、連帶要改的別的擬稿 | opus |
| 01-蒐集-規範與原型（中間稿已刪，看 git 歷史） | 各系列最高版號；hook、事件、emit、工具、cwd 條文逐字；使用者原話；原型怎麼發事件、怎麼叫工具；agent 看不到工具裡面 | sonnet |
| 01-蒐集-proto8（中間稿已刪，看 git 歷史） | proto8 的 hook 點、shell 工具、guard（逐條擋指令一直被繞、最後沒出廠）、「hook 只擋失手」的立場 | sonnet |
| 01-蒐集-業界（中間稿已刪，看 git 歷史） | Claude Code PreToolUse、Codex execpolicy、Gemini、sudoers、rbash、seccomp、AppArmor、Landlock 等（憑記憶） | sonnet |
| 02-匯總（中間稿已刪，看 git 歷史） | 事實表 F1～F17、要回答的六個問題、約束、方案 A～E | opus（帶隊） |
| 03-fable方案（中間稿已刪，看 git 歷史） | 各方案評估、比較表、推薦 A＋B、條文擬稿、拍板題初稿（下午版） | fable |
| 04-細化（中間稿已刪，看 git 歷史） | 核對 03、邊緣 E1～E9、條文定稿、拍板題定稿 4 題（下午版） | opus |
