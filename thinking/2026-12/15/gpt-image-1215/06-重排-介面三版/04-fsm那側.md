這檔是線 gpt-image-1215 重排的第 4 分檔：fsm 那一側——agent 本體一份、三個出廠範本各寫什麼、「指定哪個 llm kernel」怎麼不寫死路徑、一行怎麼起、走 exec 時真模型名誰給，與 agent・原始碼第4條改前改後的字（只擬，沒動）。

← [入口](../06-重排-介面三版.md)｜事實底稿：[05 查實/01](../05-查實-llm-kernel/01-寫法與模型名一處.md)｜範本其餘內容沿用 [03-三個等級/03](../03-三個等級/03-三種範本與升降.md)

## 結論

- agent 本體一份、不為這件事改行為。三種 fsm 的差別只在範本的兩個檔：`agent/llm`（一行）與 `agent/meta.json`（掛不掛 `image`）。
- **出廠三個範本，都走 llm kernel、都寫能力名**：`src/fsm-text`、`src/fsm-image`、`src/fsm-image-gen`。範本裡沒有真模型名、沒有任何絕對路徑。
- **「哪個 llm kernel」不寫在範本裡，起的時候從環境變數 `AOS_LLM_KERNEL` 來**（一隻 llm kernel 的根）。整棵樹預設用哪隻，放在起樹的環境裡（跟 `AOS_HOME` 同一個做法）；某一隻要用別隻，起它時加 `--env AOS_LLM_KERNEL=<根>`。
- **走 exec 的不出廠範本**（要帶給他確認，見入口第 2 題）：真模型名每台不同，出廠寫不出來。用的人起完下一行 `llm set`，或抄一份範本改 `agent/llm` 那一行——這就是第 718 段「fsm 自己知道該用哪個」。

## 範本怎麼表達三件事

| 要表達的 | 寫在哪 | 走 llm kernel（出廠） | 走 exec（自己改的那一行） |
|---|---|---|---|
| 哪一版的宣告 | `agent/meta.json` 掛不掛 `image`；`agent/llm` 配的那個模型會什麼 | 能力名對到的模型在 `llm models` 印 `text`／`image`／`image-gen` | 配哪一支：`litellm-text`／`-image`／`-image-gen` |
| 走哪條路 | `agent/llm` 的前半 | `$AOS_HOME/bin/aos req $AOS_LLM_KERNEL llm call` | `$AOS_HOME/lib/agent-1207/llm/litellm-…` |
| `model` | `agent/llm` 的 `--model` | 能力名 | 真模型名 |

## 三個出廠範本

| | `src/fsm-text` | `src/fsm-image` | `src/fsm-image-gen` |
|---|---|---|---|
| `agent/llm` 的 `--model` | `smart-good` | `smart-and-can-see-image` | `smart-and-can-draw-image` |
| `agent/meta.json` 的 `ext` | `goal`、`compact`、`tools-call`、`llm-self` | 左邊加 `image` | 同 `fsm-image` |
| 需要的介面版 | llm介面 ≥ 0.4.0 | ≥ 0.5.0 | ≥ 0.6.0 |

`agent/llm` 整行（三個只差最後一個字）：

```
$AOS_HOME/bin/aos req $AOS_LLM_KERNEL llm call --model smart-good
```

其餘（`.exec`、`system.md`、十支基本工具、`new_mail` 的 hook、不掛自動壓縮、由 `install` 的 `mkfsm` 生）照 03-三個等級/03。不帶 `--from`：範本不知道自己叫什麼，llm kernel 的帳記成 `-`；要記名字的自己 `llm set` 加。

## 「哪個 llm kernel」怎麼不寫死

事實：

1. `agent/llm` 那行現在照空白切、第一個字相對路徑從 `S/agent/` 算、其餘原樣，不展開任何變數（`agentsrc.py:21-28`）。
2. llm kernel 起在樹裡（`run` 底下），位置每台、每棵樹不同；安裝佈局第13條：每台自己的設定不放 `$AOS_HOME`。所以**出廠範本本來就不可能知道**，不是寫法問題。
3. 環境變數本來就照 `kernel exec` 往下傳（安裝佈局第1條講 `AOS_HOME` 的那句）；`kernel exec --env`（kernel 第36條）可以對單獨一隻給，而且跟著那隻 proc，重起照帶。
4. home-ref（[計畫](../../home-ref-1215/01-計畫.md)）定的寫法：存的是 `$AOS_HOME/…`，讀檔那一刻換成真路徑。介面通用規範第5條的路徑也早就是「`$AOS_HOME/` 開頭換成環境變數」。
5. `AOS_LLM_KERNEL` 這個名字 proto8 用過（殼設定檔 export，意思就是 llm kernel 在哪），proto9 沒有。

推出來的做法：

