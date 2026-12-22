tails3-1222：三件收尾：中文規範樹跟上（sync 12 頁、刪 1 孤兒頁）、引用頁加「新定義」前兩條、孤兒 proc 的邊緣測試。

# tails3-1222

← [12-22](../README.md)｜接 [rf-talk-1222](../rf-talk-1222/README.md)、[orphan-1222](../orphan-1222/README.md)

## 做了什麼

| 件 | 狀態 | commit |
|---|---|---|
| 1 中文規範樹 `wf/tools/spec-zh sync` | 做完（不進 git） | — |
| 2 `proto9/spec/base/ref.md` 加「Definitions」 | 做完 | 見 git log |
| 3 孤兒 proc 的邊緣測試 | 進行中 | — |

### 1 中文規範樹

- 前：230 頁現行、6 頁過時（agent/eca/impl/main.md、cost/readme.md、proc/kernel 四頁）、6 頁缺（claim/ 六頁，rf-s4-1222 搬來的）、1 頁孤兒（cost/claim/readme.md）。
- `spec-zh sync`（預設走 llm-proxy，沒用 `--via`）：12 頁全產好、孤兒頁刪了；後：241 頁現行、0 缺、0 孤兒。
- 剩一個小毛病（工具的）：刪孤兒頁後留下空夾 `proto9/spec-zh/cost/claim/`，配對檢查因此報錯、sync 退 1。沒動它（刪東西要他說）；下次要嘛手動 `rmdir`，要嘛讓 spec-zh 刪頁時順手刪空夾。
- ref.md 這次改了，中文那頁變過時；commit 後跑 `spec-zh gen proto9/spec/base/ref.md` 跟上。

### 2 引用頁的「新定義」

他 12-22 在 rf-talk 同意的前兩條（[definition.md](../rf-talk-1222/definition.md)「提案」、README「他定的」最後一條）寫進 `proto9/spec/base/ref.md` 新段「Definitions」：定義就是放在樹上的東西，名字是路徑；先放自己夾裡，第二個人要用才搬到公用的 spec 樹（`aos-spec/<path>`），搬了舊路徑的引用會斷，所以最好在別人引用前搬。sol4 寫、opus 審（退回一處順手改的表格字、把句子併回一段一行）；spec 檢查器過。

**第三條（繼承：先符合舊的再加，只能加不能減）沒寫**，等規劃：它跟介面版號綁在一起（`proto9/spec/base/main.md`「Interface」：改意思開新位址、`<name>-x.y.z`），v1.1、v1.2-yy 這種升級與變體要一起想。

## 他的話

- 「中文版規範跟上」「「新定義」前兩條寫進引用頁」「孤兒 proc 的邊緣測試」（12-22 在 alt 畫面的選項）。
