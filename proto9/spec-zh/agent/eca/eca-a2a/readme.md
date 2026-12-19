這份是 eca 的擴充 eca-a2a 的規範：eca 的畫面開著時，llm 那條路的話改投進開著的畫面，由畫面裡的 CLI 答。

# eca-a2a：擴充 eca-a2a

← [eca](../readme.md)

eca-a2a 只當 eca 的擴充存在。帶了它的 eca，畫面開著時不直接擋掉 llm 那條路：先把這一輪的話投進畫面裡 CLI 的收件口，投到了就等 CLI 答完，拿那一輪的回答回去；投不進去才照 eca 擋掉。

這份只寫 eca 用它做的事；收件口在哪、話的格式、哪幾種 CLI 有收件口，是實作。

要讓 eca 的畫面開著時照樣接話的人要讀。

## 由來

畫面開著時，llm 那條路不能另起 CLI，否則同一個對話上會有兩個同時做事。eca-a2a 讓話直接進開著的畫面：人看著畫面，agent 的話照樣有人答。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 當擴充（誰能帶、帶上與拿掉、東西在哪、停與再起）、投進畫面、回答、投不進去、開關 |
| 支線 | [events.md](events.md) | 事件檔：`X/eca/a2a/events.jsonl` 的四種行與上限 |
| 支線 | [interrupt.md](interrupt.md) | 停下那一輪：投進畫面的一輪被取消或逾時時送一個 Escape；人在它那一輪按的 Escape 像 `ctl cancel` 一樣丟掉這一輪 |
| 實作 | [impl.md](impl.md) | 規範不要求：哪些 CLI 有收件口、投給 Claude Code 的話怎麼包、「投到了」的 T 預設多久、開關怎麼關、那一輪怎麼停 |

會跑的：沒有。實作在夾外，是 `proto9/lib/agent/eca/eca-a2a` 的 `ecaa2a.py`、`ecaa2arun.py`、`ecaa2aesc.py`、`eca-a2a-hook`。
