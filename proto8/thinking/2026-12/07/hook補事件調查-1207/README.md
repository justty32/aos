這夾是「hook 補 started 事件與改寫參數」的調查與擬稿（搬移調查的介面 I12：started 取代 proto8 loop 的 after_start；改參數取代 proto8 before_tool 改 arguments），這份是給使用者看的入口：結論、擬稿、拍板題、各檔連結。

題目原話：
- 第 124 段：「proto8的工具，裡面很多都是我覺得其實不需要的，這塊之後可以慢慢磨，先不管。全景頁這塊也先不管，這是一個爛攤子，我之後會整個重新規劃。但剩下的都得做。」
- 第 129 段：「剩下的就一次全派出去吧」
- 第 137 段：「等等，hook啓動後，不是會把一些東西丟給這個程式嗎？我記得是把工具呼叫丟給stdin？然後吃他的stdout結果，這個stdout結果可以設計一下，我認爲需要包含"呼叫失敗"，"修改過的工具呼叫"等。」
- 第 138 段：「1.併。2.好。」（改寫併進 `-b` 的 stdout、不另開 `-r`；重擬這份與 before_shell）
- 第 139 段：「不用讓模型知道。」（參數被 hook 改了）

**這版是第 136～139 段之後的重擬。** started 那半照下午原樣；改寫那半從「新旗標 `-r`」改成「`-b` 的 stdout 格式」。下午的 `-r` 擬稿留底在 [05-第136到138段改向](05-第136到138段改向.md)，那裡也寫了為什麼改、新舊差在哪。01～04 是下午的調查過程，沒動。

網頁：[`proto9/docs/pages/drafts-1207/hook-started-rewrite.html`](../../../../../proto9/docs/pages/drafts-1207/hook-started-rewrite.html)。規範檔、原型都沒動。

## 結論

1. **兩件事互不相干，可以分開定。** started 是一個新事件；改參數是 `-b` hook 的 stdout 多一種意思。
2. **started：每次起來都發**（照下午）。第一次起來、kernel 的 start、wake、kernel 再起時的自動叫醒都算。事件帶 `"restored": true|false`。
3. **started 只通知**（照下午）。hook 失敗不影響它起來；要它停，hook 自己叫 `ctl stop`。這改掉 proto8「after_start 失敗就起不來」，所以列成第 2 題。
4. **已定（第 137、138 段）：改寫併進 `-b`，不另開 `-r`。** 掛在 before_tool 上的 `-b` hook，返回碼與 stdout 一次講完：

   | hook 的反應 | 意思 |
   |---|---|
   | 返回碼非 0（當掉、逾時也算），stdout 是文字 | 擋下，文字當理由回給模型（跟 v0.1.5 一樣） |
   | 返回碼 0，stdout 空 | 放行，不改 |
   | 返回碼 0，stdout 是 `{"args": {...}}` | 放行，改成這份參數去跑 |

5. **好幾支 `-b`：照 ls 的順序一支接一支**，前一支改過的參數交給下一支；任何一支擋下就停。全部跑完、有改過，再驗一次 inputSchema。
6. **已定（第 139 段）：模型不知道參數被改了。** 回給它的結果前面不加說明；history 裡它那次呼叫照它原本給的。工具收到改過的；`tool` 事件帶改過的 `args` 和原本的 `orig_args`。
7. **改動量**：執行中的本體一版約 22 行；原始碼不用開新版（`blockable/` 本來就有）。呼叫格式、kernel、proc、tooldef 不動。原型約改 45 行。

## 擬稿（全部【擬】；版號是 AI 取的佔位）

UA 的執行中的本體到 v0.1.13，別的擬稿佔了 v0.1.13～v0.1.16（tools call 也寫 v0.1.13，要重編），所以這份照下午先寫 v0.1.17，進 UA 時照當時順序重編。下午佔的原始碼 v0.1.7 這版不用了。

