tg：使用者的 Telegram 機器人當成他跟 aos 之間的一條線——平常接管家，接通專線時直接接某一隻 agent，`/over` 回到管家。

# proto9/tool/tg

← [proto9/tool](../README.md)｜上樹步驟、管家的原始碼夾、怎麼退：[setup.md](setup.md)｜抄信給管家：[lib/agent/butler](../../lib/agent/butler/README.md)

12-19 線 tg-line-1219 照使用者的話重做（12-14 刪掉的舊版不同）：「我會跟管家說：幫我接通這個opus fsm，那接下來telegram內就是我和opus fsm的一對一，直到我說over，纔回到管家那邊。」只用 Python 標準庫。裝進 `$AOS_HOME/lib/tg/`，指令是 `bin/aos-tg`；`fake/` 不裝，`tg-up`、`butler-src`、`butler-system.md` 也不裝，從 repo 跑。

## 指令

前面都可以帶 `--env 檔`（預設 `~/.config/aos/tg.env`）與 `--state 夾`（預設 `<AOS_TG_FROM>/tg`）。

| 指令 | 做什麼 |
|---|---|
| `tg serve [--every S] [--once]` | 常駐一支：每 S 秒（預設 5）看信箱轉到 Telegram，中間長輪詢收字 |
| `tg inbox [--every S] [--once]`／`tg poll [--once]` | 只做上面的一半（線路的公告由 inbox 那半做） |
| `tg send [--title T] [--long]` | stdin 的字（T 當第一行）發出；超過一千字要 `--long`（4096 照守） |
| `tg setup [--wait S]` | 等（預設 300 秒）有人按 Start，把聊天號碼寫進 env 檔 `AOS_TG_CHAT=`；已有就拒絕 |
| `tg me` | 問機器人是誰（驗權杖），不印權杖 |
| `tg line [--state D] [--user ROOT]` | 印現在的線：`butler`，或 `短名<TAB>根<TAB>since …<TAB>by …` |
| `tg line names [--state D] [--user ROOT]` | 可以接的 agent，一行一個 `短名<TAB>根` |
| `tg line connect NAME [--by user\|butler] [--state D] [--user ROOT]` | 接通；退 0 `connected: 短名 (根)`；退 1 `no agent named …`、`several agents match …`、`not running: …`；退 2 用法錯 |
| `tg line over [--state D]` | 回到管家：`back to the butler` 或 `already on the default line` |

`tg line` 不要 env 檔、權杖、網路，只讀樹裡的檔（管家的工具 `line_connect` 叫它）。`--user` 不給時，state 夾叫 `tg` 就取它的上一層。旗標放在 `connect NAME` 前後都行。

## env 檔

| 鍵 | 意思 |
|---|---|
| `AOS_TG_TOKEN` | 權杖：不印、不進 log、錯誤訊息、子行程、state 檔 |
| `AOS_TG_CHAT` | 唯一聽的聊天（`tg setup` 寫）；別的聊天來的只記一行「ignored」，不記內容 |
| `AOS_TG_FROM` | 使用者節點的根：看它的信箱，信從它寄出 |
| `AOS_TG_TO` | 管家的根（預設線）。沒設或它沒在跑＝沒有管家 |
| `AOS_TG_MNT` | `/list` 看的夾，預設 `~/aos/mnt` |
| `AOS_TG_WAIT` | 別人的信等管家看幾秒，過了才直接轉（預設 300） |
| `AOS_TG_HELD` | `notice`（預設）或 `quiet`：接通時擋下的信，每封給一行〔待看〕，或什麼都不給 |
| `TG_API_BASE` | 只給測試：換掉 `https://api.telegram.org` |

## state 夾

`line.json`（現在的線）、`announced.json`（公告過的線、說過它停了沒）、`offset`、`seen.json`（處理過的信號碼）、`held.json`（擋下的信，重起還在）、`sent.jsonl`（發出的每一則：message_id、信號、種類、寄件人、原信）、`log`、`serve.pid`。先寫暫名再 rename、0600；`log` 過 256 KB、`sent.jsonl` 過 512 KB 砍掉舊的一半。哪個檔壞了、形狀不對都當沒有；serve 自己出錯只記 log、同一種錯在 Telegram 說一次，不會停。同一個 state 夾已有 tg 在跑，serve 不起第二支。`tg-words.json` 與 `letter-head.txt` 開跑時讀一次。

接通時另寫 `<使用者>/agent/mail_copy/skip.json`（`{"from": ["接通那隻的根"]}`，那個夾在才寫），`/over` 刪掉：mail_copy 不再把那隻的信抄給管家。

## 信箱 → Telegram

