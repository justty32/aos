這夾是「hook 補 started 事件與 -r 改寫」的調查與擬稿（搬移調查的介面 I12：started 取代 proto8 loop 的 after_start，`-r` 取代 proto8 before_tool 改參數），這份是給使用者看的入口：結論、擬稿、方案比較、拍板題、各檔連結。

題目原話：
- 第 124 段：「proto8的工具，裡面很多都是我覺得其實不需要的，這塊之後可以慢慢磨，先不管。全景頁這塊也先不管，這是一個爛攤子，我之後會整個重新規劃。但剩下的都得做。」
- 第 129 段：「剩下的就一次全派出去吧」

全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動。網頁：[`proto9/docs/pages/drafts-1207/hook-started-rewrite.html`](../../../../../proto9/docs/pages/drafts-1207/hook-started-rewrite.html)（桌面 `aos-規範草擬-1207/` 也有一份）。

## 結論

1. **兩件事互不相干，可以分開定。** started 是一個新事件；`-r` 是一種新的掛法。
2. **started：每次起來都發。** 第一次起來、kernel 的 start、wake、kernel 再起時的自動叫醒都算。事件帶 `"restored": true|false`，分得出「第一次」與「接著原本體再起」。agent 分不出 start 和 wake，所以只給這一欄。
3. **started 只通知。** hook 失敗不影響它起來；要它停，hook 自己叫 `ctl stop`。這改掉 proto8「after_start 失敗就起不來」（你 11-20、11-21 定的），所以列成第 2 題。發的時刻：能收話、它起的 proc 叫醒之後，開始做事之前。第一次起來時，只有原始碼夾裡掛的 hook 收得到。
4. **`-r`：先只開在 before_tool，改工具的參數。** hook 回 0 並印 `{"args": {...}}` 就換掉參數；印空的就是不改；非 0、當掉、逾時就擋，跟 `-b` 一樣。改不了工具名。
5. **順序**：驗參數 → 所有 `-r` → 有改過就再驗一次 → 所有 `-b` → before_shell → 執行。守門的 `-b` 一定看到最後要跑的那一份。
6. **誰看到什麼**：工具收到改過的參數，history 裡模型那次呼叫不動。回給模型的結果前面多一行 `(arguments rewritten by hook 名字)`，只說被誰改，不說改成什麼。`tool` 事件同時帶改後的 `args` 和原本的 `orig_args`。
7. **改動量**：執行中的本體一版約 26 行，原始碼一版約 4 行（多一個 `rewrite/` 資料夾）。呼叫格式、kernel、proc、tooldef 不動。原型約改 65 行。

## 擬稿（全部【擬】；版號是 AI 取的佔位）

UA 的執行中的本體到 v0.1.13。今天別的擬稿已經佔了 v0.1.13～v0.1.16，所以這份先寫 v0.1.17。原始碼到 v0.1.5，檢查時呼叫的擬稿佔了 v0.1.6，所以先寫 v0.1.7。進 UA 時照當時順序重編。

