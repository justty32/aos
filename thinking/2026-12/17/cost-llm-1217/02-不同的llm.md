這份是第 8 條「用不同的 llm」的做法：活樹要有一隻真的 llm kernel（12-17 裁了：`llm-proxy` 這個節點本身是 agent 又是 L），fsm 都經過它，真名只寫一處；四步、名字怎麼取、做完看得到什麼。

# 02 用不同的 llm（第 8 條）

← [入口](README.md)｜上一份 [01-現況](01-現況.md)｜下一份 [03-preset](03-preset.md)

依據：使用者 12-16 晚「然後還有使用不同的llm。」（記在 `wf/progress.json` 的 ideas-after-1216）。

## 結論

活樹要有一隻真的 llm kernel（下面叫 L），三隻 fsm 都改成經過它。proxy 上的真名只寫在 L 的名單一處。之後要換模型、加一家，只改那一個檔。

**12-17 你裁了：L 不另起一隻；`llm-proxy` 這個節點本身是 agent、管 `~/repo/llm_proxy`、同時是 L，底下的 alt 拿掉**（[09](09-裁決.md)、[10](10-一個節點.md)）。名單、preset、流水帳、排隊的程式都有；「agent 多帶一個 llm」這一塊還沒有，要先補規範與程式（[11](11-帶上llm.md)）。所以第 1 步的後半、第 3 步要等它。

## 為什麼走這條路

你 12-15 定過兩句：

- 第 715 段：「「模型名只寫在 llm kernel 一處」 <- 必須可以。我希望未來fsm那邊，可以指定要從哪個llm kernel，說他要使用"smart-and-can-see-image"模型。」
- 第 718 段：「exec那條路就是給真模型名，預期fsm自己知道該用哪個」

現在三隻 fsm 走的全是第二條（直連、寫真名）。第一條的程式與規範都有了，但活樹上沒有 L，所以沒人在走。今早換一次模型要改三隻、每隻一行一百多個字。

## 哪一種 agent 怎麼換模型

| 哪一種 | 現在 | 這份做完 |
|---|---|---|
| fsm（sol、sol2、eli5-sol、comp-wsl 的 fsm-sol） | 改每一隻的 llm 行，寫真名 | 行裡只寫 preset 或 L 的模型名；真名在 L |
| eca（Claude Code、agy） | `eca-llm claude --model …`，CLI 自己的旗標 | 不變，不經過 L |
| wca | `webchat-llm W --model … --effort …`，頁面上的名字 | 不變，不經過 L |

所以「用不同的 llm」這一條動的只有 fsm。

## 四步

**1. 寫名單、帶上 llm。** 範例名單寫在 `proto9/example/llm-local/` 的 `llm/conf.json`（第 2 題）；活樹上真的那一份由 `llm-proxy` 放在它自己的 repo（[12](12-裁決二.md)）。一個模型一項，例：

```
{"name": "sol", "about": "general work",
 "openai": {"url": "http://localhost:4000/v1/chat/completions", "model": "chatgpt-gpt-6.1-sol"},
 "flags": ["effort", "max_tokens"], "efforts": ["low", "medium", "high", "xhigh"], "timeout": 600}
```

名單現在就可以寫。節點 12-17 已經換成一隻 agent（[10](10-一個節點.md)）；等程式做好，再一個請求：

```
aos req ~/aos/run/root/kernel/procs/llm-proxy ext add llm
```

L 先讀節點夾裡的 `llm/conf.json`（一個連結，指到 `~/repo/llm_proxy` 裡的名單）。同時幾個在送（`"limit"`）先設成 fsm 的隻數。

**2. 每個模型實際打一遍，記成一張表。** 現在就可以做：在暫存樹用同一份名單起一隻 L，對真的 proxy 打，不碰活樹；proxy 要開著，做之前窗口先跟你說（[13](13-節點與proxy的分工.md)）。一列一個模型：純文字一輪、叫工具一輪、有沒有回用量、每一檔思考程度有沒有用、收不收圖、最久等了幾秒。只把真的有用的旗標登記進名單。六到十個模型、每個約五次呼叫。6.2、6.3 那三組要你先重起 proxy。表放名單那個夾的小 README，寫日期。