```
aos agent規範v0.1.17・執行中的本體（依呼叫格式v0.0.11；started事件、-b的hook能改參數）【擬】：
    1.started：這隻起來時發的內建事件，加進v0.1.5的現有事件；v0.1.6的emit不能發它（同cancelled）。
        每次起來都發一次：第一次起來，與每次被再起（v0.1.9：kernel的start、wake，kernel再起時的自動叫醒）。
        事件JSON：{"agent", "restored": true或false}。
            true＝這次接著本體裡存的東西起來（v0.1.9）；false＝沒有存著的（第一次），或存的讀不回來。
            分不出是start還是wake，也不帶上次是怎麼停的。
        什麼時候發：能收話之後、它起的proc叫醒之後（v0.1.10），開始做事之前。hook回頭叫它（say、emit、status…）叫得到。
            不保證是這次起來的第一個事件；不等hook跑完。
        只通知：不是before_開頭，-b掛不上。hook失敗不影響它起來；要它停，hook自己叫 "agent" 的 ctl stop。
        第一次起來時，收得到的只有原始碼預設掛的（S/agent/hooks/started/notify/）；跑著時才掛上的，下一次再起才收得到（v0.1.9）。
        原始碼的一次性 agent ask（原始碼v0.1.1）不發。
        停的那一頭不另加事件：變成stopping時已經發status（v0.1.5）。
    2.before_tool的-b能改參數（不另加旗標）：
        before_tool的事件JSON：{"agent", "name": 工具名, "id": 這次呼叫的id, "args": 這次的參數}；前面有hook改過時多帶 "orig_args"：改之前（模型或呼叫的人給）的那一份。
        掛在before_tool的-b，返回碼與stdout：
            非0、當掉、逾時：擋，照v0.1.5（stdout當理由，當這次呼叫的結果回給模型）。
            0，stdout是空的（只有空白也算）：放行，不改。
            0，stdout是 {"args": {...}}：放行，這次呼叫的參數整份換成它。
            0但stdout是別的（不是JSON物件、有 "args" 以外的鍵、"args" 不是物件）：擋，理由用英文說明是哪支hook的stdout不合。
                自己執行的hook，stderr預設混進stdout（呼叫格式第7條）；要印別的東西，自己導開。
        同一個事件上好幾支-b：照ls的順序一支接一支，後一支拿到的 "args" 是前一支改過的；任何一支擋下就停，後面的不跑。
            只通知的hook照舊：事件一發生就排進去，拿到的是改之前的。
        全部跑完、有改過：再驗一次inputSchema；驗不過就不執行，當成被擋，理由用英文說明改過的參數不合inputSchema、是哪幾支hook改的。
        只能換參數；工具名、id、via（tools call）換不了。
        誰看到哪一份：
            工具：收到改過的。tool事件："args" 是改過的，有改過時多帶 "orig_args"。
            模型：不知道被改過。回給它的照工具的輸出，不加說明；history裡它那次呼叫照它原本給的。
        外面用tools call叫的（via是call）一樣經過；hook的stdout不合、再驗不過，都算「工具沒跑」。
        timer到點叫的、emit發的事件，都不經過before_tool，改不到。
        別的before_事件（before_received、before_llm）照v0.1.5：-b返回碼0時stdout不看，改不到。
    3.v0.1.5「能執行任意指令的工具…要擋就在before_tool掛-b的hook，由它決定放行哪些」後面接：要看指令、改指令也在這裡，哪支工具、指令在哪一欄由那支hook自己認。
```

例子：把 `write` 工具的路徑改到沙盒底下。

```
$ cat /home/u/hooks/sandbox-path
#!/bin/sh
jq -c 'if .name=="write" then {args: (.args + {path: ("/tmp/sbx/" + (.args.path|ltrimstr("/")))})} else empty end'
$ aoscall X agent hook before_tool add -b /home/u/hooks/sandbox-path
sandbox-path
```

模型叫 `write {"path": "notes.txt", "text": "hi"}`，工具收到的是 `{"path": "/tmp/sbx/notes.txt", "text": "hi"}`；模型拿到的就是工具的輸出 `ok: wrote 2 bytes`，看不出被改過。`tool` 事件帶 `"args"`（改後）與 `"orig_args"`（原本）。不是 `write` 的工具，jq 什麼都不印＝不改。

started 的 hook 收到：`{"event": "started", "agent": "/home/u/.aos/k/kernel/procs/3", "restored": true}`。

攔截 shell 指令的範例程式（`shell-guard`）在 [before_shell 那份](../before_shell調查-1207/README.md)。

順手要改的別的擬稿（等它們進 UA 時一起改）：
- tools call：順序裡的 `before_shell` 拿掉；「`-b` 的 stdout 不合、再驗不過」歸「其他非 0：工具沒跑」，例子可以補一個。
- timer：「叫醒它起的proc之後才開timer」補成「…、發started之後才開timer」（照下午）。
- eca：CLI 的 Bash 原本要發 before_shell，要改問成「要不要經過 before_tool」（見 before_shell 那份的 05）。
- 下午寫的「順手改 before_shell 擬稿」兩條作廢。

## 拍板題（6 題）

「第 N 段」指你回這題時的段號。