```
aos agent規範v0.1.17・執行中的本體（依呼叫格式v0.0.11；started事件、-r改寫）【擬】：
    1.started：這隻起來時發的內建事件，加進v0.1.5的現有事件；v0.1.6的emit不能發它（同cancelled）。
        每次起來都發一次：第一次起來，與每次被再起（v0.1.9：kernel的start、wake，kernel再起時的自動叫醒）。
        事件JSON：{"agent", "restored": true或false}。
            true＝這次接著本體裡存的東西起來（v0.1.9）；false＝沒有存著的（第一次），或存的讀不回來。
            分不出是start還是wake，也不帶上次是怎麼停的。
        什麼時候發：能收話之後、它起的proc叫醒之後（v0.1.10），開始做事之前。hook回頭叫它（say、emit、status…）叫得到。
            不保證是這次起來的第一個事件；不等hook跑完。
        只通知：不是before_開頭，-b、-r都掛不上。hook失敗不影響它起來；要它停，hook自己叫 "agent" 的 ctl stop。
        第一次起來時，收得到的只有原始碼預設掛的（S/agent/hooks/started/notify/）；跑著時才掛上的，下一次再起才收得到（v0.1.9）。
        原始碼的一次性 agent ask（原始碼v0.1.1）不發。
        停的那一頭不另加事件：變成stopping時已經發status（v0.1.5）。
    2.hook <事件> add -r|--rewrite [-t|--timeout S] <target>：能改寫的hook。-r隱含-b：等它跑完才往下做；-r與-b一起給就是-r。
        現在只能掛在before_tool上；掛在別的事件上，返回碼非0，stdout用英文說明並列出能改寫的事件。之後要加再加。
        hook的返回碼與stdout：
            非0、當掉、逾時：擋，照v0.1.5的-b（stdout當理由）。
            0，stdout是空的（只有空白也算）或 {}：不改，放行。
            0，stdout是 {"args": {...}}：這次呼叫的參數整份換成它。
            0但寫壞了（不是一個JSON物件、有 "args" 以外的鍵、"args" 不是物件）：擋，理由用英文說明是哪支hook寫壞。
                自己執行的hook，stderr預設混進stdout（呼叫格式第7條）；要印別的東西，自己導開。
        只能換參數；工具名、id、via（tools call）換不了。
        順序：驗inputSchema → before_tool的-r（照ls的順序，後一支拿到的 "args" 是前一支改過的）→ 有改過就再驗一次inputSchema → before_tool的-b → before_shell → 執行。
            任何一支擋下就停，後面的不跑。再驗不過：不執行，錯誤當這次呼叫的結果回給模型（同v0.1.4），寫明是哪幾支hook改的。
        誰看到哪一份：
            只通知的hook：照舊，拿到的是改之前的。
            後面的-r、-b、before_shell的hook，與tool事件："args" 是改過的，多帶 "orig_args"：改之前（模型或呼叫的人給）的那一份。沒改過就沒有 "orig_args"。
            工具：收到改過的。history裡模型的那次呼叫：照模型原本給的，不改。
            回給模型的：這次有改過，就在前面多一行 (arguments rewritten by hook <名字>)，好幾支用逗號列出；不印改成什麼。後來被擋下、再驗不過也一樣有這一行。
                tool事件的 "result" 不含這一行。
        外面用tools call叫的（via是call）一樣經過-r；它的stdout照tools call的規則，不加那一行；-r寫壞、再驗不過算「工具沒跑」。
        timer到點叫的、emit發的事件，都不經過before_tool，改不到。
        hook <事件> ls、hook ls -a 那一欄多一個值：rewrite（原本是blockable或notify）。被再起時（v0.1.9），hook是哪一種跟著接著用。

aos agent規範v0.1.7・原始碼（依呼叫格式v0.0.11；hook多一種擺法）【擬】：
    S/agent/hooks/<事件>/rewrite/：一個hook一個，放在這裡的就是-r的（執行中的本體v0.1.17第2條）；逾時照v0.1.3用預設60秒。
        只有能改寫的事件底下的rewrite/算數（現在只有before_tool）；別的事件底下的不載入，跑著的agent把警告寫進status。
    S agent hook <事件> ls、S agent hook ls -a（v0.1.2）那一欄一樣多一個值rewrite。
    started的hook照v0.1.3擺在 S/agent/hooks/started/notify/，不用另外定。
```

例子：把 `write` 工具的路徑改到沙盒底下。

```
$ cat /home/u/hooks/sandbox-path
#!/bin/sh
jq -c 'if .name=="write" then {args: (.args + {path: ("/tmp/sbx/" + (.args.path|ltrimstr("/")))})} else {} end'
$ aoscall X agent hook before_tool add -r /home/u/hooks/sandbox-path
sandbox-path
```

模型叫 `write {"path": "notes.txt", "text": "hi"}`，工具收到的是 `{"path": "/tmp/sbx/notes.txt", "text": "hi"}`。模型拿到的結果：

```
(arguments rewritten by hook sandbox-path)
ok: wrote 2 bytes
```

started 的 hook 收到：`{"event": "started", "agent": "/home/u/.aos/k/kernel/procs/3", "restored": true}`。

順手要改的別的擬稿（等它們進 UA 時一起改）：
- before_shell：事件有改過時多帶 `"orig_args"`；「不能改指令」那句後面接「要改，在before_tool掛-r改參數」。
- timer：「叫醒它起的proc之後才開timer」補成「…、發started之後才開timer」。
- tools call：條文不用改。