**3. 換 fsm 的 llm 行。** 帶上 llm 之後，窗口做，你在座的時候。L 的位址就是 `llm-proxy` 那個節點：

```
aos req <sol> agent llm set $AOS_HOME/bin/aos req /home/guanyu/aos/run/root/kernel/procs/llm-proxy llm call <preset> --from sol
```

同一次把那隻的上限也調開，不然 agent 自己的預設 300 秒會先掐斷（`lib/agent/agenttimeout.py` 的 `llm_default`；只在名單裡給模型 600 秒沒有用）：

```
aos req <sol> agent llm timeout 600
```

原始碼夾也寫一份 `agent/llm-timeout`（一行 `600`），之後從這個夾起的都帶。換完問一句、看 `L llm tokens` 多一行、`agent llm timeout` 印 600。行裡先直接寫 L 的絕對路徑；`$AOS_LLM_KERNEL` 要在起那隻 proc 時給，跑著的給不了（[07](07-邊緣狀況.md) 第 6 件）。comp-wsl 的 `fsm-sol` 那行直接改成這個樣子；要只改一次，就讓那一行等這一步（[06](06-先後與驗法.md)）。

**4. 家機照做一次。** 兩台的 proxy 是同一個 repo、同一個埠、都不用金鑰，名單同一份。家機要用 fsm 時照同一個樣子起一隻 `llm-proxy`，到時候要你說（[12](12-裁決二.md) 第 4 題）。

## 名字怎麼取

兩層各說一件事：

- **模型名字說是誰**：家族名，不帶版本。`sol` 現在指 6.1，6.2 打通了改名單一行，用的人不用動。
- **preset 名字說拿來做什麼**：見 [03](03-preset.md)。

第一批的模型名字（第 4 題裁了甲）：

| L 的名字 | 指到 proxy 的 | 給誰用 |
|---|---|---|
| `sol` | `chatgpt-gpt-6.1-sol`（6.2 打通後改） | 一般工作 |
| `astra` | `chatgpt-gpt-6-astra`（6.2、6.3 打通後改） | 外審、看圖 |
| `luna` | `chatgpt-gpt-6-luna` | 雜活 |
| `smart-good` | 同 `sol` | 出廠的 `src/fsm-text` 寫的就是它 |
| `smart-and-can-see-image` | 同 `astra` | 出廠的 `src/fsm-image` |

terra 不登記：`wf/workflows/common/user.md` 記著 11-14 定的「不走 codex、不用 terra」。

**跟昨天寫的一句建議不合，要你知道**：`llm/kernel/impl.md`「取名的建議」寫「不寫廠牌、型號、版本」。`sol`、`astra` 是型號。我的理由：能力名留給出廠的 fsm（換後面的模型時它們不用改）；家族名是給「這次就是要這一家」的時候用，例如找不同廠牌的來外審。那句是建議不是規則。第 4 題裁了甲，所以那句要補成「要指名哪一家時可以用家族名」。

## 做完看得到什麼

- `L llm models`：有哪些模型、各收不收圖。
- `L llm queue`：現在誰在送、誰在排。
- `L llm tokens`：今天每個模型、每個報的名字各幾次、in、out 多少。現在這個數字散在三隻身上，加不起來。
- 換模型：改名單一行，把 llm 拿掉再加回來（`ext rm llm`、`ext add llm`）；節點自己不用停，它的對話不受影響。
- 管 proxy 的那隻 agent 就是 L 自己，上面這幾樣它問自己就有（[10](10-一個節點.md)）。

第三樣就是第 7 條要的讀數。所以這一步是三條共用的第一步。

## 不做的

- 不替 eca、wca 多墊一層：它們的模型在 CLI 與頁面那一邊。
- 不寫新的直連程式：proxy 已經把五個來源轉成同一種格式，`"openai"` 那條路就夠。
- 生圖那支與 `smart-and-can-draw-image`：歸 `llm-iface-3`。
- 走 proxy 的 `claude-`、`anthropic-`、`openai-`、`deepseek-` 第一批不登記（第 7 題裁了甲），等上限表做好再開。
- 不在 root 另起一隻 `llm-kernel`（第 3 題）。
