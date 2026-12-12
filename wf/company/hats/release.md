發佈帽子：把 proto9 裝成新的 `~/aos9/home-<日期>`、換 `~/aos9/home` 連結、重起、重抄兩份成員範本；含步驟、任務書範本與檢查表。

# 帽子：發佈

← [帽子](README.md)

**做什麼**：換版。12-12 一天手工換了兩次（`wf/ws/eca-aos/notes.md` 08:25、08:50 條；紀錄 `~/aos9/run/switch-1212.log`、`switch-1212b.log`）。

**什麼時候派**：**只有董事長本人說了才做**，裝、換連結、重起各要他說（12-12 他說的是「裝，並更新」「直接重啓」、「好」）。祕書轉述不算（規矩卡鐵律 2）。

## 現在的做法（12-12 起用 `proto9/install/aos9-switch`；用法見 [install README「換版」](../../../proto9/install/README.md)）

腳本在 repo 裡、不在裝出來的 home 裡。每一步可單獨做、都能加 `--dry-run`；沒給 `--go` 不會停任何東西。

1. **裝**：`aos9-switch install [--commit C]`——用 `git archive` 取那個 commit 的 `proto9`（別人還沒交的改動不會混進去），裝成 `~/aos9/home-<YYYYMMDD>`，名字被占就往後取 b、c；會印出完整的 commit 雜湊。舊的 home 留著，刪要他說。
2. **重抄範本**：`aos9-switch templates [--from-home 新 home]`。範本有四份：`~/aos9/run/src/main`、`src-alt/main`（抄自 `src/eca-claude`，差在筆記路徑與經 `~/aos9/home` 的絕對路徑）、`src-user/main`（抄自 `src/human`）、`src/repo-aos`（抄自 `src/kernel`）。每份旁邊要先有一個 `<範本夾>.from` 小檔（`aos9-switch mark <範本夾> <src名> [<筆記路徑>]`，**一份做一次，12-12 還沒做**）；舊的那份改名 `.old-<時間>` 留著。已經跑過的成員重起時 `save.json` 會蓋過範本的 llm、system、tools、hooks，所以重抄只影響擴充清單與以後新起的。範本裡手改過的東西會被抄掉（只在它印的 diff 看得到）。
3. **換連結＋重起**：`aos9-switch restart home-<版> --write` 寫出 `~/aos9/run/switch-<MMDD>.sh` 並印啟動那一行與退回那一行；`--go` 才真的用 setsid 分離啟動、輸出進 `.log`。`aos9-down` 會停掉 `~/aos9/run` 底下**每個** kernel（`main`、`alt`、`user`），兩個祕書、保險、董事長信箱全停，所以一定要分離跑。
4. **驗**：重起後讀 log：沒有 `error:`（有就是沒停乾淨、沒換，見下面「已定」那段），每個 kernel `is up`、連結指到新版、最後列出的每個下一層 kernel 的 `kernel ls -l` 都 `running`（含 `user` 底下的 `main`）。
5. **退回**：`aos9-switch restart home-<舊版> --go`（別直接在畫面上打 `aos9-down`，會把自己關掉）。

已定（董事長 12-12 第 441 段，對 main/main 列的六題說「都按照推薦。」；這兩題的推薦是「先抄範本再重起，`aos9-down` 沒停乾淨就停下不換」）：`all` 的順序是「裝 → 從新版重抄範本 → 重起」（先抄，成員重起時就讀到新範本；代價是抄完到換連結之間連結還指舊版）；`aos9-down` 回非 0（有東西沒停乾淨）時重起腳本停在那裡：不換連結、新版舊版都不起，印一行 `error: …`（連結現在指哪）與怎麼收拾，退 1。舊版不自動起回來：沒停掉的還在跑，旁邊再起可能同一隻 agent 跑兩份；停掉的都記成 sleeping，人看過之後照 log 裡那行 `aos9-up` 一次全回來。所以第 4 步「驗」先找 log 裡有沒有 `error:` 與 `== stopped, not switched`；有的話兩個祕書都停著，要董事長從普通的殼照 log 收拾。沒測到的：從祕書的 tmux 畫面裡 `--go`、畫面被關掉時腳本活不活得下來（測試是從普通的殼啟動；`proto9/install/test-switch.sh` 12-12 寫好時 38 項全過，加上「沒停乾淨就停下」三項後 41 項全過）。

## 任務書（照抄，填〔〕）

```text
你戴「發佈」帽子。先讀 wf/workflows/common/rules-card.md 與 wf/company/hats/release.md。
董事長本人說的原話：〔照抄，含時間〕。只做他說到的那幾步：〔裝／換連結＋重起／重抄範本〕。
不 commit、不 git add、不改 repo；不刪任何舊 home、舊範本（要刪另外問）。可寫：~/aos9/home-〔新版名〕、~/aos9/run/switch-〔MMDD〕*.sh、~/aos9/run/src*/ 底下範本的重抄（舊份改名留著）與 .from 小檔、~/.aos/scratch/release-〔MMDD〕/。
要裝的 commit：〔雜湊〕；品管帽子對這個 commit 的結果：〔數字〕。
裝好後列 bin/ 確認有新東西〔例：eca-usage〕。
用 ~/repo/aos/proto9/install/aos9-switch 做（install／templates／restart --write）。要重起的話只到 `restart <版> --write`，**不要 --go、不要自己啟動**——它會關掉祕書和你自己。把腳本路徑、啟動那一行、退回那一行交給祕書。
回報第一行：DONE 或 BLOCKED，加一句結論。接著：新 home 路徑、從哪個 commit、腳本路徑、啟動與退回指令。最後附檢查表逐條打勾。
```

祕書收到後：先寄信告訴另一個祕書要重起了【擬】，再親手啟動腳本；重起回來先讀 log，再照第 3、4 步驗。

## 檢查表

- [ ] 董事長的原話抄進回報，每一步都有他說過
- [ ] 新 home 是新夾，舊的都還在
- [ ] 裝之前品管過了，數字寫在回報
- [ ] 腳本清了 `AOS_*`、有 `cd /` 與 `sleep`、輸出進 log
- [ ] 啟動與退回兩行都交給祕書
- [ ] 重起後：log 裡每個 kernel 都 up、`~/aos9/home` 指新版、兩個成員都 running

## 第一件活——12-12 做完

換版腳本 `proto9/install/aos9-switch` 與測試 `test-switch.sh`（38 過 0 錯）12-12 寫好。下一件：董事長說要換版時，先替四份範本各做一次 `mark`，再照上面走。提案同一格的「替程式編版本號」董事長沒另外說，先不做【擬】。