## 方案比較

started：

| 方案 | 分得出第一次和再起 | 再起時能掛事 | 對得上 proto8 after_start | 內建事件名 | 條文 | 原型 |
|---|---|---|---|---|---|---|
| **SA 每次都發＋`restored`（推薦）** | 是（一欄） | 能 | 是，還多一欄 | 1 個 | 約 11 行 | 約 6 行 |
| SB 只有第一次 | 只有第一次 | 不能 | 只搬一半 | 1 個 | 約 5 行 | 約 5 行 |
| SC `started`／`restarted` | 是（兩個名字） | 能 | 是 | 2 個 | 約 8 行 | 約 7 行 |
| SD 再帶上次怎麼停的 | 是，再加停的原因 | 能 | 是 | 1 個 | 約 11 行 | 約 20 行（被 kill -9 時記不到） |

`-r`：

| 方案 | 改得到 | 模型以為的和實際的 | 條文 | 原型 |
|---|---|---|---|---|
| **RA 只開 before_tool（推薦）** | 工具的參數 | 差一支工具的參數，有一行告知 | 約 15 行 | 約 60 行 |
| RB 所有 before_ 都開 | 參數、收進來的話、指令、（問模型的內容） | 連說話的人的原話都可能不一樣 | 約 22 行起 | 約 80 行 |
| RC 不做 | 無 | 永遠一樣 | 0 | 0 |

次佳：started 用兩個事件名（SC），如果你覺得要讀 JSON 才分得出來太麻煩。`-r` 這版不做（RC），因為 proto8 出廠的 handler 沒有一支用改寫。

## 拍板題（6 題）

「第 N 段」指你回這題時的段號。

**第 1 題　started 什麼時候發，hook 怎麼分第一次和再起**
- 甲【推薦】每次起來都發，帶 `"restored": true|false`。分不出 start 和 wake。
- 乙　只有第一次起來發。再起時要做事的沒地方掛；跑著時才掛上的永遠收不到。
- 丙　兩個事件名：`started`（第一次）、`restarted`（再起）。兩邊都要的 hook 得掛兩次。

理由：你 11-11 給 on_clock 定過「每次睡醒、重起也都會先跑一次」；proto8 after_start 也是每次都發；timer、使用者專區兩份擬稿都要再起時也發。

**第 2 題　started 的 hook 失敗，agent 要不要跟著起不來**
- 甲【推薦】不要。只通知，失敗不管；要它停的 hook 自己叫 `ctl stop`。
- 乙　要，照 proto8（你 11-20「四個點都跟著停」、11-21「daemon 也停」）。要讓 started 破例能掛 `-b`（或加 `before_start`），kernel exec「一秒內回完」跟 hook 的 60 秒要另外合。壞掉的 hook 存在本體裡，每次再起都起不來；它沒在跑，就叫不到 `hook rm`，只能去改存檔。

理由：甲不加東西，也不會卡死。但這是改掉你在 proto8 定過的事，所以要問。

**第 3 題　`-r` 能掛在哪些事件上**
- 甲【推薦】只有 before_tool，改工具的參數。
- 乙　再加 before_received，改收進來的那句話。原話不留（proto8 是這樣），要多定誰看到哪一份。
- 丙　這版不做 `-r`，只做 started。要改就擋下、理由寫「請改成…」，模型自己重叫。

理由：要搬的只有 before_tool 改參數。before_llm 的事件裡沒有內容，要改得先把整份對話放進事件。

**第 4 題　同一個 before_tool 上有 `-r` 也有 `-b`，誰先跑**
- 甲【推薦】`-r` 全部先跑（照 ls 順序，一支接一支），再跑 `-b`。守門的一定看到最後要跑的那一份。
- 乙　全部照 ls 順序混著跑。規則最少；但先掛上的 `-b` 看的是改之前的，後面的 `-r` 可以把它改成本來會擋的樣子。ls 順序是掛上去的先後，事後調不了。

