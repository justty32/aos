watch-simple-1224：看門狗簡化的三個方案，等他選；推薦乙：「掛了再起」改成 kernel 裡每隻 proc 自己的一個設定，外面只剩一支小腳本問一聲、寄信（只讀程式寫的，沒跑、沒建任何東西）。

# watch-simple-1224

← [12-24](../README.md)｜他的原話：「看門狗確實可以想辦法簡化...我一時也想不到，總之先去規劃，弄幾個方案給我。」

## 看門狗真正要做的事，誰本來就知道

1. **proc 自己結束了，要不要回來**：起它的 kernel 當場就知道（退出碼、是不是被叫停）。現在是看門狗每分鐘去問 kernel、再叫 kernel 起它，繞一圈。
2. **agent 活著但不回應**：沒人知道，要有人去問一聲（送 `state` 看回不回）。只有這件真的要外面的人。
3. **在等人、停車、逾期、背景太久**：agent 自己的狀態檔寫著，`aos-top` 看得到；看門狗只是轉成信。
4. **要告訴誰**：一個收件人、一個寄件人、一封信。
5. **kernel 自己不見了**：下層 kernel 是上層的 proc，上層知道；最上層只有主機知道（Windows 排程每 10 分鐘 `aos-boot`）。

## 核對「為什麼變成阻礙」

窗口講的都對得上程式，補四點：

- 九種判定裡，崩了、不見、放棄、叫不醒是從 `kernel ls` 讀的；等人、停車、逾期、背景是讀狀態檔；只有「不回應」是它自己問出來的。
- 六份政策的 `budget`、`timing` 兩行跟程式內建預設一模一樣；每份真正的內容只有 `procs` 一行和收件人。
- kernel 今天的「開機再試」只管一種失敗（清單套不上），試 600 秒；檔不見、設定壞了的不會再試。
- kernel 不見這件事看門狗沒在顧：只在 `watch.log` 寫一行、不寄信；`aos-boot` 只起最上層，下層 kernel 死了現在沒人拉。

現場：程式 833 行、測試六支 1577 行、cron 六行、政策六份、狀態檔與鎖各六個；夾裡還留著 14:05 當機時寫一半的暫存檔。

## 甲 只整理，工具留著（S）

- **是什麼**：六份政策併一份，cron 六行變一行，重複的預設刪掉，寄件人改成真的 agent。像 monit：一個檔列全部。
- **設定**：`~/aos/watch/watch.json`

```json
{"notify": {"mail": "<alt 的根>", "from": "<chores 的根>"},
 "procs": {"user": {}, "llms/api-proxy": {"unresponsive": "notify"},
           "repo-aos/alt": {"restart": "never", "mail": "<alt-backup 的根>"}}}
```

- **刪**：政策 5 份、cron 5 行；程式反而多約 50 行。「刪掉重複的兩行」不改程式今天就能做。
- **失去**：沒有。**六份政策**：內容照抄進一份。
- **會出什麼事**：還是在 aos 外面，換版、搬 proc 照樣要顧；判定和旋鈕一個沒少，之後還會長。

## 乙 「掛了再起」交給 kernel，外面只剩一支小腳本（M，推薦）

- **是什麼**：像 systemd 的 `Restart=`、inittab 的 `respawn`：誰起的誰負責再起，因為只有它當場知道。kernel 多一個每隻 proc 的設定；proc 自己結束時照設定再起，10 分鐘內 3 次還不行就停手，寫進 log 和 `ls`。
- **外面那支**（像 cron 配一支 ping 腳本）只看名單上的：kernel 說它放棄了、叫不醒、不見了、或問一聲不回，就寄一封；好了再寄一封。
- **設定一**，在 proc 身上，跟著 proc 搬：

```
aos req <K> kernel exec --end-behavior on-failure -- <目標>
aos req <K> kernel setenv chores --end-behavior on-failure
```

  `stay`（預設，不起）、`on-failure`（退出碼不是 0 才起）、`always`。次數的預設在 `K/kernel/conf.json`：`{"restart_tries": 3, "restart_window": 600}`。
- **設定二**，小腳本的名單，整棵樹一份：

