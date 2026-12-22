tails3-1222：三件收尾：中文規範樹跟上（sync 12 頁、刪 1 孤兒頁）、引用頁加「新定義」前兩條、孤兒 proc 的邊緣測試。

# tails3-1222

← [12-22](../README.md)｜接 [rf-talk-1222](../rf-talk-1222/README.md)、[orphan-1222](../orphan-1222/README.md)

## 做了什麼

| 件 | 狀態 | commit |
|---|---|---|
| 1 中文規範樹 `wf/tools/spec-zh sync` | 做完（不進 git） | — |
| 2 `proto9/spec/base/ref.md` 加「Definitions」 | 做完 | 見 git log |
| 3 孤兒 proc 的邊緣測試 | 做完（只加測試） | 見 git log |

### 1 中文規範樹

- 前：230 頁現行、6 頁過時（agent/eca/impl/main.md、cost/readme.md、proc/kernel 四頁）、6 頁缺（claim/ 六頁，rf-s4-1222 搬來的）、1 頁孤兒（cost/claim/readme.md）。
- `spec-zh sync`（預設走 llm-proxy，沒用 `--via`）：12 頁全產好、孤兒頁刪了；後：241 頁現行、0 缺、0 孤兒。
- 剩一個小毛病（工具的）：刪孤兒頁後留下空夾 `proto9/spec-zh/cost/claim/`，配對檢查因此報錯、sync 退 1。沒動它（刪東西要他說）；下次要嘛手動 `rmdir`，要嘛讓 spec-zh 刪頁時順手刪空夾。
- 第 2 件改了 ref.md，commit 後跑 `spec-zh gen proto9/spec/base/ref.md` 跟上；最後 status：242 頁全現行、0 缺、0 孤兒。

### 2 引用頁的「新定義」

他 12-22 在 rf-talk 同意的前兩條（[definition.md](../rf-talk-1222/definition.md)「提案」、README「他定的」最後一條）寫進 `proto9/spec/base/ref.md` 新段「Definitions」：定義就是放在樹上的東西，名字是路徑；先放自己夾裡，第二個人要用才搬到公用的 spec 樹（`aos-spec/<path>`），搬了舊路徑的引用會斷，所以最好在別人引用前搬。sol4 寫、opus 審（退回一處順手改的表格字、把句子併回一段一行）；spec 檢查器過。

**第三條（繼承：先符合舊的再加，只能加不能減）沒寫**，等規劃：它跟介面版號綁在一起（`proto9/spec/base/main.md`「Interface」：改意思開新位址、`<name>-x.y.z`），v1.1、v1.2-yy 這種升級與變體要一起想。

### 3 孤兒 proc 的邊緣測試

`proto9/test/misc/p-orphan.sh` 加四項（只加測試、沒改程式），補 [orphan-1222](../orphan-1222/README.md)「實作」說沒有自動測試的四件。新開一支會在自己根上開 `.sock` 的 proc，kill -9 k1 後改名冊再起 k1：

- `fake-boot-id`：開機 id 改掉 → 不認回，記 sleeping、ls 沒有 pid、log 有 did not wake、start 不起第二支；再存一次檔確認名冊的 pid 真的丟了。
- `reused-pid`：開始時間改掉（像 pid 被別人重用）→ 不認回，同上。
- `sock-only`：拿掉 pid、開始時間、開機 id（舊名冊）→ 只靠 `.sock` 認得：記 sleeping，start、kill、rm --kill 都退 1、不改名冊、不刪夾。
- `if-since-taken-back`：認回的 proc，`kill --if-since` 給錯的時間退 1（since differs）、什麼都不改；給對的才停掉、by kill。

sol5 寫、opus 審。驗：scratch 安裝（`~/aos/scratch/tails3-1222/home`，HEAD 工作樹）跑 p-orphan.sh 9 次，8 次 27 過 0 不過（含 2 次把 8 顆 CPU 跑滿）；**1 次 25 過 2 不過**，那時另一條線（test-flake-1222）正拿 fulltest 鎖跑整套、負載高，輸出沒留下、不知道是哪兩項，之後重跑 8 次都綠，重現不出來。沒找到真的錯；若 audit-misc 再看到 p-orphan 不穩，先看是不是這四項。沒跑整套與 fit。

## 留給下一個 session

- 中文樹的空夾 `proto9/spec-zh/cost/claim/`（見第 1 件），與 spec-zh 刪頁不刪空夾。
- 「新定義」第三條（繼承）等規劃，跟介面版號一起。
- p-orphan 那一次 2 項不過沒重現（見第 3 件）。
- orphan-1222「實作」裡其餘的（`left` 只在記憶體、看門狗、Popen 後存檔前那一瞬間）照舊沒做。

## 他的話

- 「中文版規範跟上」「「新定義」前兩條寫進引用頁」「孤兒 proc 的邊緣測試」（12-22 在 alt 畫面的選項）。
