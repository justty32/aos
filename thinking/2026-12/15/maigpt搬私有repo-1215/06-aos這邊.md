aos 這邊怎麼收：用 commit-request 交哪幾筆、刪哪些、改哪些字、speccheck 怎麼對、install 與 `$AOS_HOME` 有沒有要動。

← [入口](README.md)｜範圍：[01](01-範圍-搬與改字.md)、[02](02-範圍-留的.md)

## 一、交件（一筆；線名由窗口派時定，例如 `maigpt-move-施工`）

先 `claim` 下面全部的檔（被 p9-wca-1215 claim 著就等它收工、`release`）。新 repo 的第一筆 commit 做完、`cmp` 過了才交這筆（先有新家，再拆舊家）。

```
commit-request submit --line <線> \
  --rm proto9/experiments/maigpt-1209/README.md proto9/experiments/maigpt-1209/maigpt.user.js \
       proto9/experiments/maigpt-1209/only-from-hook proto9/experiments/maigpt-1209/真頁面DOM-1209.md \
       wf/ws/cmain/p9-wca-1214/18-真頁面第二回單.md wf/ws/cmain/p9-wca-1214/19-真頁面第二回.md \
       wf/ws/cmain/p9-wca-1214/20-計畫-免重貼腳本.md wf/ws/cmain/p9-wca-1214/21-審查-免重貼腳本.md \
       （12、14 照審查裁定加上；22 以後若有進了 aos 的頁面紀錄也加上） \
  --files proto9/README.md proto9/experiments/agent-1207/README.md \
          （12、14 搬時加 proto9/iface/webchat/map.md）（審查准了才加 17、user.md） \
  --op '{"op":"progress_upsert","key":"wca-real-page",…}' \
  --msg-file <訊息檔>
```

- `--rm` 的檔要自己先從工作樹刪掉；`__pycache__/` 是未追蹤的，直接刪。
- 交之前 `git diff -- <各檔>` 只有自己的字。
- commit 訊息：做了什麼（搬到私有 repo `aos-maigpt`、aos 留一行、改了哪幾處指路）、新 repo 第一筆的雜湊、使用者原話出處（12-15「wca中，maigpt相關的東西，都放在公司本機…」與選項框「搬走，從 aos 刪掉」）、線名、trailer。**不寫頁面細節**。
- 刪檔在 aos 是要授權的動作：授權來源是他 12-15 的選項框「搬走，從 aos 刪掉」；施工線照任務書，`--rm` 照規矩卡先跟派它的窗口確認一次。

## 二、改字的內容（照 01 第二節）

- `proto9/README.md`：maigpt-1209 那列換成一行指過去（只寫 repo 名 `aos-maigpt`，不寫 GitHub 網址）。
- `agent-1207/README.md` 第 57 行：起 W 的通用做法抄進來（`kernel exec`、conf 出廠值、41319；原文在 maigpt README「他本人要做的」第 1 步與埠那段），不帶 Tampermonkey、分頁、頁面的字；「頁面那半在 maigpt-1209」改成「在私有 repo `aos-maigpt`」。12 搬時第 265 行一起改。
- `wf/progress.json`：只用 `--op`，不交整檔。

## 三、speccheck 改前改後要一樣

`speccheck` 會掃 proto9 底下全部的條號引用，maigpt README 也在掃描範圍。現在（12-15 上午這份工作樹）`--json` 是 errors 5、warnings 87，其中出自 maigpt-1209 的 0 筆。做法：

1. 交件前在乾淨複本（`git archive HEAD` 抄出來）跑 `proto9/tool/speccheck/speccheck --json`，存起來；
2. 在套上這次改動的乾淨複本再跑一次；
3. 兩份的 `counts` 一樣、`issues` 逐筆一樣（去掉行號會動的那欄再比）。不一樣就停，看是哪一處的改字引了條號。

合併整理線（spec-tidy-1215）若還在搬 `proto9/iface`，改前改後兩次要在同一個 HEAD 上比，不跟它交錯。

## 四、install 與 `$AOS_HOME`

- `proto9/install/install` 只抄 `agent-1207`，從來沒裝過 maigpt-1209 的檔；這次**不改 install**。
- `~/aos9/home` 裡沒有要拿掉的（只有 `wcpage.py` 一行註解提到舊夾名，留著）；也**沒有要加的**，所以不用照 12-15「AOS_HOME裡面不要塞太多東西，塞之前要給我確認」去問他。
- 搬家不換版、不碰活樹與 W。
