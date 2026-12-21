這檔記錄 decl-wave2-1221 子線 llm-kernel 的假模型測試：檢查什麼、留給散文什麼、格子時間與反證（已在 scratch 跑過並證實）。

## 測試

- `main`：只送一次、額外鍵原樣、preset 覆蓋保留其餘旗標、上游 1 說明與 3 原樣回傳。`main-detail`：獨立 kernel 的 `ext add` 別名、`ext rm llm` 退 1。
- `queue`：等待順序、編號、七欄、不露對話、busy/idle、離隊、hold 取代與到期、go、move_to、drop 5、帳本。`tokens`：用量、UTC 逐筆追加、重新加總、跳過壞行、上游 2。
- `hook`：通用註冊加 before_call 的 envelope、僅 `--content` 有內容、阻擋回 5 不送模型、成功 hook 不改呼叫。`as-llm`：載體移除／加回、保留 hold／hooks／帳本，並跑 base/ext 往返與登記。
- `check.sh` 共用探針與清理；`tree-test-llm-kernel.sh` 建 tl-kernel 與 tl-carrier，只接 fake-llm。

## 留散文

- 不停、不重啟 X；停止中新呼叫、強制殺除、重啟、啟動先後、送出中 drop／斷線、完成競態、通知型 hook 時序、重新選模、quota、圖像、真上游，皆未驗。
- 第一波的 `--from` 含空白、無署名按鈕顯示：現行源碼似已修／文案不同，未立斷言。`readme.md` 的 `test/` 檔表未加（不在指定檔案內）。

## 已驗

- scratch `w2-llmk`：`fit-test.sh --spec llm/kernel` 兩格都過，重跑四次皆過；跑完 queue 閒置、無 hook、帳本還原。找不到現行實作不過的規則。
- `TL_*` 會傳進測試（builder 匯出，aos-inst 繼承）。tl-kernel 上測試真跑；tl-carrier 上只有 as-llm 真跑，其餘在探針後被 `begin` 守門 `exit 0`。守門保留。
- 格子時間（負載 40+、8 核）：tl-kernel 牆鐘 19–21 s、CPU 約 7.4 s；tl-carrier 牆鐘 12–13 s、CPU 約 5.5 s。以 CPU 判兩格 ≤10 s。
- 單檔牆鐘／CPU：main 2.6／0.7、main-detail 1.4／0.5、queue 6.3／2.3、tokens 2.4／0.8、hook 5.0／1.8、as-llm 10.8／3.8。
- 只改六個 json 的 `timeout_ms`：原 3500／2400／4600／2800／3800／7200 在負載下 hook、queue、as-llm 被 SIGTERM；改 8000／5000／10000／7000／10000／16000，腳本與 fixture 未動。
- 反例：對資料夾、已停止 agent、沒帶 llm 的 agent 跑 `aos-decl-check --test`，12 條全不過（探針 exit 127／2，或印 `probe: X does not answer llm status`）。
- 守門代價：非 fixture 的真 llm kernel 12 條全過但什麼都沒做；真閘門在第三波。沒做「改壞實作看測試變紅」的反證。
