← [入口](SKILL.md)｜涵蓋：流程 ／ 踩過的坑 ／ 交接

## 流程

角色分工：**調度者**只盤點、寫交接書、核驗、修跨資料夾／跨 repo 的連結；**實作線**（一個或多個工人）分類、切批、逐批驗收。線**不得**進交接書範圍以外的資料夾或 repo。線可以再分一層：一個範圍一條**管理線**，管理線再派**工人**（簡報範本 [manager-brief.md](manager-brief.md)）。

1. **盤點（調度者）**：
   ```bash
   find . -path ./.git -prune -o -type f -print | sed 's|/[^/]*$||' | sort | uniq -c | sort -rn | head   # 哪個資料夾擠
   find <dir> -maxdepth 1 -type f -printf '%s %f\n' | sort -rn | head                                    # 哪個檔肥
   find <dir> -type f -size -1024c | sed 's|/[^/]*$||' | sort | uniq -c | sort -rn                       # 哪個資料夾小檔太多
   python3 AGENTS/tools/tidy/find_big_lists.py --min 1024 <dir>                                                       # 哪個表／清單超標（含 links=N / linked= 判斷是不是連結表）
   git log --since=<兩週前日期> --oneline -- <檔>                                                          # 哪個檔沒人動（封存候選）
   grep -rlE --include='*.md' '<dir>/' <其他資料夾…> | wc -l                                                # 入站連結量：誰在依賴這個資料夾
   python3 AGENTS/tools/tidy/find_big_lists.py --links-only <dir>                                                      # 哪個連結表 > 10 條，要人判斷該留 md 還是抽資料檔
   ```
   把病灶寫成編號清單，直接放進交接書；不要讓線自己找範圍。
<!-- wf-nav -->
2. **交接書**固定寫：分類方案（類別數 5–7，一張表列每類收什麼）、**檔名一律不改**（外部連結靠檔名對映修）、一律搬檔不複製（`mv`，交件時舊路徑列 `--rm`、新路徑列 `--files`）、每個子資料夾要 README、封存規則與六條原則、禁區（不 commit／不進交接書以外的範圍／不刪／不碰 kernel 檔與 `AGENTS.md` 實質內容）、**固定條數**的驗收命令、報告要附 `moves.tsv`。
3. **線跑**：按檔案性質選 A／B 拆法（見 [common/data-files.md](../../library/wf-table/contract.md)：A 法把同質大表抽成資料檔並在 md 端留摘要、對帳列數；B 法把過長散文按語意拆進同名資料夾，原路徑保留當入口）；共通：走 `AGENTS/tools/commit-request`、不 `git add`：搬檔用 `mv`，新路徑放 `--files`、舊路徑放 `--rm`（agent 的權限模式可能不讓跑帶 `--rm` 的指令，那就寄任務書指定的回報對象請它上交，可能要使用者親手跑），用法見 [aos-teams/07](../plan-design/SKILL.md)；不留副本，不改內容實質，不重新判定任何狀態。多批可平行（各批只動自己範圍內的檔）。
   **內容精簡另開一條線**、跟搬檔拆檔分開 commit，照 [content-trim](content-trim.md) 做；它刪歷史但不改現行結論。
4. **核驗（調度者）**：不信報告，自己跑一次 Done when 的命令；看 `git diff --cached --name-status -M` 確認是 R（rename）不是 D+A（走 commit-request 的話看 commit 後的 `git show --name-status -M <雜湊>`）；`archive/` 與 `AGENTS.md` 若被動到，只准是連結路徑那種修改。
5. **搬檔後修連結**：用各批的 `moves.tsv` 跑 `AGENTS/tools/tidy/fix_moved_links.py`（先 dry-run 再 `--apply`；它跳過 code fence、解析相對路徑後重算）。**指向被封存檔的連結不重寫**——照第 1 條原則拿掉。跨資料夾／跨 repo 的壞連結留給調度者收尾。
6. **收尾**：確認 Done when 全過，commit 由使用者或調度者決定。

## 踩過的坑

整理與拆檔實際踩過的坑集中在 public 的 [整理與拆檔](pitfalls.md)（坑只留 public 一處，使用者 11-17 待裁網頁 wf-7 a）；動手前先讀一遍。

## 交接

- 完成後 → 若整理揭露了要裁示的事，當場問他，不在就只記進度（見 [common/user.md](../../user.md)；進度記在 [progress.json](../../progress.json)、標「等使用者」）。
- 每輪整理的報告（含 `moves.tsv`、驗證輸出）→ 寫進當天的 `thinking/<月>/<日>/`（使用者 11-17 待裁網頁 wf-5ii 選 a）。