- **第一個字（指進 home 的程式）跟 home-ref 是同一件事**，用同一套寫法、同一對函式：範本寫 `$AOS_HOME/bin/aos`，agent 讀範本時解開。現在 `install` 把它改寫成相對路徑也能跑，但範本一抄到 `$AOS_HOME` 外就斷；改成 `$AOS_HOME/` 兩邊都通。
- **llm kernel 的位置不是同一件事**（它在樹裡、不在 home），但做法一樣：範本寫沒解開的 `$AOS_LLM_KERNEL`，agent 讀範本那一刻換成環境裡的值。值由起的人給——這就是他說的「fsm 那邊可以指定要從哪個 llm kernel」。
- 不取的：照樹的結構去找（「同一個 kernel 底下叫 `llm` 的那隻」）——公司這棵是 root 底下再分三個 kernel，agent 在第二層、llm kernel 多半在 root，往上找幾層沒有條文可依，也等於替他決定「一棵樹只有一隻」；照名字查表——體系裡沒有這種東西，是新機制。

解開之後：`X agent llm` 印的、`save.json` 存的都是解開後的（第一個字照 home-ref 存成 `$AOS_HOME/…`；llm kernel 的根是參數，存絕對路徑）。所以**之後改環境變數不會動到已經起來的 agent**，要換就 `llm set`；樹改名時這個值跟 home-ref 步驟單「指到樹自己的值」同一類，要手改。

變數沒設時：照樣起來，llm 當作沒設，status 一行警告說缺哪個、怎麼給；第一句話回 llm failed。跟範本裡壞掉的工具連結同一個處理（列警告、照起）。

## 一行起一隻

樹的環境裡有 `AOS_LLM_KERNEL` 時：

```
aos req <kernel 的根> kernel exec --name f1 --cwd <工作夾> $AOS_HOME/src/fsm-text
```

要指定別隻：

```
aos req <kernel 的根> kernel exec --name f1 --cwd <工作夾> --env AOS_LLM_KERNEL=<那隻的根> $AOS_HOME/src/fsm-image
```

fsm-try 那三步不用了。前提：這台已有一隻 llm kernel、conf 登記了那個能力名（[03](03-llm-kernel那側.md)）。

## 走 exec：真模型名誰給

出廠範本裡不寫（寫了就是他否決的「寫死模型名」）。兩種給法，都現成：

- 起完一行：`aos req <f1> agent llm set $AOS_HOME/lib/agent-1207/llm/litellm-text --model <真名>`（殼會把 `$AOS_HOME` 展開）。
- 常用的人：把範本抄到 `$AOS_HOME` 外，`agent/llm` 改成 `$AOS_HOME/lib/agent-1207/llm/litellm-text --model <真名>`，之後一行起。真名寫在他自己的那份裡，不在出廠的東西裡。

`doc/agent.md` 各寫一行。列真名：`litellm-text --models`。

## 跑著的 agent 換版、換模型（沿用 03）

- 換模型：`llm set … --model <別的能力名>`。
- 純文字 ↔ 看圖：`ext add image`／`ext rm image` 加上面那行。降成純文字時 history 裡的圖跟著 `ext rm image` 拿掉（模型畫的圖只有 agent 裡那一份，要留先抄走）。
- 看圖 ↔ 生圖：只換 `--model`。

## 條文改前改後（agent・原始碼 0.6.1 → 0.7.0，第一步）

**第4條 `S/agent/llm` 那行**

- 改前：`S/agent/llm：一行，路徑與參數（同 S agent llm 印的）。`
- 改後，原句後面加：

```
          這一行裡 $AOS_HOME/ 開頭的字，起來時換成env的AOS_HOME（寫法同安裝佈局第15條）；整個字是 $AOS_LLM_KERNEL 的，換成env的AOS_LLM_KERNEL。S agent llm 印的是沒換過的那一行。
          AOS_LLM_KERNEL：要用的那隻llm kernel的根基（絕對路徑）。放在起樹的env裡，底下每一隻都拿得到（同AOS_HOME，安裝佈局第1條）；某一隻要用別隻，起它時給 --env AOS_LLM_KERNEL=<根基>（kernel 第36條）。
          用到的變數沒設：照樣起來，llm當作沒設，status寫一行警告：缺哪個變數、怎麼給。
```

llm kernel 第3條「agent這樣接…`/abs/L`…」那句後面加：`原始碼夾裡可以寫成 $AOS_LLM_KERNEL（agent・原始碼第4條）。`

## 給審查的沒把握

1. 只認 `$AOS_HOME/` 與 `$AOS_LLM_KERNEL` 兩個，還是「`$AOS_` 開頭的都換」：主選前者（home-ref 也只認一個）。
2. `save.json` 要不要也存沒解開的 `$AOS_LLM_KERNEL`（樹改名後不用手改）：要的話寫檔時得把等於那個值的參數換回去，比 home-ref 多一種判斷；主選不做。
3. agent 起來時只丟四個 `AOS_*` 變數（沒有這個）；kernel 那邊沒逐行對。
