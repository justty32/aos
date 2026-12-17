這份寫讓一隻 agent 帶上 llm（`ext add llm`）要補什麼：現在卡在哪、規範新分支 `as-llm` 的提案、主線那幾句怎麼分、名單從哪讀的兩種做法、要補的程式與驗法、程式補好之前墊不墊、家機看不到的。

# 11 agent 帶上 llm 要補什麼

← [入口](README.md)｜上一份 [10-一個節點](10-一個節點.md)

你 12-17 定了 `llm-proxy` 本身是 agent 又是 llm kernel（[10](10-一個節點.md)）。所以帶的那一邊是 agent。agent 帶上別的領域是走過的路：帶上 kernel 就是這樣做的（`lib/agent/agentext.py` 的 `TOP`、`on_add`、`kernel_take_on`，帶了什麼會記在節點上）。kernel 那一側帶別的領域沒有人做過，這次不做。

## 現在卡在哪

| # | 卡在哪 | 出處 |
|---|---|---|
| 1 | 規範：別人帶得上的領域，要自己寫明被帶上時怎麼算；沒寫的不能當它帶得上。kernel 寫了（`as-kernel`），llm kernel 沒寫 | `base/ext/as.md` |
| 2 | agent 的 `ext` 只認 kernel、eca、wca；`ext add llm` 現在回 1 | `lib/agent/agentext.py` 的 `TOP` |
| 3 | `llm-kernel` 只能自己當一隻 proc：它要佔整個節點的 `.sock` | `lib/llm/kernel/llm-kernel` |
| 4 | 名單從原始碼夾讀；出廠的 `src/eca-claude` 不能放真名 | `llm/kernel/impl.md`、`base/home` |

## 規範：新分支 `llm/kernel/as-llm.md`

`base/ext/as.md` 要每個加得上的領域答四件事。提案：

| 要答的 | 提案 |
|---|---|
| 誰帶得動 | agent（X 那一層，跟 kernel、eca 並排）。程式做到哪，規範就寫到哪；不寫成「哪一層都可以」 |
| 加與拿掉 | `X ext add llm` 馬上有，不用重起。`X ext rm llm` 照「llm kernel 停的時候」：在送的等回完，排著的回 1；`X/llm/` 留著。改名單就是拿掉再加回來，agent 自己的對話不受影響 |
| 放哪、哪裡收請求 | `X llm …` 與 `X/llm/.sock`，跟自己一隻時一樣；檔都在 `X/llm/` |
| 停了再起 | X 記著自己帶 llm，再起照舊帶上。停的時候先停 llm 這一塊，再做 agent 本來的收尾；起的時候 llm 這一塊先能答，才送 `started` |

**主線那幾句怎麼分。** `llm/kernel/main.md` 寫「L 是一隻 proc」：L 自己收請求，`state`、log、`ctl stop` 照 proc 的規矩。被帶上之後這三樣是 agent 的，不是 llm 這一塊的。`as-llm` 要寫明：

- `X state`、`X ctl stop` 歸 agent；停 agent，llm 跟著停。
- `llm status` 與 `X/llm/status` 照舊歸 llm，跟 agent 忙不忙（`agent status`）是兩回事。
- log 只有一份，llm 寫的行以 `llm:` 開頭（agent 帶 kernel 時也是這樣，`proc/kernel/log.md`）。
- main 那一節要不要補半句指過來，寫的時候定。

## 名單從哪讀（新待裁第 2 題；12-17 裁了甲）

**裁了甲，再加你說的**：名單放在節點自己做事的地方（`~/repo/llm_proxy`），節點的夾放一個連結指過去；通則是節點自己找地方讀，放原始碼夾也可以。規範那一句的提案、為什麼用連結在 [12](12-裁決二.md)。下面是當初的並排。

規範 `llm/kernel/impl.md`「Model list」現在寫：名單在原始碼夾的 `llm/conf.json`，起來時讀一次。

| 看什麼 | 甲 讀節點自己的 `X/llm/conf.json` | 乙 節點用自己的原始碼夾，名單照舊在原始碼夾 |
|---|---|---|
| 規範那一句 | **要改**：被帶上時讀 X 的。`as-kernel` 的 `X/kernel/conf.json` 只放登記表的開關、不是名單，只能當「設定放節點自己的夾」的先例 | 不用改，補半句：「被帶上時，是帶它的那一隻的原始碼夾；每次 `ext add llm` 算一次起來，名單重讀」。這樣「起來時讀一次」才跟上面「改名單就是拿掉再加回來」對得上 |
| 節點從哪起 | 出廠的 `src/eca-claude`；換版自動跟上 | 自己一個夾（照 `src/eca-claude` 的樣子，多一個 `llm/conf.json`）。出廠的改了，這個夾要跟著對；執事的 `eca-butler` 也是這樣 |
| 名單檔在哪 | 活樹 `run` 底下放一個連結，指到 repo 的範例夾；刪節點時連結跟著沒了 | 那個夾裡放連結，指到 repo 的範例夾；不在 `run` 底下 |
| 多的名字 | 沒有 | 那個夾的名字與位置（候選 `~/repo/aos-comp-wsl/` 底下，跟著名字審查） |

