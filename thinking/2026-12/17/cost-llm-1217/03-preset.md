這份是第 9 條「llm preset」的做法：preset 現在是什麼、第一批配哪幾個、寫一串模型那一塊要補的程式、放哪。

# 03 llm preset（第 9 條）

← [入口](README.md)｜上一份 [02-不同的llm](02-不同的llm.md)｜下一份 [04-特殊成本](04-特殊成本.md)

依據：使用者 12-16 晚「還有弄一些llm preset。」；12-16 裁定「preset 可以寫一串模型，照順序用第一個沒超過上限的；kernel 不自己挑」（[cost-kernel-1216/04](../../16/cost-kernel-1216/04-裁定與落點.md)）。

## preset 現在是什麼

規範（`llm/kernel/main.md`）：preset 是在一個登記過的模型上再套參數，一組預先配好的東西。叫法是 `L llm call <preset>`，後面再給的旗標蓋過 preset 的。`L llm presets` 一行一個：名字、模型、旗標。

程式：有。名單檔裡一項 `{"name", "model", "args"}`。現在活樹上一個 preset 都沒有，因為沒有 L。

所以「弄一些 preset」分兩塊：

- **甲塊，配一批出來用**：不用改程式，跟 [02](02-不同的llm.md) 的第 1 步一起寫進名單；上活樹跟著 `ext add llm` 那一步。
- **乙塊，寫一串模型**：規範昨天寫了（`llm/kernel/impl.md`），程式沒有，要補。它要有上限表才有意思，跟第 7 條的第一隻 kernel 是同一批程式（[05](05-特殊kernel.md)）。

## 甲塊：第一批配哪幾個

preset 的名字說「拿來做什麼」。用的人只要知道自己在做哪一種事，不用知道後面是哪個模型、開多強。

| preset | 拿來做什麼 | 模型與旗標（實打後定） |
|---|---|---|
| `chore` | 蒐集、照表改名、套格式這種不用判斷的 | `luna` |
| `work` | 一般的事 | `sol --effort high` |
| `review` | 找另一家廠牌的看一遍 | `astra --effort high` |
| `see` | 要看圖的 | `astra` |

四個名字 12-17 裁了（第 5 題甲）。對照你定過的分工：蒐集與雜活給 fsm gpt、寫程式一律 Claude（`common/user.md` 11-23 那格），所以這裡沒有「寫程式」「規劃」的 preset，那兩種不走 fsm。

現在 sol、sol2、eli5-sol 用的 `chatgpt-gpt-6.1-sol-high` 就是 `work`。

加新的 preset 的規矩：先有一件真的在做的事要用，再加；一個 preset 一句英文說明。不先配一整排沒人用的。

## preset 要不要有一句說明

模型有（`llm models` 的最後一欄），preset 沒有。人或 agent 要挑 preset 時，只看得到名字、模型、旗標，看不到「拿來做什麼」。

12-17 裁了加（第 6 題甲）：名單檔的 preset 一項多一個 `"about"`，`llm presets` 多印第四欄。這要改規範主線的一句（`llm/kernel/main.md`「llm presets」）與兩棵樹，程式一起改，排第二段。名單現在就可以先寫上那一句。

## 乙塊：寫一串模型

規範已經寫好的樣子（照抄 `llm/kernel/impl.md`，不是新設計）：

- preset 可以寫好幾個模型，有順序。用第一個沒被上限擋住的。全部被擋住，這次呼叫就被擋下（返回碼 5）。
- L 不自己挑。`--model` 指名的不換。只寫一個模型的 preset 不換。
- 回覆多帶 `"model"`：實際用的是哪一個。
- `llm presets` 裡模型用 `,` 接起來。串裡每個模型都要收這個 preset 的旗標，有一個不收就不登記。

例：`work` 寫成 `sol,luna`，再給 `sol` 一條「一天最多 N 次」的上限。sol 今天用完了，`work` 自己落到 luna，叫的人那一行不用改，回覆裡看得到這次是 luna。

要補的程式（在 `lib/llm/kernel/`，排在轉正之後）：

| 檔 | 補什麼 |
|---|---|
| `llmkconf.py` | preset 的 `"model"` 收一個名字或一串；登記時逐個檢查旗標；`presets_text` 用 `,` 接 |
| `llm-kernel` | 判斷的那一步：照順序找第一個沒被擋的；回覆加 `"model"`；`before_call` 的 hook 拿到的是挑好的那個 |
| 新的一個模組 | 上限表（見 [05](05-特殊kernel.md) 第一隻） |

名單檔裡「一串」怎麼寫，規範沒定（它只定了印出來用 `,`）。`"model"` 可以是字串或字串的陣列（第 12 題：照原本寫的，名字交另一隻審）。

## 放哪

名單（模型加 preset）是一個夾。兩台的 proxy 一樣，所以兩台共用一份。12-17 裁了放 repo 的範例夾 `proto9/example/llm-local/`（第 2 題甲）：這份名單本身就是「一些 llm preset」的成品，別人照著改網址與真名就能用。

活樹上真的那一份名單由 `llm-proxy` 放在它自己的 repo `~/repo/llm_proxy`，可以從這個範例抄起（[12](12-裁決二.md)）。這個夾仍然可以自己起成一隻 L（暫存樹實打、別人拿去用都是這樣）。

出廠的 `$AOS_HOME/src/llm` 不動：真名與網址每台不同，照 `base/home` 的規矩不放進 `$AOS_HOME`；你也說過往 `$AOS_HOME` 加東西要先確認。

## 不做的

- 不做 agent 這邊的短寫法（例如 `agent llm use work`）：`agent llm set` 那一行長，但只在換的時候打一次，原始碼夾裡寫好就不用再打。要做的話是 agent 規範的新指令，等真的嫌煩再提。
- 不讓 L 自己看情況挑模型：你裁過了。
- 不做「依內容長短自動換 preset」這一類：那是叫的人的事。