**第 5 題　參數被改了，模型知不知道**
- 甲【推薦】知道一行：結果前面加 `(arguments rewritten by hook 名字)`，不說改成什麼；history 裡它那次呼叫不動。
- 乙　不告訴（proto8、Claude Code 都這樣）。結果對不上時，模型不知道為什麼，可能一直重試。
- 丙　把 history 裡它那次呼叫換成實際跑的。模型會看到自己沒說過的參數；hook 塞進去的東西（例如金鑰）會進 history。

三種都一樣：`tool` 事件帶實際跑的 `args`，有改過時多帶 `orig_args`。

**第 6 題　before_shell（那份擬稿的第 3 題）要不要也能改指令**
- 甲【推薦】不要。before_shell 只放行或擋；要改指令，在 before_tool 掛 `-r` 改參數，before_shell 拿到的就是改過的。
- 乙　before_shell 也能掛 `-r` 改 `command`；agent 寫回參數那一欄、再驗一次。同一件事兩個入口。

理由：指令本來就是參數裡的一欄。這裡選甲，before_shell 的第 3 題就是甲。

**不問，AI 取的（做了會報）**：
- 名字：`restored`、`orig_args`、`-r｜--rewrite`、資料夾 `rewrite/`、ls 的值 `rewrite`。
- stdout 的樣子 `{"args": {...}}`。空的或 `{}` 就是不改。多了別的鍵、或不是物件，算寫壞、擋下（proto8 是悄悄丟掉）。
- started 發在它起的 proc 叫醒之後、開 timer 之前。不保證是第一個事件，也不等 hook 跑完。
- 一次性的 `S agent ask` 不發 started。started 不帶上次怎麼停的。存檔讀不回來算 `restored: false`。
- `-r` 全部跑完才再驗一次。沒有 hook 真的改，就不再驗。
- 告知那一行只寫 hook 名。被擋下、再驗不過時也有。`tool` 事件的 `result` 和 `tools call` 的 stdout 不含這一行。
- 只通知的 before_tool hook 照舊看改之前的。
- 原始碼夾的 `rewrite/` 擺在不能改寫的事件底下就不載入，警告寫進 status。
- 版號 v0.1.17、原始碼 v0.1.7 是佔位。

全部細節見 [04-細化](04-細化.md) 第三、四、六節。

## 證據不足

- 你沒講過 started 和 `-r`。兩件都只出自搬移 I12 的草樣，加上第 124 段。`-r` 在 proto8 出廠時沒有 handler 在用，所以第 3 題留了丙。
- 業界那份全憑記憶，沒有上網查。只拿了大方向：一個事件帶來源欄位、先改寫再守門。
- started 會不會排在 received 前面，沒做實驗，所以條文寫「不保證」。
- 自己執行的 hook 的 stderr 會混進 stdout，弄壞 `-r` 的 JSON。這份選「寫壞就擋」，條文裡提醒一句，沒有改呼叫格式第 7 條。
- 告知那一行對模型有沒有用，沒有驗。
- 原型沒改、沒跑。改動量是讀程式估的。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| [01-蒐集-規範與原型](01-蒐集-規範與原型.md) | 各系列版號；hook、emit、goal、cancelled、再起的條文逐字；原型怎麼發事件、怎麼再起；改寫會接在哪；別的擬稿跟 hook 有關的片段；使用者原話 | sonnet |
| [01-蒐集-proto8](01-蒐集-proto8.md) | loop 四點（after_start 每次新起都發、失敗＝起不來）；agent-fsm 改欄位的規矩、白名單、串法；改寫不留痕；出廠 handler 沒有一支用改寫 | sonnet |
| [01-蒐集-業界](01-蒐集-業界.md) | Claude Code SessionStart／PreToolUse、Gemini、Codex、Kubernetes admission、systemd、git hooks、攔截器（憑記憶） | sonnet |
| [02-匯總](02-匯總.md) | 事實表 F1～F21、proto8 P1～P9、業界 W1～W3、要回答的 S1～S8／R1～R11、約束、方案空間 | opus（帶隊） |
| [03-fable方案](03-fable方案.md) | 各方案評估與比較表、推薦 SA＋RA、條文擬稿、拍板題初稿 7 題、原型改動估計 | fable |
| [04-細化](04-細化.md) | 核對 03（補正 K1～K8）、邊緣 E1～E10、條文定稿、原型改動清單、拍板題定稿 6 題 | opus |
