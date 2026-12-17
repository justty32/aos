這份講指南對各種 agent 的差別：eca-claude、其他 CLI 的 eca、fsm、wca、human 各拿到哪一份、第一步怎麼查、各自要多知道什麼。

# 06 各種 agent

← [入口](README.md)

## 差別只有一個：有沒有殼

有殼的能打 `aos`，三步都走得到：`help` → `doc/agent.md` → `iface/`。沒有殼的只有讀檔工具，只能走後面兩步，而且發不了請求。所以通用那份分兩個版本（草稿在 [02](02-系統提示草稿.md)），其餘的差別都只是「多的那一段」。

| 種類 | 殼 | 系統提示 | 第一步怎麼查 |
|---|---|---|---|
| eca-claude | 有（CLI 的 Bash），另有 MCP 上的十支工具 | 通用（有殼）＋eca-claude 那段 | `aos help` |
| 其他 CLI 的 eca（codex、agy） | 有 | 通用（有殼）＋那個 CLI 自己的一段 | `aos help` |
| fsm（sol 這種，模型直接接） | 沒有 | 通用（沒有殼）＋它的工作說明 | `read_file $AOS_HOME/iface/readme.md` |
| wca（腦在網頁聊天） | 沒有 | 通用（沒有殼），越短越好 | 同上 |
| human | — | 不動 | — |

## eca-claude

- 系統提示是接在 Claude Code 自己的提示後面的，CLI 另外還會讀工作夾的 `CLAUDE.md`。所以公司規矩、授權那些不進系統提示，照 12-14 定的跟著工作夾走。
- 它最容易搞混的是「這件事是 CLI 做還是 aos 做」：壓縮、記憶、skills、hook 兩邊都有。規範有一張表講清楚（`agent/eca/claude/main.md` 的「The duty table」）。多的那段加一句指過去。
- 它的壓縮是 CLI 自己的，看 `agent/eca/claude/compact.md`，不是 `agent/compact/`。地圖那一列兩個都寫。
- 畫面那一級（`eca`）有幾個字要在叫的人這邊跑（`open -a`）。`aos help X eca` 會把兩邊分開列，指南不用另外教。
- 重起會打斷畫面裡的對話。所以它的系統提示最難換，這一份要最穩。

## 其他 CLI 的 eca

跟 eca-claude 一樣走有殼那份。沒有 `claude` 那一級，所以不加指到 `agent/eca/claude/` 的那句。多的那段只留現在的兩句（你是 eca、畫面裡 aos 放進來的話是正常工作）。這兩句對每一種 CLI 都成立，可以抽成一份 `eca-system.md` 共用，eca-claude 再加自己那一句。

## fsm

- 原始碼夾在別的 repo（`aos-comp-wsl/fsm-sol`），系統提示是自己寫的五句。現在裡面沒有通用那份，也沒有指路。
- 它只能讀檔，所以指南對它就是「規範在哪、怎麼照表往下走、`json_ls` 與 `json_get` 怎麼照標題取一條」。
- 它發不了請求：自己的 timer、hook、壓縮都是起它的那一方替它掛的（sol 的 `compact_auto` 就是派它的窗口掛的）。這不用教它怎麼設，但值得讓它知道一件事：對話舊的部分可能被換成一段摘要。這一句放在它自己的工作說明裡，由掛的人決定要不要寫。
- 模型不是 Claude（sol 是 gpt 系）。句子用最直的祈使句，一句一件事；草稿已經照這樣寫。

## wca

- 系統提示是整段貼進網頁的，換對話時整段重貼（規範 `agent/wca/main-session.md` 的「Paste everything」）。工具的描述也是貼的。（12-17 更正：這裡原本寫「字數直接變成每次的花費」，不準。系統提示與工具的說明一段對話只貼一次，之後每句只送新的；真正貴的是送幾次，見 [wca-1217](../../17/wca-1217/README.md)。）
- 它的對話太長時是強制壓縮或從前面切掉（`agent/wca/long.md`），不由它決定。
- 網頁那邊的模型有時自己能上網，但讀不到這台機器的檔。規範只能靠讀檔工具讀。

## human

`src/human` 的那一句沒有模型在讀，不動。人要查的話，同一張地圖也能用：`aos help` 與 `$AOS_HOME/doc/agent.md` 對人一樣成立。

## 三個環境變數對沒有殼的怎麼辦

沒有殼的模型看不到 `$AOS_HOME`、`$AOS_AGENT_SELF`、`$AOS_KERNEL` 的值。現在信件工具自己從環境讀 `AOS_AGENT_SELF`，所以寄信收信沒問題；缺的只有「讀檔時寫不出路徑」。這是待裁 3。

## 通用那份怎麼到別的 repo 的原始碼夾

安裝只會替 `$AOS_HOME/src/` 裡的原始碼夾接好系統提示。fsm-sol、wca-maigpt 這種放在外面的，要自己抄。現在沒有一個固定的地方可以抄。這是待裁 4。
