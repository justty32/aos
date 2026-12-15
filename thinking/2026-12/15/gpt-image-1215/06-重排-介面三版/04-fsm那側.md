這檔是線 gpt-image-1215 重排的第 4 分檔：fsm 那一側——agent 本體一份、三個出廠範本各寫什麼、「指定哪個 llm kernel」怎麼不寫死路徑（新機制：範本那行認 `$AOS_LLM_KERNEL`）、一行怎麼起、走 exec 時網址與真模型名誰給，與 agent・原始碼第4條改前改後的字（已照審查 07 必修 3、4 改；只擬，沒動）。

← [入口](../06-重排-介面三版.md)｜事實底稿：[05 查實/01](../05-查實-llm-kernel/01-寫法與模型名一處.md)｜範本其餘內容沿用 [03-三個等級/03](../03-三個等級/03-三種範本與升降.md)

## 結論

- agent 本體一份。三種 fsm 的差別只在範本（原始碼夾）的兩個檔：`agent/llm`（一行）與 `agent/meta.json`（掛不掛擴充 `image`）。
- **出廠三個範本，都走 llm kernel、都只寫能力名**：`src/fsm-text`、`src/fsm-image`、`src/fsm-image-gen`。範本裡沒有真模型名、網址、llm kernel 的位置。
- **「哪個 llm kernel」起的時候從環境變數 `AOS_LLM_KERNEL` 來**（一隻 llm kernel 的根，絕對路徑）。整棵樹的預設放在起樹的環境；某一隻要用別隻，起它時加 `--env AOS_LLM_KERNEL=<根>`。這就是第 715 段的「fsm 那邊可以指定要從哪個 llm kernel」。
- **這是新機制、新加的讀檔點**，不是 home-ref 那一套（下面講清楚）。**第一步不等 home-ref**。
- **走 exec 的不出廠範本**：網址與真模型名每台不同，出廠寫不出來（第 718 段：fsm 自己知道；安裝佈局第13條：每台的設定不放 `$AOS_HOME`）。

## 範本怎麼表達三件事

| 要表達的 | 寫在哪 | 走 llm kernel（出廠） | 走 exec（用的人自己那一行） |
|---|---|---|---|
| 哪一節的宣告 | 掛不掛 `image`；配的 llm 會什麼 | 能力名在 `llm models` 印 `text`／`image`／`image-gen` | 配 `openai-text`／`-image`／`-image-gen` |
| 走哪條路 | `agent/llm` 前半 | `<aos> req $AOS_LLM_KERNEL llm call` | `<home>/lib/agent-1207/llm/openai-…  --url <基底>` |
| `model` | `agent/llm` 的 `--model` | 能力名 | 真模型名 |

## 三個出廠範本

| | `src/fsm-text` | `src/fsm-image` | `src/fsm-image-gen` |
|---|---|---|---|
| `--model` | `smart-good` | `smart-and-can-see-image` | `smart-and-can-draw-image` |
| `agent/meta.json` 的 `ext` | `goal`、`compact`、`tools-call`、`llm-self` | 左邊加 `image` | 同 `fsm-image` |

`agent/llm` 整行（三個只差最後一個字；第一個字裝的時候由 `install` 改寫成相對路徑，跟現在出廠的範本一樣）：

```
../../../bin/aos req $AOS_LLM_KERNEL llm call --model smart-good
```

其餘（`.exec`、`system.md`、十支基本工具、`new_mail` 的 hook、不掛自動壓縮、由 `install` 的 `mkfsm` 生）照 03-三個等級/03。不帶 `--from`（範本不知道自己叫什麼，llm kernel 的帳記成 `-`）。

## 「哪個 llm kernel」：事實與推法

1. `agent/llm` 那行現在照空白切、第一個字相對路徑從 `S/agent/` 算、其餘原樣，不展開任何變數（`agentsrc.py:25-31`）。
2. llm kernel 起在樹裡，位置每台、每棵樹不同，出廠範本不可能知道。
3. 環境變數本來就照 `kernel exec` 往下傳（先例：`AOS_HOME`，安裝佈局第1條；`AOS_IFACE_DEFS`，第16條）；`kernel exec --env`（kernel 第36條）可對單獨一隻給，記在名單裡、重起照帶；起樹的 `aos-boot` 不丟這個名字（審查查過）。
4. 這個名字 proto8 用過，同一個意思。

