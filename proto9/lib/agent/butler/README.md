執事（butler）這一側不叫模型的程式：把寄給使用者的信抄一份給執事的 hook、使用者寄信時頭尾那段固定的字、叫翻譯員翻一封信的工具程式、記下班時間並在下班前叫港口出港的程式。

# lib/agent/butler

← [lib](../../README.md)｜計畫：[user-butler-1217](../../../../thinking/2026-12/17/user-butler-1217/README.md)（03 信怎麼走、13 再確認、14 翻譯、16 翻譯員、19 下班前出港）｜沒有對應的規範夾：這一夾只用到 agent、mail、hook 現有的呼叫

執事與翻譯員本身是兩個出廠的原始碼夾 `src/eca-butler`、`src/eca-translator`（系統提示在 `install/eca-butler-system.md`、`install/eca-translator-system.md`）；這裡是它們旁邊固定的程式，同樣的輸入每次結果一樣。

## 入口

| 入口 | 誰叫 | 做什麼 |
|---|---|---|
| `mail_copy <執事的根> <topic> [<每小時幾封>]` | 掛在使用者那一隻的 `new_mail` 上（通知用的 hook） | 每封收到的信抄一份寄給執事，記一行 |
| `mail_copy --mark-seen <使用者的根>` | 掛 hook 之前人打一次 | 把信箱裡現有的信都記成處理過，不抄 |
| `mail_wrap [--title-line] [--confirm <檔>]` | 使用者寄信的那個指令（`me mail send`） | stdin 的內文頭尾各接一段 `confirm.txt` 的字，印到 stdout |
| `mail_translate <抄本號碼>` | 執事的工具 `tool/base/mail_translate`（`AOS_AGENT_SELF` 是執事） | 叫翻譯員翻那一份抄本、檢查、存檔、記帳 |
| `leave_set [HH:MM \| clear]` | 執事的工具 `tool/base/leave_set`；使用者的 `me leave` | 記今天的下班時間（使用者設定了何時會關機離開），換掉執事身上只跑一次的 timer `leave-sail`；`clear` 清空（`none` 同義），不給字是看 |
| `leave_sail` | 那個 timer（下班前 5 分鐘） | 每個港口出港一次，經 attention 告訴使用者 |
| `leave_ask` | 執事身上每 30 分鐘的 timer `leave-ask`（人掛一次） | 今天沒說下班時間就問一次 |

掛 hook 的那一行（對跑著的使用者那一隻發請求）：

```sh
aos req $U agent hook new_mail add --name mail_copy -- $AOS_HOME/lib/agent/butler/mail_copy $U/kernel/procs/butler butler-in
```

## 模組

- `butlerio.py`：共用的小東西：發一個 `aos req`、讀信箱（`mail ls --in -a -j`，看不算讀）、一行一筆的 JSON 檔、夾的鎖、一個根在不在這棵樹裡跑、長路徑印短。
- `mailcopy.py`：`mail_copy` 的本體。
- `butlerwrap.py`：`wrap(text, title_line=False, path=None)`，`mail_wrap` 與替使用者寄答案信的程式共用。
- `mailtranslate.py`：`mail_translate` 的本體；`translatecheck.py`：不問模型檢查一份譯文。
- `butlerleave.py`：`leave_set`、`leave_sail`、`leave_ask` 三支的本體。
- `confirm.txt`：那段固定的字：頭、單獨一行 `---`、尾。英文（收信的是 agent）。
- `butler-words.json`：程式寫給使用者看的中文字樣（譯本檔第一行、「只譯了開頭」那一行、下班前出港的幾句）；程式裡不寫死。

## mail_copy 的規則

- 用 `mail ls -j` 拿全文，不用 `show --keep`：原信一封不少、沒人改、仍是沒讀過。
- 紀錄在 `<使用者>/agent/mail_copy/copies.jsonl`，處理過的每一封一行：

```json
{"at": "…Z", "orig": 7, "copy": 8, "from": "<原寄件人>", "status": "NEEDS-USER", "why": null}
```

