proto9 整夾整理第一段（盤點與去留表，唯讀）：proto9 每一項是什麼、符合規範的實作有沒有實際用到它、建議去留、搬了會斷什麼、archive 怎麼擺、怎麼分批，以及要問使用者的三題。

# proto9 整夾整理：盤點與去留表

← [2026-12-09](README.md)｜依據：使用者第 276 段（[原話](../../../../proto9/spec/aos-原話/第274段起.md)）：「proto9這整個資料夾都可以整理一下。除去符合規範的實作外，全都可以丟進archive」｜線 p9-archive-inv（opus 帶兩隻 sonnet 蒐集）

## 結論

| | 項數 | 是哪些 | 大小（git 追蹤的） |
|---|---|---|---|
| **留** | 10 | `README.md`（改寫成短的）、`spec/aos/`、原話（`aos-原話.md` 與分件）、`spec/README.md`（換成短入口）、`experiments/agent-1207`、`install/`、`tool/`、`iface/`、`user-advice/`、`thinking/`（還在搬來） | — |
| **進 archive** | 25 | `cpp/`、`docs/`、`home/`、`mini-sandbox/`、`pi-sandbox/`，加上 20 個舊試驗夾 | 816 檔、11,353,441 B（約 11.4 MB；另有被 `.gitignore` 擋的 `build/` 等，約 15 MB，跟著 `mv` 走） |
| **拿不準** | 6 | `py/`、`spec/iface.md`、`spec/obey.md`、`spec/concept.md`、`spec/tool.md`、`experiments/maigpt-1209`；收成三題，見下面 | 照推薦的話，再多 85 檔、約 245 KB 進 archive |

- 被符合規範的實作**實際用到**的 proto9 東西只有四樣：
  - `py/` 的 6 支檢查器
  - `iface/`
  - `tool/`
  - `spec/aos/home.md`
- 另外，安裝程式有的話會抄 proto8 的 `bin/aos-directive`，沒有就跳過。
- 其餘的 proto9 舊東西，agent-1207、install、tool 的程式與測試**一個都沒碰**。三個夾的符號連結也全部只指向自己夾裡面。

## 調度者的讀法，哪裡站不住

1. **`py/`、`iface/` 不能整夾進 archive**。
   - `install/install` 第 18～19、61～63、77 行把 `py/` 的 6 支檢查器和整個 `iface/` 抄進 `$AOS_HOME`。
   - `tool/test.sh` 第 71～72 行直接叫 `py/iface-check` 和 `iface/tooldef`。
   - `iface/tool` 第 19～24 行去找 `../py/tool_lib.py`。
   - 整夾搬走的話，安裝程式在第 62 行就停下來，什麼都裝不起來。
   - `py/` 裡真正沒人用的，是 19 個舊 kernel／agent 程式檔和 63 個測試檔。
2. **`maigpt-1209` 是照規範做的實作**。`maigpt-llm` 檔頭第 2 行寫「an llm (aos llm interface 0.1.0)」，接在安裝出來的 `llm-kernel` 上用。它不在 `proto9/README.md` 的表裡，所以容易漏看。
3. **`spec/iface.md` 不只是舊規範**。
   - py 檢查器照它做（檔頭第 1 行）。
   - `spec/aos/map/iface.md:6` 指它是介面通用規範 v0.1 原字的所在。
   - 規範夾那條線正在精簡它（工作樹有未交的改動）。
   - 它該跟檢查器同去留。`obey.md` 相反：只有舊的 `py/aos-kernel` 照它做，該跟舊 kernel 一起走。
4. **`spec/README.md` 不能直接搬走**。`spec/aos/README.md:3` 和 `aos-原話.md` 的「上一層」連結都指它。規範夾交接書 09 已經排好：路徑留著、整份換成短入口。
5. **`user-advice/` 不全是他親手寫的**。`20261207-aos呼叫格式.md` 是 AI 照他口述擬的草稿，12-08 起凍結。不過第 1～215 段原話就在那份裡，照「原話集中一處」還是要留，結論不變。
6. **`proto9/thinking/` 現在還不存在**，p9-thinking-move 線正在搬。這份盤點本身也在 `proto8/thinking/2026-12/09/`，會跟著那條線的最後一批搬走。

## 要問使用者的三題（全文與選項在 [04-拿不準](proto9整夾整理-盤點/04-拿不準.md)）

1. **py 與 iface**：安裝程式還在抄的 6 支舊檢查器怎麼辦？
   - 甲（推薦）：py 只留檢查器，舊 kernel／agent 與全部測試共 82 檔進 archive，`iface/` 留。
   - 乙：整夾留，等檢查器照新規範重做。
   - 丙：整夾進 archive，安裝程式改成不裝檢查器。
2. **舊規範四檔**：
   - 甲（推薦）：concept、tool、obey 原樣進 `archive/spec/`，iface.md 精簡後留，README 換短入口。
   - 乙：照第 270 段刪 concept、tool，iface、obey 精簡留。
   - 丙：四份全部原樣進 archive。
3. **maigpt-1209**：
   - 甲（推薦）：留在 `experiments/`，README 列進去。
   - 乙：進 archive。

## 分件

| 分件 | 內容 |
|---|---|
| [01-頂層與spec](proto9整夾整理-盤點/01-頂層與spec.md) | proto9 頂層 14 項、`spec/` 根層 7 項的去留表（大小、最後改、證據、會斷的連結數） |
| [02-experiments](proto9整夾整理-盤點/02-experiments.md) | 22 個試驗夾的去留表，以及搬的時候要一起走的互相依賴 |
| [03-archive與搬法](proto9整夾整理-盤點/03-archive與搬法.md) | `proto9/archive/` 的樣子、`proto9/README.md` 搬完剩什麼、先決條件、四批的順序、連結怎麼收、五個坑（`--rm` 要人跑、`.gitignore:44`、1 MB 上限、逐檔列、index_gen） |
| [04-拿不準](proto9整夾整理-盤點/04-拿不準.md) | 三題的全文：例子、選項、推薦、不選的理由 |

**怎麼查的**：

- 用 sonnet 讀 agent-1207、install、tool、iface 與檢查器六支的程式與測試，找出往外的依賴，每一條都有 檔名:行號；我抽查了其中四處。
- 用 sonnet 掃全庫 `git ls-files` 的文字檔，數每一項被多少檔指到。T、W 兩欄由我用 `git grep` 重數（蒐集員那兩欄漏算）。
- 沒有跑任何測試，也沒有動到任何既有的檔。