```json
{"tell": "<alt 的根>",
 "procs": ["user", "llms/api-proxy", "peer/manjaro", "repo-aos/chores",
           {"repo-aos/alt": "<alt-backup 的根>"}]}
```

  腳本掛在 chores 的鐘（`agent timer`）每分鐘跑：寄件人就是 chores，跟著樹停和起，不用 cron、不用 pause 檔。
- **刪**：`aos-watch` 833 行、測試 1577 行、政策六份、狀態檔與鎖、cron 六行、`aos-top` 讀狀態檔那段（改讀 kernel 的欄位）、`aos-mv` 查 crontab 與政策那段。**新增**：kernel 約 90 行、腳本約 100 行、兩支測試。
- **六份政策**：會重起的七隻（user、api-proxy、api-local、eca-kernel、manjaro、chores、alt-backup）各下一次 `setenv`；alt、comp-wsl、ops 不設，只寄信；十個名字抄進名單。下層 kernel 也能設，第一次有人拉它。
- **失去**：等人、停車、逾期、背景太久四種信（改看 `aos-top`）；不回應時的「殺掉重起」和它那段「付費回合中不殺」的檢查；`run`、`level`、`advice` 三個鍵；kernel 重起後已試次數歸零。前兩樣要留可以留，見問題 2。
- **會出什麼事**：
  - 重起寫進 kernel，kernel 錯了每一隻都受影響；所以只加「自己結束 → 照設定起 → 超過次數停」這一段，問一聲和寄信不進 kernel。
  - 12-22 三方定的「kernel 不放政策」要改口（今天的 `--boot-behavior` 已經是一個）。
  - `setenv` 只改得了停著的：現有七隻要等換版時設，或讓這個鍵跑著也能改。
  - chores 每分鐘跑一次，它的 log 會不會每次多一行，要先看；不行就退回 cron 一行。
- **分三步，每步單獨能用**：kernel 的設定 → 小腳本 → 刪舊工具。

## 丙 連小腳本都不要（M）

- **是什麼**：乙的 kernel 部分照做；通知改成 kernel 在「放棄了」或「自己掛掉又不會再起」時跑一支你指定的程式（systemd 的 `OnFailure=`）。外面沒有東西在定時巡。
- **設定**：乙的設定一，加 `K/kernel/conf.json`：`{"on_fail": ["/絕對路徑/寄信的小程式"]}`；不寫就只進 log。
- **刪**：同乙，再少一支腳本、一份名單、一個鐘。
- **失去**：乙失去的，加上「活著但不回應」完全沒人發現，要有人開 `aos-top` 才看到。他 12-21 要的是「卡住或掛掉的自動偵測、重起」，卡住這一半就沒了。
- **六份政策**：七隻 `setenv`；alt、comp-wsl、ops 掛掉時靠 `on_fail` 寄信。
- **會出什麼事**：agent 卡幾個小時沒人知道；kernel 要去跑外面的程式，又多管一件事。

## 推薦

乙。五件事裡只有「問一聲」和「寄信」要外面的人做，其他 kernel 或狀態檔本來就知道，外面留最小的一支就夠。
設定跟著 proc 走，換版、搬 proc、WSL 重開都不用再顧 `~/aos/watch` 和 cron，假寄件人也沒了。
甲沒解決「在外面」；丙少了卡住的偵測。

## 要他裁的（選項框，一框一題）

**1. 走哪個方案**
- 甲：只整理
- 乙：重起交給 kernel，外面一支小腳本（推薦）
- 丙：連小腳本都不要
- 先只做甲裡不改程式的那一步，其他再說

**2. 活著但卡住的，通知到哪裡**（選乙才問）
- 只管不回應：連三次問不到寄一封，好了再寄；不殺不起（推薦）
- 同上，但 user、manjaro、chores 不回應就殺掉重起（今天這樣；腳本多約 40 行）
- 今天有的全留：再加等人、停車、逾期、背景太久四種信（再多約 60 行）

**3. 新設定的名字**（選乙或丙才問）
- `--end-behavior stay|on-failure|always`（推薦：跟今天的 `--boot-behavior` 同一排）
- `--restart no|on-failure|always`（systemd 的原字）

## 沒做、沒碰

沒跑任何程式與測試（這台今天不跑）。活樹只讀了結構、cron 與六份政策。行數是估的。成本上限、帳本、注意力上限不在這份裡。