- `orig` 是原信在使用者信箱的號碼；`copy` 是抄本那一封在使用者信箱寄出的號碼（信上的 `id`）。執事用「回這份抄本」的方式寄條子，條子的 `re` 就是 `copy`；從這一行對回 `orig`。
- `copy` 是 `null` 的沒抄，`why` 寫原因：`preexisting`（第一次跑之前就在信箱裡的）、`butler`（執事自己寄的）、`own`（使用者自己寄給自己的）、`skip`（寄件人在略過名單上）、`rate`（同一個寄件人一小時內已抄滿那個數，預設 10）。
- 略過名單是 `<使用者>/agent/mail_copy/skip.json`，`{"from": ["<根>", …]}`，寄件人的路徑正規化後在上面的那封不抄、記一行 `skip`，算處理過，名單後來改了也不補抄；檔不在、讀不了、格式不對都當沒有名單（全抄）。寫它的是 Telegram 橋 `tool/tg`：使用者在 Telegram 上跟那隻 agent 接通專線時寫上、`/over` 時拿掉（那段時間它的信直接到使用者手機，不必再給執事看）。
- 每次跑都看信箱裡還沒記過的每一封，不只看這次事件報的：整棵重起再報一次的不會重抄；上次沒寄成的（沒記）這次補。整段在 `lock` 這個檔的鎖裡做，幾封同時到也不會重抄、漏抄。
- 抄本：`mail send --to <執事> --status <原信的狀態> -j`，標題 `#<原信號碼> <狀態> <原標題>`，內文照抄，topic 是給的那個字，原寄件人、時間、原 topic 放 `orig` 這個鍵；不帶 `reply_to`（帶了條子會回到原寄件人那裡）。
- 寄件人不是執事、topic 卻寫 `butler` 的（冒充條子）照抄，讓執事標出來。
- 當 hook 跑時一律退 0；沒寄成的印一行英文。

## mail_translate 的規則

- 只收一個整數。其餘都是程式讀的：內文與原寄件人取自抄本（`orig` 是 `mail_copy` 寫的），不取執事說的。
- 翻譯員在哪：`<執事>/translate.json` 的 `"translator"`，沒有就是執事旁邊那一隻 `<使用者>/kernel/procs/translator`。同一個檔還可以給 `"max_chars"`（預設 6000）、`"timeout"`（一次問幾秒，預設 120）、`"model"`（只是記進帳的名字）。
- 不叫模型的：那一封不是使用者那個節點寄來的抄本；原寄件人不是這棵樹裡跑著的；已經是中文（算法是 `attention_lang.is_zh`，六成）；翻過了（印上次存的）。
- 超過 `max_chars`：只送標題與開頭一段，回的第一行寫明。
- 問法：對翻譯員 `agent ask --queue -t <秒>`，原文夾在兩行固定的記號中間。它收了沒答（退 3）就把那一輪 `ctl cancel` 掉，不讓它跟著下一封一起送。
- 檢查譯文（`translatecheck.py`）：中文佔六成以上；原文裡反引號的、路徑、數字，譯文裡原樣找得到。不過就再問一次，再不過算失敗。
- 存 `<執事>/translated/<原信號碼>.md`，第一行是 `butler-words.json` 的那一句；帳在同一夾的 `ledger.jsonl`，每問一次一行（失敗也記）：

```json
{"at": "…Z", "orig": 7, "copy": 3, "from": "<原寄件人>", "chars_in": 131, "chars_out": 70, "sec": 2.1, "model": null, "ok": true, "tokens": null}
```

- `tokens` 取翻譯員 `eca/usage.jsonl` 裡這次呼叫起訖之間、`kind` 是 `round` 的那一行的 usage；沒有或不只一行就是 `null`。
- 退 0：第一行說做了什麼，後面是譯文。退 1：第一行說為什麼沒翻（執事照提示寫「〔未譯〕」的條子）。

## 下班前出港

`leave_set`、`leave_sail`、`leave_ask` 的檔、設定、規則與掛 timer 的那一行在 [leave.md](leave.md)。

## 這夾自己的做法

- 「這棵樹裡跑著的」：路徑在 `<樹的根>/kernel/procs/` 底下，而且它的 `state` 檔第一行是 `running`。樹的根是路徑裡第一個 `/kernel/procs/` 之前那一段。
- `mail_wrap` 不靠 `aospath`（只用同夾的 `butlerwrap.py`），所以殼裡單獨叫它也行。已經帶著頭尾的內文不會再包一層。
- `confirm.txt` 第三行超過 200 字元：那是照抄的固定文字，不是程式。
- 執事讀抄本要用 `mail_show` 加 `keep`（提示裡寫了）：抄本得留在它的信箱，才能用 `re` 回、才能翻。讀過的抄本因此會一直留在執事的信箱，要有人定期清。

## 怎麼試

暫存樹（不碰活樹、不叫模型）：使用者、寄件人、頂替執事的一隻都用 `src/human`，翻譯員用一支假的 llm 頂替。12-17 試過的在 `~/aos/scratch/butler-attn-1217/butler/` 的 `t1.sh`～`t10.sh`。
