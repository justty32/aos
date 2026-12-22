這份記下補齊中文規範頁的過程：修了反引號檢查、補了頂層 readme，210 頁全是最新版，沒有缺頁。

# spec-zh-fill-1222：補齊中文規範頁

← [2026-12-22](../README.md)

## 起點

12-21 那輪共 209 頁，196 頁現行、11 頁缺、2 頁舊；log 在 `~/aos/scratch/spec-zh-sync-1221.log`。今天英文規範又改過，`wf/tools/spec-zh sync --dry-run` 列出 26 頁要做：14 頁舊、12 頁缺。

## 做法

跑 `spec-zh sync --jobs 4`，用預設的 sol 模型。23 頁過、3 頁不過；log 在 `~/aos/scratch/spec-zh-fill-1222/`。

## 三頁為什麼不過

1. `agent/timeout.md`：模型把 process 寫成「所有程序」，踩到禁字。是模型的錯，規則沒錯；再跑一次 `gen`，第二次就過。
2. `agent/compact/impl.md`：模型把英文的 `"timeout"` 寫成「timeout」，漏了行內程式碼。是模型的錯；再跑一次 `gen` 就過。
3. `agent/wca/impl.md`：是工具的錯。檢查用 specread 的 `CODE_RE`（`` `[^`]*` ``），看不懂多個反引號包住的行內程式碼。英文第 37 行有 ```` ```text ````，檢查把中間的一段英文正文也當成程式碼，中文怎麼寫都過不了。`wf/tools/spec_zh_page.py` 加了 `SPAN_RE` 和 `span_list()`，讓 `spans()` 和 `CODE_STRIP` 用新式子。照 CommonMark，N 個反引號開頭，要到下一串剛好 N 個反引號才結束。`wf/tools/spec_zh_fix.py` 的 `fix_spans` 改用 `page.span_list`，`wf/tools/spec_zh_words.py` 的 `SPAN` 改用同一個式子。規範檢查器自己的 `proto9/spec/spec/specread.py` 沒動，同樣的問題列在「還沒做」。修完跑一次 `gen` 就過。

## 補頂層 readme

`proto9/spec-zh/readme.md` 要手寫，工具不產。原本沒有這頁，五個夾的 readme 裡指向 `../readme.md` 的連結都斷了。sol2 手寫這頁，用工具的 `zpage.check` 驗過，整棵樹的配對檢查也全過。

## 結果

`spec-zh status` 顯示 210 頁全部現行，0 缺、0 舊。`sync --dry-run` 顯示 `nothing to make`。中文樹不進 git，這裡只交工具的修正和本篇 README。

## 還沒做

1. `spec-zh check` 比 `gen` 嚴。引號裡的標題用檢查當下的標題對照表；如果 `gen` 時表裡還沒有那個標題（例如頁面自己的標題），`gen` 會過，後來 `check` 卻不過。現在 210 頁裡約 91 頁 `check` 不過，全是這條。要不要改、怎麼改，等他定。
2. 走 sol（llm-proxy）時，log 的花費和 token 一直是 `$0`、`in 0 out 0`。`spec_zh_call.call_proxy` 從 `usage` 欄位拿不到值，這些紀錄沒用。
3. 規範檢查器那邊，`proto9/spec/spec/specread.py` 的 `CODE_RE` 也看不懂多個反引號包住的行內程式碼。
4. `title-word-rm-1222` 和 `pointer-sock-1222` 正在改 attention、mail、peer 的英文頁。它們交件後，那幾頁中文會再變舊，要時再跑 `spec-zh sync`。

## 怎麼驗

- `wf/tools/spec-zh status`
- `wf/tools/spec-zh sync --dry-run`
- `git diff wf/tools/`
