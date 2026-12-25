# resources — 獨佔資源的鎖（螢幕、鍵鼠、主工作樹、裝置）

← [skills](../../skills/index.md)

實體／獨佔資源的使用權由**頂層 agent（調度者）分配**，其他 agent 要用先申請鎖。搶資源**不會報錯**，只會讓兩邊的觀測都不可信——所以鎖是**強制的，不是禮貌**。

**何時用**：實際驅動或觀看桌面（送鍵、點滑鼠、截圖、開 GUI、headful 瀏覽器），或獨佔某個執行中的程式、某台裝置、**主工作樹的 commit 權**。
headful 瀏覽器自動化**即使不注入鍵鼠**，仍會開可見視窗佔住螢幕，**所以照樣要取桌面鎖**。
**何時不用**：純運算、讀寫檔、編譯、跑測試、寫文件——一律不取鎖。CPU 這類不可鎖的共享資源改用限流（見下）。

## Done when

- 收工時 `ls ~/shared_agent_locks/ .lock/ 2>/dev/null` 沒有鎖目錄（鎖都釋放了）。
- 下方資源表每列的「鎖路徑」與「取得順序」非空。

## 流程

### 取得

`mkdir` 是原子操作，用它當鎖：

```sh
LOCK=<鎖路徑，見下表>
mkdir -p "$(dirname "$LOCK")"
mkdir "$LOCK" 2>/dev/null \
  && echo "$(date -Is) <我是誰> <用途與預估時長>" > "$LOCK/owner" \
  && echo ACQUIRED \
  || { echo BUSY; cat "$LOCK/owner"; }
```

`BUSY` 就**別做**那件事——去做不需鎖的部分，或寄信給上游說卡住（見 [inbox](../../skills/inbox/node.json)）。

### 釋放

**先讀 `owner` 確認是自己的**，再刪；不是自己的鎖絕不強拆。

```sh
grep -q '<我是誰>' "$LOCK/owner" && rm -rf "$LOCK"
```

用完立刻放。事情做完但鎖還在，等於整條線被你擋住。

### 多個鎖：順序固定

**取得依外層→內層，釋放反序。** 兩個 agent 用相反順序拿就死鎖。外層＝範圍大的（桌面／螢幕），內層＝範圍小的（某支程式、某個工作樹）。順序寫死在下表，不臨場判斷。

### 不可鎖的共享資源：限流

CPU、網路頻寬鎖不了，改**限流**：重運算（含 `python3 install.py`、`make -C proto8/cpp`）一律 `nice -n 19 <指令>`。**用到 80% 是上限不是目標**——這是使用者的機器，不是機房，跑得完就好，使用者在電腦前時尤其留餘裕。限流**按行程樹**（從自己啟動的 PID 往下），不要按名稱掃，會打到別人的實例。

## 資源登記表

| 資源 | 鎖路徑 | 取得順序 | 誰會搶 | 備註 |
|------|--------|---------|--------|------|
| 螢幕／鍵鼠 | `~/shared_agent_locks/desktop.lock` | 1（最外）| 所有線 + 使用者本人 | 跨 repo 共用同一把 |
| 主工作樹的 commit 權（`~/repo/aos/`）| 由 `AGENTS/tools/commit-request` 自己拿（`~/.cache/aos-commit-queue/<repo 雜湊>/lock`），各線不手拿 | 2 | 本專案各隊 | 只有一個 `main`、不開 worktree；交件走 commit-request，被別條線 claim 著的檔會被擋（見 [aos-teams/07](../../skills/plan-design/SKILL.md)）|
| 本機 LM Studio（`localhost:1234`）| `~/shared_agent_locks/lmstudio.lock` | 2 | 要真模型實測的線 | 一次只能載一個模型，換模型前先 unload 舊的；**他打遊戲時 GPU 歸他，連碰都不准**（見 [dev-env](../deploy/index.md)「模型端點」）|
| CPU | （不鎖）| — | 全部 | 用 `nice -n 19` 限流；並行 build 別超過兩個 |

## 收工檢查

1. `ls ~/shared_agent_locks/ .lock/ 2>/dev/null` 沒有鎖目錄。
2. 沒有自己起的殘留行程（用 `ps -eo comm= | grep -x <名稱>` 比對 `comm`，別用 `pgrep -f <名稱>`——命令列裡就有那個字串，會匹配到檢查自己）。
3. 動過的共用設定回到原狀。
4. **鎖路徑指向的目錄若被刪掉，「已釋放」檢查會恆真**——鎖目錄搬家或被清掉時要同步改檢查，否則你在檢查一個不存在的路徑。

## 交接

- 資源被別人佔住、等得太久 → 寄信給上游說卡住（[inbox](../../skills/inbox/node.json)）。
- 要使用者親自讓出鍵鼠／實機操作 → 當場問他，不在就只記進度（見 [common/user.md](../../user.md)；進度記在 [progress.json](../../progress.json)、標「等使用者」）。
- 哪條線可以拿哪個鎖，由交接書指定 → [dispatch](../../skills/dispatch/SKILL.md)。
