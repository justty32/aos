這份筆記記錄 agent 分支五頁（hook、hook-tool、park、timeout、ext）test/ 檢查的配置、沒納入的規則、實測時間與證明。

## 檔案與配置

- `proto9/spec/agent/test/`：`hook`、`hook-tool`、`park`、`timeout`、`ext` 各 .json＋.sh，共用 `branch-check.sh`（守門、復原、輔助函式）。agent-main 的檔沒動。
- `proto9/test/fit/tree-test-agent-branch.sh` 建兩隻私有 fsm-text agent（全 fake-llm、各有本機輔助程式 helper）：
  `ab-agent`（hook、hook-tool、park）、`ab-agent2`（timeout、ext）；`tests-agent-branch.tsv` 兩列，spec 都是 `agent`。
- 原稿只有一隻，整格 9.9 s 貼著 10 s 線；shell 階段拆成兩隻（`setup_branch [AB|AB2]` 依檔名挑物件），每格 4–6 s。
- 不是自己那隻的檔，過了 `agent status` 探測就 exit 0。agent-main 的六檔在 ab-agent、ab-agent2 上也都 exit 0；反過來我的五檔在 am-* 上也 exit 0。
- 輔助程式 helper 與 started 記錄在各自的 `<work>/ab-agent*-work`，不寫來源與活樹。

## 實測（scratch w2-ab，`fit-test.sh --spec agent`）

- 安靜時（負載 2）：ab-agent 6.3 s、ab-agent2 4.5 s（另 am-main 5.9、am-branch 2.6、am-llm 4.4）；281 過 0 不過。
- 單檔 wall / CPU（user+sys，負載 8–14 下量）：hook 5.8 / 3.7、hook-tool 4.9 / 2.5、park 3.4 / 2.0、timeout 3.3 / 1.8、ext 5.4 / 4.2。
- 負載 13 時整輪也 281 過 0 不過，但格時間 19.4 / 14.7 s（am-main 也 10.6 s，是機器忙不是檔慢）。
- 沒有砍檢查；每個要求 ≤2.5 s（timeout 6 s 限內）；`timeout_ms` 8000。

## 改了什麼

- 拆兩隻物件（見上）：把 tree 改成 `ab_build` 函式，`branch-check.sh:setup_branch` 吃前綴。其餘草稿全部照原樣跑通，未改規則內容。
- 拆的原因：只有一隻時五檔合計 ≈9.2 s，整格 9.9 s，沒有餘裕。

## 證明

- 五檔都在 folder、stopped、裸 proc 上第一步（probe: agent status failed）退 1；在 am-main/am-branch/am-llm 與另一隻 ab 物件上退 0（跳過）。
- 注入失敗（每檔在 hook／模型／工具／ext 都改過之後插 `fail`）：hook 在 say 前（hook 與一個將被刪的 hook 已註冊）；hook-tool 在第一次 ask 前；
  park 在 `ctl retry` 前（背景 listen 與兩個 parked 回合還在）；timeout 在 `llm timeout 4` 前（模型與 0.75 s 限時已改）；ext 在 `ext rm tools-call` 前（背景工具呼叫抓著）。
  之後 status、history、hook ls -a、tools ls、llm、llm timeout、兩層 ext ls、兩份 meta.json 的 md5 都與注入前相同；整檔重跑退 0。證據資料夾留在 work/ab-agent*-work/decl-test-*。

## 不合規範／沒查

- 沒有實作與規範不合的檢查被砍；原稿記的兩處（ctl.md:42 的 `cancelled …` 前綴 error:、detail.md:104 blocked 的文字）沒有納入斷言。
- 沒查：重啟／睡眠、來源 one-shot、雙域 hook 撞名、排隊時 done 的 pending、工具無法啟動與其他擴充的限時、CLI 轉接器。
- scratch 完整建置幾次卡在別線 builder 的 `eca-kernel take`、`agent timer add`（req 不回），殺掉那條 req 即繼續，不屬本線。