**第 1 題　started 什麼時候發，hook 怎麼分第一次和再起**（下午原題）
- 甲【推薦】每次起來都發，帶 `"restored": true|false`。分不出 start 和 wake。
- 乙　只有第一次起來發。再起時要做事的沒地方掛；跑著時才掛上的永遠收不到。
- 丙　兩個事件名：`started`（第一次）、`restarted`（再起）。兩邊都要的 hook 得掛兩次。

理由：你 11-11 給 on_clock 定過「每次睡醒、重起也都會先跑一次」；proto8 after_start 也是每次都發；timer、使用者專區兩份擬稿都要再起時也發。

**第 2 題　started 的 hook 失敗，agent 要不要跟著起不來**（下午原題）
- 甲【推薦】不要。只通知，失敗不管；要它停的 hook 自己叫 `ctl stop`。
- 乙　要，照 proto8（你 11-20「四個點都跟著停」、11-21「daemon 也停」）。要讓 started 破例能掛 `-b`（或加 `before_start`），kernel exec「一秒內回完」跟 hook 的 60 秒要另外合。壞掉的 hook 存在本體裡，每次再起都起不來；它沒在跑，就叫不到 `hook rm`，只能去改存檔。

理由：甲不加東西，也不會卡死。但這是改掉你在 proto8 定過的事，所以要問。

**第 3 題　返回碼 0，stdout 卻寫壞了（不是空、也不是合格的 `{"args": {...}}`），怎麼辦**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 擋下，理由用英文寫是哪支 hook 的 stdout 不合 | 想改卻寫錯的，不會悄悄照原參數跑 | 現有的 `-b` hook 放行時順手印了字（例如 `ok`）的，會變成擋；要改成放行時不印。自己執行的 hook 的 stderr 會混進 stdout，也會變成擋 |
| 乙 | 當成放行、不改，照原參數跑；寫一行警告進 status | 舊的 hook 照常；印錯不會害工具不能用 | 想改的沒改成，工具照原參數跑了，hook 的人不一定發現 |

理由：守門程式寫錯時，寧可擋下讓人發現；照原參數跑，可能正好跑了 hook 想攔的東西。v0.1.5 的 `-b` 放行時本來就沒人看 stdout，現有會印字的 hook 很少。

**第 4 題　改過的參數，要不要再驗一次 inputSchema**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 全部 hook 跑完、有人改過，才再驗一次；驗不過就不執行，當成被擋 | 工具一定收到合格的參數；只驗一次（下午擬稿就是這樣） | 中間某支改壞、後一支又改好的，也會過；壞在哪支要看理由裡列的 hook 名 |
| 乙 | 每支改完就驗一次 | 壞在哪一支馬上知道 | 多驗幾次；中間版本不合、最後才合的會被擋 |
| 丙 | 不再驗 | 最省 | 工具可能收到不合 inputSchema 的參數，工具自己要防 |

理由：v0.1.4 定了「叫工具前先拿 inputSchema 驗參數」，工具可以相信收到的是合格的；改寫不該破這個保證。

**第 5 題　stdout 改寫能用在哪些 before_ 事件**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 只有 before_tool，改工具的參數 | 要搬的（proto8 before_tool 改 arguments）就這個；攔截 shell 指令也只要這個 | 想改收進來的話做不到，只能擋 |
| 乙 | 再加 before_received：stdout 印 `{"text": "..."}` 換掉收進來的那句話（原型的 before_received 事件是 `{"text", "queue"}`） | hook 能幫說話的人改字、遮掉金鑰 | 原話不留（proto8 是這樣）；要再定 received 事件、say／ask 的人看到哪一份；別的 before_received 的 `-b` 放行時印了字也會開始被讀 |
| 丙 | 所有 before_ 都能，before_llm 也算 | 一套規則管到底 | before_llm 的事件裡沒有對話內容，要改得先把整份對話放進事件 |

理由：要搬的只有 before_tool 改參數。以後要開別的事件，格式照樣是「返回碼 0＋一個 JSON 物件」，只是鍵不同。

**第 6 題　守門的 hook 排在前面，看到的是改之前的參數，要不要管**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 不管。照 ls 的順序（就是掛上去的先後）；要看最後版本的，就最後掛。事件裡有 `orig_args`，後面的 hook 看得出前面有人改過 | 規則最少，跟第 138 段那張表一致 | 要調順序只能 `rm` 再 `add`；先掛的守門 hook，後面的 hook 可以把參數改成它本來會擋的樣子 |
| 乙 | `hook add` 多一個 `--first`（或 `--before 名字`）讓人調位置 | 不用拆掉重掛就能排順序 | 多一個旗標；ls 順序不再等於掛上去的先後 |
| 丙 | 有人改過，就把改後的版本從第一支重跑一遍，直到沒人再改 | 每支都看到最後版本 | hook 會被叫好幾次；兩支互改會兜圈，要再定上限 |

