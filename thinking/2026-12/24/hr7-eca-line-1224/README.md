hr7（B5 B6 B7 B15）：eca 的 llm 行可以帶 env 與你自己的設定檔，guard 的 block 裝不上就不起，單條規則可關，安靜多久與離開鍵可改。

# hr7-eca-line-1224

- 調查：[../hardrules-1224/findings-b.md](../hardrules-1224/findings-b.md) 的 B5 B6 B7 B15；任務書在 `~/aos/scratch/hardrules-build-1224/brief.md`。
- 依據：他的原話（選項框「乙 十條照順序全做」；「以後都不要寫死，就用預設」）。

## 做了什麼

1. **env**：`eca-llm <cli> --env NAME=VALUE`，可以多次，每種 CLI 都行，螢幕裡外都到。aos 自己設的名字、決定載入什麼程式的名字（`PATH`、`LD_*` 等）不收，訊息不帶值。`X agent llm` 印出來的值是 `***`。以前只能把 `env` 包在前面，那樣螢幕就沒了。
2. **設定檔**：`--merge-settings F`（只有 Claude Code）：你的檔墊在 aos 的下面，鍵相同時 aos 的贏，兩邊的 hook 都跑。原本自己寫 `--settings` 的行，行為不變。
3. **guard**：`block` 遇到 codex、pi、agy（aos 不認得它們的 hook）就不起，講清楚為什麼、怎麼辦；`log` 每次起都寫一行警告。`X/eca/guard/conf.json` 的 `"rules": {"no-bare-ls": false}` 關掉單條。
4. **安靜多久**：`X/eca/conf.json` 的 `{"quiet_s": 1800}`，`null` 是永不；改了馬上算。
5. **離開鍵**：你自己 shell 的 `AOS_ECA_LEAVE_KEY=C-a`，只有你這邊讀，agent 改不了。

規範：`proto9/spec/agent/eca/impl/line.md`（新）、`guard.md`、`yield.md`、`screen-relay.md`、`claude/main.md`。

## 真 CLI 試出來的事

Claude Code 2.1.358（haiku）：`--settings` 的檔只要有一個它認得的鍵型別不對（`"model": 5`、`"cleanupPeriodDays": "x"`、hook 的 `timeout` 是 -1），**整個檔不算，一句話都不說，照樣正常跑**，aos 的 hook 與 guard 全沒了。所以合併前 aos 先查型別；`block` 時，aos 不認得的鍵一律不收。不認得的鍵、不認得的 hook 事件、寫壞的權限規則則無害。

暫存樹上用 haiku 試過：block 加 `--merge-settings` 時兩邊的 hook 都跑、guard 擋下 `echo $(ls)`；關掉那條後同一句就過；`--env` 的值 CLI 的工具讀得到；`block` 加 `--env`、型別不對的檔、codex 都不起並講明原因。真 CLI 的畫面只試到「信不信任這個夾」那一問，畫面裡的 env 是用假 CLI 驗的。

## 冷審

一位沒看過的 agent 審出 16 點，修了 14 點（都在上面兩個提交裡）：型別不對的設定檔讓 guard 無聲消失、舊版 agent 先停掉輪才拒絕離開鍵、設定檔寫成夾會漏 fd、CLI 旗標裡的 `--env` 沒遮、讀 mode 的空窗等。剩兩點在「沒做」。

修完後第二位再審，又找到 7 點。修法寫好時硬碟出錯、測試全停，先放成 [review2.patch](review2.patch)，`impl/main.md` 的幾句放成 [main-md.patch](main-md.patch)；當天 Duet 把兩份都套進程式、補測試並跑過，不要再套一次（跟補丁不同的地方寫在提交訊息裡）。7 點現在是：

- `--merge-settings` 的檔裡，hook 物件的其他鍵（`async`、`once`、`statusMessage` 等）aos 不認得：`block` 不起並點名，其他模式照跑、警告一行。
- 很大的 `cleanupPeriodDays` 不收；很大的 `timeout` 不收，不再是內部錯誤（兩樣都到 2^53 − 1 為止）。
- `permissions.defaultMode` 寫 aos 不認得的名字（如 `auto`）：同第一點，不再一律拒絕。
- llm 行寫壞時（`--env` 連寫兩次、`--env 名字 值`、`--eca-kernel` 後面漏了值），`--env` 的值不再露在 `agent llm`、`peek status` 和拒絕的訊息裡。
- 複製出來的 agent 第一輪還在跑時，直接 `eca open` 說的是「有一輪在跑」。
- 關在上限裡的畫面，`DBUS_SESSION_BUS_ADDRESS` 結尾是 `;` 時，後開的窗格也拿到完整的值。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪看、在哪改 |
|---|---|---|---|
| 旗標名 `--env` | 跟 `kernel exec --env` 同名 | 他 | `ecaopts.py` |
| 旗標名 `--merge-settings` | 新名字；別的叫法：`--with-settings`、`--add-settings`、`--user-settings` | 他 | `ecaopts.py` |
| `X/eca/conf.json` 的 `quiet_s` | 沒有就 600 秒 | 開 eca 的人 | `ecaquiet.py`；別的叫法：`yield_quiet_s`、`hold_quiet_s` |
| `AOS_ECA_LEAVE_KEY` | 沒設就 `C-]` | 每個人自己的 shell | `ecatty.py`；別的叫法：`AOS_LEAVE_KEY`、`AOS_ECA_DETACH_KEY` |
| 離開鍵只換第一鍵，`d` 不變 | 是 | 改程式 | `ecatty.py` |
| `block` 加 `--env` 就不起 | 是：env 可能改掉 CLI 怎麼跑 | mode 改 `log`，或 env 給整個 proc（`kernel exec --env`） | `ecaguardstart.py` |
| `conf.json` 寫錯 | 規則全開、用預設，log 記一筆 | 開 eca 的人 | `ecaguardrules.py`、`ecaquiet.py` |
| `agent llm` 遮住 env 的值 | `***`；重設整行時要再給一次值 | 改程式 | `ecaopts.py` 的 `shown` |

## 沒做

- `log` 模式下 `--env` 可能關掉 hook（例如 `CLAUDE_CODE_SIMPLE`）：不另外警告。
- 複製 agent（`aos-fork`）不帶 `X/eca/conf.json`：那個檔別條線正在改。
- 額度、槽、eca-kernel 怎麼算、attention 上限：沒碰（等他）。
