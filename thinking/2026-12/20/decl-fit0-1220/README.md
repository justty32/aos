這夾是線 decl-fit0-1220（decl-all 第 0 波）的紀錄：fixture 與 harness `fit`、`fit-test` 做好、規範加 `decl/` 一列與寫 decl 的指南頁，以及第 1 波七條線的任務書。

# decl-fit0-1220：decl-all 第 0 波

← [12-20](../README.md)｜計畫 [decl-all-1220](../decl-all-1220/README.md)（[fable](../decl-all-1220/fable.md)、[review](../decl-all-1220/review.md)）｜第 1 波任務書 [wave1.md](wave1.md)

## 他的原話與裁決（照 decl-all-1220）

「說明文字和檢查可以共存。查不了的就看說明。」「就是要全0才通過」：檢查器不加任何預期退出碼的欄位；反向的規則在 require 自己的 shell 裡先探正再看碼。cost 體系已退場，這裡什麼都不為它做。

## 做了什麼

- `proto9/test/fit/`：`fit`（每份有 decl 檔的 spec × 每個 fixture 物件，八格並跑，照 `kinds-*.tsv` 比：列了的要 fits、沒列的不能 fits）、`fit-test`（列了且有 `test/*.json` 的格，一格一格跑 `--test`）。共用 `fitlib.sh`；builder `tree-*.sh`、表 `kinds-*.tsv` 照檔名撿，後面的線只加自己那兩檔，不改 `test/run` 與 harness。`tree-real-*.sh`（最便宜的真模型）只有給 `--real` 才跑，`test/run` 永遠不給。
- 核心 fixture（`tree-core.sh`）：根 kernel `root`、巢狀 kernel `kernel`、用 proclib 寫的小 proc `proc`（只有 bare 領域、沒有 ext）、fsm-text agent `agent`（llm 指到 fake-llm，從不 say；帶 timer、mail）、起了再 `ctl stop` 的 `stopped`（夾留著、沒 sock 沒 state）、空夾 `folder`。每個可選字在帶它的物件上 `need` 過（review 修正 2）。
- 規範：`spec/spec/structure.md` 加 `decl/` 一列（預設 `decl.json`，過 8 KB 才 `decl/<page>.json`）；新頁 `spec/spec/writing-decl.md`（散文旁、全 0、先探正、反向要擋、可選項＋正控制、確切文字放 envs、層級的字寫進 argv、test/ 規矩、證明）；中文三頁用 `spec-zh gen` 產。

## 驗了什麼

- `proto9/test/run` 101 過 0 不過（原有 58＋fit 33＋fit-test 10），跑兩次一樣。表的結果：agent 四份都 fits；根與巢狀 kernel fits proc、base/req、base/ext，不 fits timer；proc fits proc、base/req（不帶 ext，base/ext/main.md:11 說 ext 是可有的）；folder、stopped 什麼都不 fits。
- 突變測試（複本上）：錯列（timer 對 root）、漏列、重複物件、不存在的物件、沒 decl 的 spec、沒人 fits 的 spec，六種都被抓成 FAIL。
- 計時（review 修正 1）：交叉表 24 格 0.3 s（-P 8），開機加建 0.6 s；單格自己跑約 0.1–0.17 s。照 30 spec × 15 物件＝450 格推，就算每格 0.75 s 也約 45 s，遠低於 2 分鐘：**預設跑全表，不需要退路**（對角線＋三個近鄰那套沒做）。fit-test 一格（timer 的 late）1.2 s。

## 留著的

- `spec-zh gen` 把中文 structure.md 整頁重譯，`usage.md` 那列從「用法總表」變成「用量摘要」（譯錯；sol 與 sol-high 都這樣）；照規矩不手改，記著等下次重產。
- 第 1 波七條線的任務書在 [wave1.md](wave1.md)，分三批、一批兩三條。

## 檔

| 檔 | 是什麼 |
|---|---|
| [wave1.md](wave1.md) | 第 1 波任務書（英文）：共用部分＋七條線，派工順序 |
