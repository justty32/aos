這檔是線 gpt-image-1215 重排的第 4 分檔：fsm 那一側——agent 本體一份、三個出廠範本各寫什麼、「指定哪個 llm kernel」怎麼不寫死路徑（範本那行認 `$AOS_LLM_KERNEL`，值在起那一隻時用 `kernel exec --env` 給、記在那棵樹裡）、一行怎麼起、走路一時網址與真模型名誰給，與 agent・原始碼第4條改前改後的字（已收審查 07、08、09；只擬，沒動）。

← [入口](../06-重排-介面三版.md)｜事實底稿：[05 查實/01](../05-查實-llm-kernel/01-寫法與模型名一處.md)｜範本其餘內容沿用 [03-三個等級/03](../03-三個等級/03-三種範本與升降.md)

## 結論

- agent 本體一份。三種 fsm 的差別只在範本（原始碼夾）的兩個檔：`agent/llm`（一行）與 `agent/meta.json`（掛不掛擴充 `image`）。
- **出廠三個範本，都走 llm kernel、都只寫能力名**：`src/fsm-text`、`src/fsm-image`、`src/fsm-image-gen`。範本裡沒有真模型名、網址、llm kernel 的位置。
- **「哪個 llm kernel」是這棵樹的事，不是這個殼的事**：範本那行寫 `$AOS_LLM_KERNEL`，值在**起那一隻的那一行**用 `kernel exec --env AOS_LLM_KERNEL=<根>` 給，kernel 把它記在那棵樹自己的名單裡、重起照帶。這就是第 715 段的「fsm 那邊可以指定要從哪個 llm kernel」。**不寫進殼設定檔**（審查 09 第 10 條）：同一個殼起的測試小樹會跟著指到活樹的 llm kernel。
- 這是新機制、新加的讀檔點，跟 home-ref 無關、不等它。
- 走路一（exec）的不出廠範本：網址與真模型名每台不同（第 718 段：fsm 自己知道；安裝佈局第13條）。

## 三個出廠範本

| | `src/fsm-text` | `src/fsm-image` | `src/fsm-image-gen` |
|---|---|---|---|
| `--model` | `smart-good` | `smart-and-can-see-image` | `smart-and-can-draw-image` |
| `agent/meta.json` 的 `ext` | `goal`、`compact`、`tools-call`、`llm-self` | 左邊加 `image` | 同 `fsm-image` |

`agent/llm` 整行（三個只差最後一個字；第一個字裝的時候由 `install` 改寫成相對路徑，跟現在出廠的範本一樣）：

```
../../../bin/aos req $AOS_LLM_KERNEL llm call --model smart-good
```

三個能力名是出廠範本與每台 llm kernel 之間的約定，寫進 llm kernel 第1條（[03](03-llm-kernel那側.md)）。其餘（`.exec`、`system.md`、十支基本工具、`new_mail` 的 hook、不掛自動壓縮、由 `install` 的 `mkfsm` 生）照 03-三個等級/03。不帶 `--from`。

## 值放哪：照原則推

候選與事實：

| 放哪 | 作用範圍 | 現成嗎 | 取不取 |
|---|---|---|---|
| 殼設定檔 `export` | 這個殼起的**每一棵樹**（起樹的指令把殼的環境整份帶進去） | 現成 | **不取**：暫存區天天起測試小樹，會打到活樹的 llm kernel、排它的隊、記它的帳 |
| 樹的設定檔 | 一棵樹 | **沒有這種檔**（起樹的指令只吃殼的環境） | 不取：要新造 |
| `kernel exec --env`（kernel 第36條） | 那一隻，以及它起的東西（kernel 把自己的環境往下傳） | 現成；值記在那棵樹的名單、重起照帶 | **取** |

所以：起 fsm 的那一行明寫 `--env`。一整群要用同一隻時，把 `--env` 給在它們上面那個 kernel（起那個 kernel 時給一次，底下起的都帶）。

## 一行起一隻

```
aos req <kernel 的根> kernel exec --name f1 --cwd <工作夾> --env AOS_LLM_KERNEL=<llm kernel 的根> $AOS_HOME/src/fsm-text
```

前提與從零的四步、各種失敗印什麼：[07](07-從零五步與失敗表.md)。

