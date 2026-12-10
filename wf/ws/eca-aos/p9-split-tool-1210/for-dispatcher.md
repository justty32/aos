線 p9-split-tool-1210 回報：DONE。proto9/tool 拆檔做完，行為不變，跟這份回報同一筆 commit；沒有封存任何檔。

# 線 p9-split-tool-1210 回報

← 派工：eca-aos（補 12-09 拆檔那一輪漏掉的 `proto9/tool/`；那一輪的回報在 [p9-split-1209](../p9-split-1209/for-dispatcher.md)）

## 結論

- 掃了 `proto9/tool/` 底下每個 git 追蹤的檔（`.py`、`.sh`、沒副檔名的 `.exec`、`p9ft`）。超過 300 行的只有任務書列的兩個：`lib/aostool/mdpath.py` 406 行、`lib/aostool/index.py` 388 行，沒有漏的。最長的其餘檔是 `test.sh` 241、`p9ft/fuselow.py` 220。
- 兩個都拆完，`lib/aostool/` 每個檔現在都 ≤211 行。`p9ft/` 沒動。
- 測試總數跟拆之前一樣。

## 拆成哪些檔（行數）

| 原檔（行） | 拆成 |
|---|---|
| `mdpath.py`（406） | `mdpath.py` 199（標題範圍 `_Scope`、`_walk`、`get`／`ls`／`tree`／`split`，並把 mdblock 的名字轉出來）、`mdblock.py` 211（一行一行的小零件：圍欄、標題、清單、`鍵: 值`、表格、整節只有一個 json 區塊；`Missing`、`INT` 也在這） |
| `index.py`（388） | `index.py` 205（天然那份、`table`、`checked`、`main`、`view`，並把兩個新檔的名字轉出來）、`indexmd.py` 95（讀 md 的那幾支與 `Bad`）、`indexline.py` 98（`link`、`entries`、`text`、`is_ref`、`deref`、`resolve`、`line`） |

程式碼照行段整段搬、一字沒改：兩個原檔只動第一行（加一句 12-10 拆出了哪些檔）和 import。用小工具對過：

- 原檔每一段頂層的 def／class／賦值，在新檔裡逐字找得到、只出現一次，新檔也沒有多出來的段。
- 拆前拆後 `aostool.mdpath`、`aostool.index`、`aostool.jsondoc` 底下的名字完全一樣（33、38、24 個），轉出來的名字跟定義它的模組是同一個物件。
- 新的五個檔沒有找不到定義的名字。

## 誰 import 它們、有沒有改到 import

- `mdpath`：`lib/aostool/jsondoc.py`（`get`、`ls`、`Missing`）、`lib/aostool/index.py`（`_walk`、`get`、`ls`、`INT`、`Missing`）。這兩支的 import 都沒改，名字由 `mdpath.py` 轉出來。
- `index`：只有 `base/index_view/.exec`（`from aostool import index`），沒改。
- 新檔之間：`mdpath` → `mdblock`；`index` → `indexmd`、`indexline`；`indexline` → `indexmd`。沒有互相 import 成圈。
- `proto9/install/`、`proto9/experiments/`、`proto9/py/` 沒有檔 import 這兩個（原型只有 `tests/22-round17.sh` 叫 `aostool.call`，跟這次無關）。
- 安裝：`proto9/install/install` 是整夾抄（`cp -a "$TP/lib/aostool/." …`），新檔自動帶走，**`proto9/install/` 沒改**。在 install/test.sh 裝出來的 home 裡看過，`lib/aostool/` 有 `mdblock.py`、`indexmd.py`、`indexline.py`。
- `p9ft/` 不 import aostool（只用自己夾裡的 `ctl`、`fuselow`、`tree`），所以照任務書沒跑它的 66 項測試。

## 測試（乾淨複本 `~/.aos/scratch/spt1210/`，跑前清掉 `AOS_*`，不叫真模型）

| | 拆前 | 拆後 |
|---|---|---|
| `proto9/tool/test.sh` | 113 PASS／0 FAIL | 113／0 |
| `proto9/install/test.sh` | 136／0 | 136／0 |

- 第一次在 HEAD `59c4e7524` 跑拆前。中途 HEAD 換成 `d31a92c72`（`499453fd9` 改了 `tool/test.sh`、`install/` 三個檔，都不是我動的檔），所以拆前、拆後兩套都在 `d31a92c72` 的複本上重跑，數字一樣。每一項的名稱逐行對過，只有 1.4 那兩行印出的複本路徑不同。搬進工作樹前 HEAD 又換成 `c82c4a11c`，`proto9/tool/` 沒有人動。
- 另外直接比對行為：在 `proto8/knowledge`、`wf/workflows`、`wf/knowledge`、`proto9/spec` 的複本上（420 份 md、8 份 index），把 `json_get`、`json_ls`、`index_view` 用拆前和拆後的工具包各叫一次，總共 12649 個呼叫（含錯誤路徑），比 stdout 和退出碼，沒有差。

## 封存

**沒有可以封存的檔。** `proto9/tool/` 底下每個檔都有人用：七支 `.exec` 各接一個模組；`toolio`、`jsondoc`、`index`、`mdpath`、`refpath`、`call`、`mail` 都有人 import；`test.sh` 是測試；`p9ft/` 五個檔互相 import，由 `p9ft.sh` 起。

只是順帶列出：`mdpath.py` 裡的 `tree()` 和 `split()` 兩個函式在 proto9 裡沒人叫，是從 proto8 照抄過來的。它們是函式、不是檔，這次只拆不改，所以留著。

## 替使用者定的事

- 新檔名照 `lib/aostool/` 原本的習慣（小寫、主題在前、沒底線）：`mdblock`、`indexmd`、`indexline`。
- 新檔第一行的那句話和原檔一樣用中文 docstring，因為 `lib/aostool/` 的每個檔都這樣寫。程式輸出沒動。
- `mdpath.py`、`index.py` 留著當對外的名字，自己也保留一部分程式（像昨天的 `llm-kernel`），不是只轉名字的薄檔。這樣 jsondoc、index_view 的 import 都不用改。
- `README.md` 的檔案樹加了三個新檔。「照抄 proto8，程式沒改」那句留著，後面補一句 12-10 拆成了哪些檔。

## 拿不準的

- 拆完以後，`mdpath.py` 跟 proto8 的 `py/aos/mdpath.py` 不再是同一個檔。docstring 裡說的「兩邊跑同一張表 py/tests/md_path_cases.json」，proto9 本來就沒有那張表。之後要拿 proto8 那份來比對，得先把兩個檔接起來再 diff。
- `Missing` 搬進了 `mdblock`，所以 `Missing.__module__` 從 `aostool.mdpath` 變成 `aostool.mdblock`。錯誤行只印它的 `reason`，所以輸出不變；只有拿類別名字去比對的程式會看到差別，目前沒有這種程式。

## 沒做的

- `p9ft/`、`proto9/experiments/agent-1207/`、`proto9/py/`、`proto9/iface/`、`proto9/install/` 都沒動。
- scratch 留在 `~/.aos/scratch/spt1210/`：
  - `base/`、`new/` 是第一次的複本（HEAD `59c4e7524`），`base2/`、`new2/` 是重跑用的複本（HEAD `d31a92c72`）。
  - `out-*` 是各次測試的輸出，`data/` 是比對行為用的資料複本。
  - `work/` 裡有拆檔腳本 `split.py`、對照工具 `verify.py`、行為比對 `parity.py`、跑測試的 `runall.sh`，還有 commit 訊息。
