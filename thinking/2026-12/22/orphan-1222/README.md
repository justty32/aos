orphan-1222：kernel 被 kill -9 後還活著的 proc 正式調查與規劃；scratch 證實缺口比規範寫的大（名冊開著也收不到，還會在同一個根上起第二支），三方收斂成「留著、由重起的 kernel 認回當 running」與五步計畫，四題待他裁；沒有改程式或規範。

# orphan-1222

← [12-22](../README.md)｜接 [rf-talk-1222 收拾](../rf-talk-1222/cleanup.md)

他 12-22 在 alt 畫面選「kernel 被硬殺後的孤兒 proc」，要走正規調查流程。

## 結論

- **缺口是真的，而且比 `main-detail-restart.md:30` 寫的大。** 那條只講名冊關著的情形；名冊開著（預設）時，重起的 kernel 認得名字，卻把還在跑的記成 `sleeping`，`kill` 退 0 卻沒殺，`rm --kill` 會刪掉活行程的夾，隨便一次存檔就丟掉 pid，之後 `start` 在同一個根上起第二支（實驗親眼看到）。
- **建議：** 留著不殺；同一個根上重起的 kernel 用 pid、開始時間、開機 id、env 認回，記成一般的 `running`；上一層只報告，也不准刪；cgroup 以後選用；Windows 先照現在跟著 kernel 死。理由是對照他定的三條收拾規則：活著的孤兒自己是持有者，主人沒了就往上交，殺掉等於自動重做做到一半的事。
- 第 1 步（修三個錯）單獨就該做，跟方向無關。

## 他裁的（12-22 在 alt 畫面，都選推薦）

1. **kernel 被硬殺後還活著的 proc：留著。** 同一個根上重起的 kernel 用 pid、開始時間、開機 id、`AOS_PROC_SELF` 認出來，收回當 `running`；不殺、不重起。
2. **停著的 kernel proc 底下還有活的時，`rm --kill` 拒絕**：退 1、列出還活著的、什麼都不刪；要收就先 `start` 它再 `kill`。
3. **Windows 先照舊**：跟著 kernel 一起死（job object），在規範寫成平台差異。
4. 沒問的（registry 關著）照 plan.md 的建議、同一個精神：不認回、不殺，只在 log 列出還活著的，有活行程的夾不刪。

實作是線 orphan-impl-1222：照 plan.md 第 1～4 步，一步一個 commit；第 5 步（cgroup）以後再做。argon 的兩處照留：對停著的 proc `kill` 意思不變；不記「要起了」。

## 實作（線 orphan-impl-1222，12-22 下午）

| 步 | commit | 狀態 |
|---|---|---|
| 1 修三個錯 | a26ae93c4 | 做完：pid、開始時間、開機 id 跨存檔留著；舊行程活著時 kill、rm --kill 拒絕 |
| 2 重起時認回 | fd9b74225 | 做完：對上的收回當 running（pidfd），自己結束記 by self、不寫 exit |
| 3 上一層 | 35326eee3 | 做完：下一層 kernel 結束時 log 列出底下活的；rm --kill 底下有活的就拒絕 |
| 4 小洞 | 本步 | 做完：registry 關著時 log 列出；kill 的 SIGKILL 用 killtree |
| 5 cgroup | — | 沒做（他說以後） |

測試 `proto9/test/misc/p-orphan.sh`（audit-misc 自動跑，23 項）。每步驗過 kernel 宣告測試、kernel-race、p-watch、p-top、p-fork；第 4 步另跑 audit-misc、ns-exec-link、ns-sock、ns-proc、base-fixes 共 677 過 0 不過。沒跑 fit 與整套（fulltest 鎖那時被 test-flake-1222 佔著）。

還沒做、留給下一個 session：
- 活樹還沒換版（窗口換版後新行為才上線）。
- （做完）四個邊緣測試：假的開機 id、pid 被重用、`--if-since` 對認回的 proc、只靠 `.sock` 認得出的舊行程，在 tails3-1222（91bacbb68）。
- （做完）認回的那支結束後根上還有活的（`left`），原本只記在記憶體，現在記進名冊，見 [code-tails-1223](../../23/code-tails-1223/README.md)。
- （做完）看門狗：認回的那支自己結束時沒有 `exit`，原本判成 left；他 12-23 裁「當成掛了、照樣重起」，見 [code-tails-1223](../../23/code-tails-1223/README.md)。
- plan.md「延後的」：Popen 後、存檔前被殺的那一瞬間，照 argon 不做。

## 檔

| 檔 | 內容 |
|---|---|
| [plan.md](plan.md) | 建議、理由、三個錯、五步、要他裁的四題、順帶看到的 |
| [work/facts.md](work/facts.md) | 實驗步驟與結果、kernel 怎麼記 proc、可借的、這台的環境 |
| [work/options.md](work/options.md) | A 認回、B 上一層收養、C 殺掉、D cgroup 圍住，各自的前例與代價 |
| [work/fable-r1.md](work/fable-r1.md)、[work/astra-r1.md](work/astra-r1.md) | 第一輪各自的稿 |
| [work/fable-r2.md](work/fable-r2.md)、[work/astra-r2.md](work/astra-r2.md) | 第二輪互回 |
| [work/argon.md](work/argon.md) | argon 的短審與我怎麼收 |

## 做法

- 事實：scratch（HEAD 140bae837）起一層 kernel 套一層 kernel，裡面跑一支長行程，`kill -9` 中間那層再起，腳本與輸出在 `~/aos/scratch/orphan-1222/exp/`（不進 repo）；收尾 `scratch down` 與 pgrep 對過，自己起的都收了。
- 設計：fable、astra 各一輪，再互回一次；argon 一則短審；opus 主持、寫 plan.md。三方都沒有 shell，只讀檔。

## 他的話

- 「kernel 被硬殺後的孤兒 proc」（12-22 在 alt 畫面的選項）；「都走正規調查與實作流程」。
