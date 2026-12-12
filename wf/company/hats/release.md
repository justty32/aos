發佈帽子：把 proto9 裝成新的 `~/aos9/home-<日期>`、換 `~/aos9/home` 連結、重起、重抄兩份成員範本；含步驟、任務書範本與檢查表。

# 帽子：發佈

← [帽子](README.md)

**做什麼**：換版。12-12 一天手工換了兩次（`wf/ws/eca-aos/notes.md` 08:25、08:50 條；紀錄 `~/aos9/run/switch-1212.log`、`switch-1212b.log`）。

**什麼時候派**：**只有董事長本人說了才做**，裝、換連結、重起各要他說（12-12 他說的是「裝，並更新」「直接重啓」、「好」）。祕書轉述不算（規矩卡鐵律 2）。

## 現在的做法（12-12 實際做過的）

1. **裝**：`proto9/install/install [--notes PATH] <dest>`，dest 要是不存在或空的夾，會整棵抄過去、不連回 repo（檔頭）。命名 `~/aos9/home-<YYYYMMDD>`，同一天第二次加 `b`。12-12 從哪個 commit 裝有記（`96d7fb07e`、`437a49fbb`），完整指令沒記下來。【擬】從 `git archive <commit> proto9` 抄出的副本跑 install（install 只用到 `proto9/`，查過），別人還沒交的改動才不會混進去。舊的 home 留著，刪要他說。
2. **換連結＋重起**：寫一支一次性腳本 `~/aos9/run/switch-<MMDD>[b].sh`，照 `switch-1212b.sh`：設 `AOS_HOME=$HOME/aos9/home`、PATH 加 `~/aos9/home/bin`、`AOS9_CWD=$HOME/repo/aos`，清掉其他 `AOS_*`，`cd /; sleep 3`，然後 `aos9-down` → `ln -sfn home-<新版> ~/aos9/home` → `aos9-up`，輸出寫 `.log`。
   - 為什麼要分離出去跑：`aos9-down` 會停掉 `~/aos9/run` 底下**每個** kernel（`main`、`alt`），兩個祕書和保險的畫面全關（notes 08:25「這會關掉我自己的畫面」）。12-12 怎麼讓它脫離畫面沒記下來；【擬】`setsid -f bash <腳本> > <log> 2>&1 < /dev/null`。
3. **驗**：重起後先看 log：每個 kernel 都 `is up`、`kernel ls -l` 都 `running`、連結指到新版。成員在下一層，要另外看：`~/aos9/home/bin/aos req ~/aos9/run/main/kernel/procs/repo-aos kernel ls -l`（`alt` 同）【擬，指令照 `aos9-up` 第 91 行，沒實跑】。
4. **重抄範本**：成員的範本 `~/aos9/run/src/main`、`~/aos9/run/src-alt/main` 的 `agent/`、`eca/` 等是抄來的，不跟新版走（手冊第 0 節）。實測它們跟 `~/aos9/home/src/eca-claude` 只差：`notes_path` 與 `agent/system.md` 第 5 行的筆記路徑（`wf/ws/main/notes.md`／`wf/ws/alt/notes.md`）、`agent/llm` 與所有連結改成經 `~/aos9/home` 的絕對路徑。**換版時重抄還沒實際做過**；成員醒來會不會重讀範本，沒查到。
   - 12-12 11:34 多了第三個 kernel `user`（董事長的信箱，範本 `~/aos9/run/src-user/main`，抄 `home/src/human`；手冊第 0 節）：`aos9-down`／`aos9-up` 會一起停、一起起，重起後也要看它 running，換版時這份範本一樣要重抄。
5. **退回**：`aos9-down; ln -sfn home-<舊版> ~/aos9/home; aos9-up`（notes 08:25、08:50 條）。

## 任務書（照抄，填〔〕）

```text
你戴「發佈」帽子。先讀 wf/workflows/common/rules-card.md 與 wf/company/hats/release.md。
董事長本人說的原話：〔照抄，含時間〕。只做他說到的那幾步：〔裝／換連結＋重起／重抄範本〕。
不 commit、不 git add、不改 repo；不刪任何舊 home、舊範本（要刪另外問）。可寫：~/aos9/home-〔新版名〕、~/aos9/run/switch-〔MMDD〕*.sh、~/.aos/scratch/release-〔MMDD〕/。
要裝的 commit：〔雜湊〕；品管帽子對這個 commit 的結果：〔數字〕。
裝好後列 bin/ 確認有新東西〔例：eca-usage〕。
要重起的話：寫好分離腳本，**不要自己啟動**——它會關掉祕書和你自己。把腳本路徑、啟動那一行、退回那一行交給祕書。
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

## 第一件活（提案第 3 節）

把上面第 1～5 步寫成一支腳本（裝、換連結、重起、重抄兩份範本、留 log、印退回指令），放 `proto9/install/` 【擬】，照程式慣例要有測試。提案同一格還有「替程式編版本號」，董事長沒另外說，先不做【擬】。