理由：下午的做法是「改的先跑、守門的後跑」，但那要靠 `-r` 分出誰會改；第 138 段併成一種 `-b` 之後就分不出來了。最簡單的是讓人自己決定掛的順序。

**已定、不再問**：
- 改寫併進 `-b` 的 stdout，不另開 `-r`（第 137、138 段）。所以下午的第 4 題（`-r` 與 `-b` 誰先跑）與第 6 題（before_shell 要不要也能改指令）因第 136～138 段不再問。
- 參數被改了，模型不知道（第 139 段）。下午的第 5 題不再問。

**不問，AI 取的（做了會報）**：
- 名字 `restored`、`orig_args`；stdout 的樣子 `{"args": {...}}`。
- 「不改」只認空的 stdout（只有空白也算）；下午也收 `{}`，這版不收，因為 `{}` 跟「沒寫 args」一樣算不合，規則少一條。
- history 裡模型那次呼叫照它原本給的：這是 main 對第 139 段「不用讓模型知道」的讀法，使用者沒說到 history。
- 再驗不過、或 stdout 不合時，模型拿到的理由會寫是哪支 hook（不寫改成什麼）。這等於讓模型知道「有 hook 動過」；第 139 段管的是改成功的時候，被擋本來就會看到 hook 的理由，所以沒有另外藏。
- before_tool 的事件 JSON 鍵名照原型（`name`、`id`、`args`），這是條文第一次寫明它們（洞 25）。tools call 擬稿另加的 `"via"` 照那份。
- 只通知的 before_tool hook 照舊看改之前的。
- started 發在它起的 proc 叫醒之後、開 timer（擬）之前；不保證是第一個事件，也不等 hook 跑完。一次性的 `S agent ask` 不發 started。存檔讀不回來算 `restored: false`。
- 版號佔位：執行中的本體 v0.1.17；原始碼這版不開。

## 留意與證據不足

- **模型不知道被改**（第 139 段）。下午推薦告知一行的理由是：結果跟模型給的參數對不上時，模型不知道為什麼，可能一直重試。寫 hook 的人最好改得不影響結果，或乾脆擋下、在理由裡叫模型自己改。
- 你沒講過 started。它只出自搬移 I12 的草樣，加上第 124 段。
- 業界那份全憑記憶，沒有上網查。
- started 會不會排在 received 前面，沒做實驗，所以條文寫「不保證」。
- 自己執行的 hook 的 stderr 會混進 stdout，會弄壞 JSON（第 3 題甲＝擋）。條文提醒一句，沒有改呼叫格式第 7 條。
- 原型沒改、沒跑。改動量是讀程式估的：`gate()` 讀 stdout、換 data、記下誰改的約 20 行；`run_tool` 用改後的參數、再驗、`orig_args` 約 12 行；started 約 7 行；測項另算。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| [05-第136到138段改向](05-第136到138段改向.md) | 下午 `-r` 擬稿全文留底、為什麼改、舊題去向、新舊對照 | opus |
| [01-蒐集-規範與原型](01-蒐集-規範與原型.md) | 各系列版號；hook、emit、goal、cancelled、再起的條文逐字；原型怎麼發事件、怎麼再起；改寫會接在哪；別的擬稿跟 hook 有關的片段；使用者原話 | sonnet |
| [01-蒐集-proto8](01-蒐集-proto8.md) | loop 四點（after_start 每次新起都發、失敗＝起不來）；agent-fsm 改欄位的規矩、白名單、串法；改寫不留痕；出廠 handler 沒有一支用改寫 | sonnet |
| [01-蒐集-業界](01-蒐集-業界.md) | Claude Code SessionStart／PreToolUse、Gemini、Codex、Kubernetes admission、systemd、git hooks、攔截器（憑記憶） | sonnet |
| [02-匯總](02-匯總.md) | 事實表 F1～F21、proto8 P1～P9、業界 W1～W3、要回答的 S1～S8／R1～R11、約束、方案空間 | opus（帶隊） |
| [03-fable方案](03-fable方案.md) | 各方案評估與比較表、推薦 SA＋RA、條文擬稿、拍板題初稿 7 題（下午版） | fable |
| [04-細化](04-細化.md) | 核對 03（補正 K1～K8）、邊緣 E1～E10、條文定稿、原型改動清單、拍板題定稿 6 題（下午版） | opus |