## 變數沒給、給錯（審查 09 第 11 條）

| 情形 | 行為 |
|---|---|
| 那一行用到它而環境裡沒有、或是空字串、或不是絕對路徑 | **照樣起來**（原始碼夾一定要起得成一隻，agent・原始碼第1條；跟範本裡壞掉的工具連結同一個處理），llm 當作沒設；status 一行警告；**每一句話的失敗訊息都帶同一句怎麼修**，不是只說「llm 沒設」 |
| 給了絕對路徑但那裡不是活著的 llm kernel | 起來、第一句話才知道，見 07 失敗表 |

修法都是一行 `agent llm set …`，不用重起。

## 跟 home-ref、跟「一條規則」的關係

- home-ref（另一條線：活樹存檔裡指進 home 的路徑存成 `$AOS_HOME/…`、讀檔時解開）明寫讀原始碼夾那處不改、llm 那行的參數不收。這裡是在同一處**新加**一個替換，只認「整個字是 `$AOS_LLM_KERNEL`」。兩邊不共用程式；沒設時行為也不同（home-ref 是不起來，這裡是起來加警告），不共用例外。
- 解開後 llm kernel 的根是參數，`save.json` 照字面存絕對路徑。樹改名時這個值要手改，在 home-ref 的改名步驟單加一項。
- 另一條線 exec-req 提議日後把「登記的那一行裡的變數」收成一條規則（整個字是 `$名字` 或以 `$名字/` 開頭才換）。這裡的寫法（整個字 `$AOS_LLM_KERNEL`）到時字面不用變；範本第一個字那時改寫成 `$AOS_HOME/bin/aos`。今天不等它。

## 走路一：網址、金鑰與真模型名誰給

寫那一行的人給：

- 起完一行：`aos req <f1> agent llm set $AOS_HOME/lib/agent-1207/llm/openai-text --url <端點> --model <真名>`。
- 常用的人：把範本抄到 `$AOS_HOME` 外，`agent/llm` 改成那一行（路徑寫絕對），之後一行起。

要金鑰的服務加 `--key-file <檔>` 或 `--key-env <變數名>`。走 `--key-env` 時金鑰在 fsm 的環境裡（用 `--env` 給的話會進那棵樹的名單檔，權限 600，跟 llm kernel 現有的做法同級）；不想這樣就用 `--key-file`。路二沒有這回事：金鑰在 llm kernel 自己那邊。

## 跑著的 agent 換

- 換模型：`llm set … --model <別的能力名>`。
- 純文字 ↔ 看圖：`ext add image`／`ext rm image` 加上面那行（`ext rm image` 會把 history 裡的圖一起清掉；模型畫的圖只有 agent 裡那一份，要留先抄走）。
- 生圖 → 看圖：只換 `--model`；history 裡模型畫過的圖照樣交得到（[01](01-規範三版.md) 第12條）。生圖 → 純文字而 history 還有圖：每句都會被拒，先 `ext rm image` 或 `history rm` 那幾則。

## 條文改前改後（agent・原始碼 0.6.1 → 0.7.0，第一步）

**第4條 `S/agent/llm` 那行**，原句後面加：

```
          這一行裡整個字是 $AOS_LLM_KERNEL 的，起成一隻時換成env的AOS_LLM_KERNEL；別的字不換。
            S agent llm 印的是沒換過的那一行；起來之後 X agent llm 印的、存下來的，是換過的。
          AOS_LLM_KERNEL：要用的那隻llm kernel的根基（絕對路徑）。起這一隻時給：kernel exec --env AOS_LLM_KERNEL=<根基>（kernel 第36條）；給在上面那個kernel的，底下起的都帶。
          那一行用到它而env裡沒有、是空的、或不是絕對路徑：照樣起來，llm當作沒設，status寫一行警告；之後每次沒問成的說明都寫明缺這個變數、怎麼給。
```

## 第一步開工先查的兩個前提

1. 一次性的 `S agent ask`（不經 kernel exec）是不是也走 `load_source` 讀這一行：是的話照同一句換。沒讀程式確認。
2. kernel 起 proc 時不丟 `AOS_*`：審查 09 的隊員查過 `kernlib.py:231`（只拿掉一個不相干的）；`L.exec_env` 沒讀。