不取的：照樹的結構往上找一隻——等於替他決定「一棵樹只有一隻」，也沒有條文可依；照名字查表——體系裡沒有這種東西。

## 跟 home-ref 的關係（實話）

home-ref 是另一條線：把活樹存檔裡指進 home 的路徑存成 `$AOS_HOME/…`、讀檔時解開；今天不進活樹。

- **不是同一件事，也不共用程式**。home-ref 明寫讀原始碼夾那處（`agentsrc.py:27`）不改、llm 那行第一個字以外的參數不收。這裡是在同一處**新加**一個讀檔時的替換，只認「整個字是 `$AOS_LLM_KERNEL`」這一種。
- **第一步不等 home-ref**：第一個字照現在的相對路徑就能跑，第一步只做 `$AOS_LLM_KERNEL`。範本第一個字改寫成 `$AOS_HOME/bin/aos`（抄到 home 外也不斷）留到 home-ref 進活樹那次一起進，那時才用它的函式。
- **沒設時兩種行為不同，分開寫、不共用例外**：home-ref 讀到 `$AOS_HOME/…` 而變數沒設是「不起來」；這裡變數沒設是「照樣起來、llm 當作沒設、status 一行警告」（跟範本裡壞掉的工具連結同一個處理）。
- **存檔**：解開後 llm kernel 的根是參數，`save.json` 照字面存絕對路徑；home-ref 進來後也不會把它收回去。所以改環境變數不會動到已經起來的 agent（要換用 `llm set`）；樹改名時這個值要手改，在 home-ref 的改名步驟單加一項。

## 一行起一隻

```
aos req <kernel 的根> kernel exec --name f1 --cwd <工作夾> $AOS_HOME/src/fsm-text
aos req <kernel 的根> kernel exec --name f2 --cwd <工作夾> --env AOS_LLM_KERNEL=<另一隻的根> $AOS_HOME/src/fsm-image
```

第一行靠樹的環境裡的 `AOS_LLM_KERNEL`。前提與從零的五步、各種失敗印什麼：[07](07-從零五步與失敗表.md)。

## 走 exec：網址與真模型名誰給

寫那一行的人給，兩種都現成：

- 起完一行：`aos req <f1> agent llm set $AOS_HOME/lib/agent-1207/llm/openai-text --url <基底> --model <真名>`。
- 常用的人：把範本抄到 `$AOS_HOME` 外，`agent/llm` 改成那一行（路徑寫絕對），之後一行起。網址與真名在他自己那份裡。

列真名：`openai-text --url <基底> --models`。要金鑰的伺服器加 `--key-env <變數名>`。

## 跑著的 agent 換（沿用 03）

換模型：`llm set … --model <別的能力名>`。純文字 ↔ 看圖：`ext add image`／`ext rm image` 加上面那行（`ext rm image` 會把 history 裡的圖一起清掉；模型畫的圖只有 agent 裡那一份，要留先抄走）。看圖 ↔ 生圖：只換 `--model`。

## 條文改前改後（agent・原始碼 0.6.1 → 0.7.0，第一步）

**第4條 `S/agent/llm` 那行**

- 改前：`S/agent/llm：一行，路徑與參數（同 S agent llm 印的）。`
- 改後，原句後面加：

```
          這一行裡整個字是 $AOS_LLM_KERNEL 的，起成一隻時換成env的AOS_LLM_KERNEL；別的字不換。
            S agent llm 印的是沒換過的那一行；起來之後 X agent llm 印的、存下來的，是換過的。
          AOS_LLM_KERNEL：要用的那隻llm kernel的根基（絕對路徑）。放在起樹的env裡，底下每一隻都拿得到（同AOS_HOME，安裝佈局第1條）；某一隻要用別隻，起它時給 --env AOS_LLM_KERNEL=<根基>（kernel 第36條）。
          那一行用到它而env裡沒有：照樣起來，llm當作沒設，status寫一行警告：缺這個變數、怎麼給。
```

## 給審查的沒把握

1. 一次性的 `S agent ask`（不經 kernel exec）也讀這一行：照同一句換，環境裡沒有就回 llm 沒設；沒讀程式確認那條路徑共用 `load_source`（看起來是）。
2. kernel 起 proc 時會不會丟 `AOS_*`：`agent.py` 只丟四個、沒有這個；kernel 那邊審查說 `aos-boot` 不丟，`kernlib` 沒逐行對。