只用 `mail ls`（`--in -n 200 -j`），不 show、不刪、不改 seen；第一次跑把已經在的信當成處理過。每一則開頭都標線路：

1. 管家寄來的：`【管家】標題…`；接通時擋下。它是條子而原信已經在專線上直接轉過（條子 `re` → `copies.jsonl` 的抄本 → `orig`），就丟掉（記 log）。
2. 接通那隻寄來的：`【opus】…`，馬上轉。
3. 使用者自己寄的：不管。
4. 別人寄的：等管家。沒有管家、`copies.jsonl` 說沒抄（`copy: null`，或 30 秒（`AOS_TG_WAIT` 更短就用它）還沒那一行）、或過了 `AOS_TG_WAIT` 抄本還沒讀（管家的 `mail ls --in --new -a -j` 還列著），才直接轉 `〔未經管家〕短名〔狀態〕`；管家讀過抄本就算處理了。接通時擋下。

擋下的信 `/over` 之後照順序送來；接通中換接另一隻照樣擋。一則最多一千字，超過截短並寫明全文幾字；標題自成第一行。純文字、關掉連結預覽。HTTP 400 三次就放棄（記 log）；網路錯下一輪再試。

## Telegram → 信

- 預設線：`aos req <使用者> agent mail send -j --to <管家> --status REQUEST --topic tg`，標題是第一行（最多 60 字），內文是他打的整段。沒有管家就不寄，回一句怎麼辦。
- 接通時：寄給那隻，內文前面加 `letter-head.txt`（英文：這是手機上打的、回信原樣到手機、繁中、短、危險的事再問一次），一行 `---`，再接他打的字。那隻沒在跑照寄（信等在它的信箱）並說一句；它停了也說一次。別處換了線（管家的工具），先公告再送他打的字。
- 用 Telegram 的「回覆」回某一則帶信的：回給那封信的寄件人（不管現在接誰）。專線的、`〔未經管家〕` 的、〔待看〕那一行：`--re <信號>`；管家的條子而原信查得到：`--re <原信號>`。回給正接通的那隻是 REQUEST 加頭，其他 DONE。信已不在就改 `--to` 寄件人，`re` 放 JSON 裡。回的是別的就當普通的字。
- 只收文字。沒變成信的字一定在 Telegram 說。
- 叫 `aos`：`$AOS_HOME/bin/aos`，沒有 `AOS_HOME` 就 PATH 上的；子行程拿掉 `AOS_HOME` 以外的 `AOS_*` 與 `CLAUDE_CODE_*`。
- offset 先寫再處理：處理到一半當掉的那則不會一直重來。

## 橋上的指令

程式自己處理，不寫信、不叫模型；`/over@機器人名` 也收。指令表是 `tgcmd.py` 的 `COMMANDS`，`/help` 照它印，加指令就是加一列。

| 指令 | 做什麼 |
|---|---|
| `/connect 名字` | 同 `tg line connect`；找不到、對到好幾個都把名字列出來 |
| `/over` | 回到管家，接著送擋下的信。只打 over 是普通的字 |
| `/who` | 現在接誰、何時、誰接的、可以接誰、擋了幾封 |
| `/list [路徑]` | `AOS_TG_MNT/路徑` 底下有什麼：一行一項，夾結尾 `/`，有 `state` 或 `@state` 檔的夾後面接它第一個字，連結印成 `名 -> 指向`（不走進去），`.` 開頭的不列，前 50 項之後「… 還有 N 項」。絕對路徑、`..`、連結（含 `@real`）、跑出 mnt 的都拒絕；只讀，碰 mnt 的全在限時 5 秒的執行緒裡 |
| `/help` | 列出上面這些 |
| `/start` | 不理 |
| 其他 `/字` | 不轉，回說明 |

中文字樣全在 `tg-words.json`，程式裡不寫中文；程式的輸出與 log 是英文。

## 這一版沒有的

舊版的按鈕、信裡的 `decide`、按鈕回呼、`send --opt`／`--key` 都沒有了（要再說）。

限制：管家讀過的抄本就算處理了，所以管家的模型在讀完、寫條子前掛掉，那封信永遠不會直接轉來。

## 怎麼試

```
proto9/tool/tg/fake/test.sh <空夾>        # 假 API、假 aos、檔案做的樹
proto9/tool/tg/fake/test-tree.sh <空夾>   # git archive HEAD 加改過的檔，install、開機，節點都是 src/human
```

兩支都起 `fake/fakeapi.py`（127.0.0.1、空的埠、造的權杖），每項檢查也餵錯一次看它變紅；只收自己記下的 pid。`test-tree.sh` 把這條線其他改過的檔（shell、line_connect、mailcopy.py、install）也蓋上去；夾要短（unix socket 路徑上限）。
