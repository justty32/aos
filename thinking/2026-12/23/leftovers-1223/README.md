leftovers-1223：昨天（12-22）留下的：成本兩個小錯修好（錢的 basis 只收 api、型別檢查照規範給每支程式 5 秒），其餘整理成六題等他裁，看「給他看」。

# leftovers-1223

← [12-23](../README.md)｜給他看：[給他看.md](給他看.md)，圖版在桌面 `aos-待裁/leftovers-1223.html`（不進 repo）

## 修了的（夜班審查 12-22 的 C4、C7）

- **C4**：`cost.money/v1` 的 `basis` 寫 `"cash"` 或 `null`，原本加、減、合併、比大小都收，只有 `.scalar`、`.convert` 擋。型別描述的標籤欄位多一個選填的 `enum`（照 JSON Schema 的字），錢的 `basis` 列 `["api"]`，不在列上的一律 `invalid`，訊息寫出准的值。
- **C7**：十二支成本檢查原本給每支程式 1 秒，規範是 5 秒；改成直接用程式庫的預設值。
  - 整支檢查仍有 `base/decl` 的 2 秒上限，所以跑 3 秒的程式合規範、卻過不了檢查；`cost/type/main-detail.md` 補一句寫明樣本要在上限內跑完。
  - 5 秒比 2 秒長，卡住的程式會比檢查活得久；所以檢查被叫停時，會先把正在跑的那支收掉。
- `aos_stat.py` 超過 24 KB，把型別描述的讀與檢查搬到 `aos_stat_type.py`，叫法不變。

## 沒修、要他裁的

夜班審查的 B2、C2 在現在的程式都還在（`attention_fwd.py` 的 `is_receipt`、`llmkstat.py` 的 `epoch`），改的是規則，列成第 1、3 題。第 2 題（看門狗不顧認回來又當掉的服務）是從 [orphan-1222](../../22/orphan-1222/README.md)「還沒做」撿的，看過現在的 `aos-watch` 與公司的政策檔，洞還在。第 4、5 題來自 Duet 的繼承第二意見，第 6 題來自 [test-flake-1222](../../22/test-flake-1222/README.md)。

## 昨天寫「等他裁」、其實已經答過的

| 線 | 結果 |
|---|---|
| watch-live-prep-1222 | D1～D4 他 12-22 裁了；D5 照推薦先不做；看門狗已在跑 |
| user-to-win-1222 | W1 做網頁、W2 不做、W3 歸 comp-wsl |
| user-web-1222 | M1 先唯讀、M2 名字與埠照舊 |
| orphan-1222 | 三題都選推薦，第 1～4 步做完，cgroup 他說以後 |
| resource-framework-1222、resource-futures-1222 | U1～U3 與八題都裁了 |
| newcomer-r5-1222、readme-k2-1222 | 不裝檢查指令；英文 README 等公開 repo 開了再用 |
| eca-sleep-1222 | 選丁，先放著 |
| spec-zh-fill-1222、spec-zh-tool-1222 | check 已放寬；跨頁標題做成只報告的 `titles`（aa48b16be） |
| test-flake-1222 第三點 | 兩條最慢的檢查 Duet 改便宜了（ae667c65e） |

沒列成題的小事：pointer-sock-1222 的「通行碼被拒時信放進待收夾」照舊，要改再說。
