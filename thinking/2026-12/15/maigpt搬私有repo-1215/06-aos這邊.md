aos 這邊怎麼收：用 commit-request 交哪幾筆、刪哪些、改哪些字、speccheck 怎麼對、install 與 `$AOS_HOME` 有沒有要動（已照 09 審查改）。

← [入口](README.md)｜範圍：[01](01-範圍-搬與改字.md)、[02](02-範圍-留的.md)

## 一、交件（線 `maigpt-move-1215`；兩筆）

T2 之後先 `claim` 下面全部的檔（被別條線 claim 著就停，回報窗口）。**先有新家再拆舊家**：aos-maigpt 第一筆 commit 做完、`cmp` 與 mode 都對了，才交 aos 這兩筆。

**第一筆：先把 W 那半的說明補進 aos**（還沒刪任何檔）

```
commit-request submit --line maigpt-move-1215 \
  --files proto9/experiments/agent-1207/README.md proto9/experiments/agent-1207/wcreload.py \
  --msg-file <訊息檔>
```

內容：agent-1207 README 的起 W 做法、「W 跟分頁之間的協定」一節與 U3（從 maigpt README 抄 W 這半，不帶頁面 DOM 的字）；`wcreload.py` 那列與它的檔頭改指 aos-maigpt 的 `notes/20…`、`21…`；「頁面那半在 maigpt-1209」改成「在私有 repo `aos-maigpt`」。分開交是為了讓「抄過來的協定」跟「刪掉原處」在歷史裡各自查得到。

**第二筆：刪與改指路**

```
commit-request submit --line maigpt-move-1215 \
  --rm proto9/experiments/maigpt-1209/README.md proto9/experiments/maigpt-1209/maigpt.user.js \
       proto9/experiments/maigpt-1209/maigpt-loader.user.js proto9/experiments/maigpt-1209/deploy \
       proto9/experiments/maigpt-1209/only-from-hook proto9/experiments/maigpt-1209/真頁面DOM-1209.md \
       wf/ws/cmain/p9-wca-1214/18-真頁面第二回單.md wf/ws/cmain/p9-wca-1214/19-真頁面第二回.md \
       wf/ws/cmain/p9-wca-1214/20-計畫-免重貼腳本.md wf/ws/cmain/p9-wca-1214/21-審查-免重貼腳本.md \
       wf/ws/cmain/p9-wca-1214/22-施工-耐摔與載入殼.md \
  --files proto9/README.md wf/ws/cmain/p9-wca-1214/17-施工-真頁面後要改的.md wf/workflows/common/user.md \
  --op '{"op":"progress_upsert","key":"wca-real-page",…}' \
  --msg-file <訊息檔>
```

- `--rm` 照 S 裡實際有的檔（22 的檔名、有沒有 23 以後的頁面紀錄，以 wca 線交接時報的為準）；自己先從工作樹刪掉，未追蹤的 `__pycache__/` 直接刪。
- 交之前 `git diff -- <各檔>` 只有自己的字。
- commit 訊息：做了什麼（搬到私有 repo `aos-maigpt`、aos 留一行、改了哪幾處指路）、aos-maigpt 第一筆的雜湊、原話出處（12-15「wca中，maigpt相關的東西，都放在公司本機…」與選項框「搬走，從 aos 刪掉」）、線名、trailer。守常設那條（主機名、網址、公司名、對話內容不寫）。
- 刪檔的授權：他 12-15 選項框「搬走，從 aos 刪掉」；`--rm` 照規矩卡先跟窗口確認一次（任務書裡就是停下來等的那一步）。

## 二、speccheck 改前改後要一樣

`speccheck` 會掃 proto9 底下的條號引用，maigpt README 也在範圍內；這次第一筆還往 agent-1207 README 加了一節。12-15 上午的工作樹是 errors 5、warnings 87，出自 maigpt-1209 的 0 筆。

1. 動手前在乾淨複本（`git archive HEAD` 抄出來）跑 `proto9/tool/speccheck/speccheck --json`，存起來；
2. 兩筆都交完，在新的乾淨複本再跑一次；
3. `counts` 一樣、`issues` 去掉行號那欄後逐筆一樣。不一樣就停：多出來的多半是抄進 agent-1207 README 的字引到了條號（例如「第11條」），把引法改成不帶條號或照實引對。

合併整理線若還在動 `proto9/iface`，兩次要在同一條線的 HEAD 上比，不跟它交錯。

## 三、install 與 `$AOS_HOME`

- 不改 install；搬家不換版、不碰活樹與 W。
- `wcreload.py` 只改檔頭註解；裝出去那份下次換版才跟上，不為這個換版。它進 `$AOS_HOME` 要先問他，是窗口的事（[02](02-範圍-留的.md) 第三節）。