當初推薦的是乙，你裁了甲。乙那格「原始碼夾」仍然是認的第二個位置。

## 程式（排在轉正之後）

- `lib/llm/kernel/`：把 L 拆成別的程式帶得動的一塊，不佔 X 的 `.sock`、不管行程自己的 `state`。自己當一隻的用法不變。
- `lib/agent/agentext.py`：`TOP` 多認 `llm`；接上去的那一段照 `agentextkern.py` 的樣子寫。
- [ext-register-1217](../ext-register-1217/README.md) 正在把 agent 的擴充改成自己登記；這一段排在它後面、照它的樣子寫成一個 plug。
- `lib/llm/kernel/llmkconf.py` 的 `load`：先讀 `X/llm/conf.json`，沒有才讀原始碼夾的（現在只讀原始碼夾）。
- 同一支：相對路徑要從連結指到的真檔那個夾算（先 `realpath`）；現在 `conf_dir` 取的是打開的路徑的夾，名單是連結時會算到 `X/llm/` 去。
- 沒估行數。

## 驗法（全在暫存樹，用 `fake-llm`）

1. 一隻 agent `ext add llm` 回 0；`ext ls` 列得出 llm；它自己的對話、信箱沒被動到。
2. `X llm models`、`X llm call` 跟自己一隻的 L 答得一樣；agent 正在一輪裡（忙）的時候照樣答。
3. `X agent llm`（它自己用哪個模型）與 `X llm`（它當 L）互不影響。
4. `ext rm llm`：在送的回完、排著的回 1、`X/llm/` 還在、agent 還在跑。再 `ext add llm`：讀到改過的名單，帳接著記。
5. 整棵停再起：X 還帶著 llm，不用再加一次。
6. 名單：`X/llm/conf.json` 是連結時讀得到、相對路徑從真的檔那個夾算；它不在時退回原始碼夾的；兩邊都沒有或壞了時 `ext add llm` 說得出原因。
7. 自己當一隻 proc 的 L：轉正那張 65 個呼叫的單子一行不差。
8. agent 那一半重來時 L 不受影響：帶著 llm 的那隻 eca 關畫面、開新對話、壓縮（compact）的當下，`X llm call` 照樣答，排著的請求一個不丟。[07](07-邊緣狀況.md) 第 17 件靠這一條。

## 程式補好之前墊不墊（新待裁第 3 題；12-17 裁了甲，不墊）

不墊：fsm 照現在直連，等 `ext add llm`；fsm 的行只改一次。代價是帳要等三樣做完才有：轉正剩下的批、after-promote-fixes、ext-register。

## 帶上之後它對 localhost:4000 做什麼

你 12-17 說清了（[13](13-節點與proxy的分工.md)）：fsm 把請求丟給這個節點，節點擋下，或翻成 OpenAI 格式交給 `localhost:4000`。

- 這就是名單裡 `"openai"` 那條路，程式已經有。
- 4000 沒開：那一次馬上回 1，說明有 `cannot reach its upstream`，帳記一行。L 的程式不替你起 proxy、不排著等、不重試。
- 起 proxy 是 agent 那一半的事（沒開時可以幫忙開，關與重起是你的）：不寫進 `as-llm`，寫進它的提示。
- 驗法多一條：名單指到一個沒人聽的埠，`X llm call` 回 1、說明看得出是連不上、帳有一行、節點沒有因此起任何行程。

## 家機：這裡看不到的

家機的活樹我看不到，三樣都當不知道：樹上有沒有 `llm-proxy`、有沒有已經在跑的 L、`~/aos/home/src/llm` 在不在。

- 出廠的 `src/llm` 只登記一個假模型，在不在都不影響：真的名單在 `llm_proxy` 那個 repo，通常兩台同一份；家機的 proxy 位址與模型名字一不一樣沒看過，起節點時對一次。
- 要是家機已經有人用別的名單夾起過一隻真的 L：到時候多一個做法，沿用那一隻。
- 開工前請窗口在家機看一眼 `~/aos/run/kernel/procs/` 再定。
