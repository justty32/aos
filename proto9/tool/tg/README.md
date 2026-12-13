tg：董事長的 Telegram 機器人接在他的信箱（董事長信箱那隻 agent）上——寄到那個信箱的信跳到他的 Telegram，他在 Telegram 按的、回的變成那個信箱寄出的信。

# proto9/tool/tg

← [proto9/tool](../README.md)｜信的規範：[mail](../../spec/aos/mail.md)

12-13 第 529～531 段起的；同日使用者定位（線 main-tg-1213）：「我在手機上可以用claude應用程式直接跟你聊天對話，並且功能更全…telegram更像是那些非eca，或是沒開畫面的eca所使用的東西。」所以它接在董事長信箱上，給沒有畫面可以問他的 agent 用：寄信到董事長信箱就好，不用知道 Telegram。只用 Python 標準庫。

## 指令

全部可以帶 `--env 檔`（預設 `~/aos9/persist/company/user-contact.env`）與 `--state 夾`（預設 `~/aos9/persist/company/tg`）。

| 指令 | 做什麼 |
|---|---|
| `tg serve` | 常駐，下面兩件一起做（一支行程） |
| `tg inbox [--box 根] [--every S] [--once] [--all]` | 每 S 秒（預設 20）`aos req 根 agent mail ls -a -j` 看董事長信箱，收到的、還沒轉過的信發到他的 Telegram：粗體 `〔status〕 標題`、寄件人短名（mail 第 9 條的短名，像 `main/repo-aos/main`，有 topic 加 `[topic]`）、內文；超過一千字截短並註明全文幾字。信裡有 `"decide": ["甲", "乙", …]`（字串，最多 8 個）就變成按鈕。只 `ls`，不 `show`、不刪、不改 seen。轉過的號碼記在 `forwarded.json`；第一次跑把已經在的信當成轉過（`--all` 才補發） |
| `tg poll [--to 根] [--from 根] [--once]` | 收他按的按鈕與打的字。對 inbox 轉來的那則（按鈕，或用 Telegram 的「回覆」）→ 從 `--from` 寄給那封信的寄件人：`mail send --re n --status DONE`；那封已不在信箱（`--re` 被拒）就改 `--to` 它的 reply_to／from，內文第一行「回你的信：〈原標題〉」。其他（`tg send` 發的、沒回覆對象的打字）→ 寄給 `--to`，REQUEST、topic `tg` |
| `tg send [--title T] [--opt 選項 …] [--key K] [--long]` | stdin 的字直接發給他，可帶按鈕；一千字上限 |
| `tg setup` ／ `tg me` | 第一次接上聊天（等他按 Start）／看機器人是誰（驗權杖） |

保留的行為：一千字上限；打勾的按鈕再按不重寄；只聽 `AOS_TG_CHAT` 那個聊天；轉成信失敗會在 Telegram 告訴他。

## env 檔的變數

`AOS_TG_TOKEN`、`AOS_TG_CHAT`、`AOS_TG_FROM`（董事長信箱的根，inbox 看的、回信從這寄）、`AOS_TG_TO`（沒有回覆對象的打字寄給誰）。檔要 0600、不進 git；權杖不印、不記 log、不進錯誤訊息。

## 常駐

```
nohup ~/repo/aos/proto9/tool/tg/tg serve >> ~/aos9/persist/company/tg/serve.out 2>&1 &
```

要 PATH 上有 `aos`（`~/aos9/home/bin`）。state 檔都寫暫名再 rename，`poll` 與 `inbox` 分開跑兩支也可以（不要同時跑兩支 `poll`：會搶同一個 offset）。

## 界線

- 從 Telegram 來的答覆是**程式轉的信**，不是他在畫面上打的字；信的內文都標明「經 tg 工具轉成信」。寄件人是董事長信箱，信本身不驗 from（mail 第 10 條），收到的人照 AGENTS.md 鐵律 2 判斷要不要當授權。
- inbox 只看收到的信；信讀走（`show`）或刪掉後，回那則就走 `--to` 的退路。
- `--re` 失敗而原因不是「那封不在」（例如可能已經送到、不確定）時不重寄，只告訴他失敗，免得對方收到兩封。

## 測試

`proto9/tool/tg/test.sh [暫存夾]`：本機假 Telegram API（`TG_API_BASE` 指過去，只給測試用）與 PATH 上的假 `aos`，假權杖；不連網、不碰 `~/aos9`。最後一行 `TOTAL: N PASS, M FAIL`。
