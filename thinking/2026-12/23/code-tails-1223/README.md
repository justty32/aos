code-tails-1223：程式尾巴收完：看門狗把不知道怎麼結束的 proc 當成掛了重起（他 12-23 裁），aos-top 的 WATCH 欄看得到每個 kernel 的；用 ctl stop 停的不動；cgroup 建議先不做。

# code-tails-1223

← [12-23](../README.md)｜接 [orphan-1222](../../22/orphan-1222/README.md)、[agent-ops-1222](../../22/agent-ops-1222/README.md)

| 件 | 狀態 | commit | 測試 |
|---|---|---|---|
| A1 孤兒 proc 的邊緣測試 | 早就有了（tails3-1222，91bacbb68），這次沒加 | — | — |
| A2 看門狗遇到「認回來、之後自己結束」 | 做完：當成掛了、照樣重起 | 5fa27b9ef | 新的 p-watch-taken 17 過（連三次）；對舊程式 5 項不過 |
| A3 第 5 步 cgroup | 沒做，筆記寫得不夠細，列成下面那題 | — | — |
| A4 認回來的 proc 用 `ctl stop` 停，不算當掉 | 做完：kernel 多記一個 `clean` | 本步，見 git log | p-watch-taken 加到 32 過；kernel 規範測試 284、kernel-race 11、p-cut 4、p-orphan 28，0 不過 |
| A5 review-1223 的 R26：根上還有活的，kernel 再被硬殺一次就忘了 | 做完：`left` 記進名冊 | 本步 | 同上，拿掉修正就不過 |
| B2 review-1223 的 R27：停著的 proc 在 WATCH 欄寫 `ok` | 做完：看門狗把判斷記進狀態檔，欄位寫 `left` | 本步 | p-top 52 過，拿掉修正就不過 |
| B aos-top 的 WATCH 欄、lib/README | 做完 | e05713286 | p-top 42、p-watch 59、p-watch-fail 25，0 不過 |
| C `proto9/tool/llm/README.md` | tails-1223 先做了（43a9bcaac） | — | — |

沒跑整套。從背景殼直接跑 `fit-test.sh` 會卡住（stdin 是不會結束的 socket，`fit/tree-proc-portable.sh:11` 的 `timer add` 沒接 `</dev/null`），跟這次的改動無關；`test/run` 會關 stdin。活樹要換版後才有新行為。

## A2 怎麼判

- 結束的紀錄是 `by: self`、沒有 `exit`，只有認回來的 proc 會這樣；現在判 `down`，額度、鎖住、寄信跟一般當掉的一樣。
- 例外是好好停的：aos 的 proc 起來時寫 `state` 檔、好好停完自己拿掉，當掉則會留著 `running`。kernel 認回時看它在、結束時看它不在了（或寫著 `stopping`），關起來跑的除外，就在 `ls -j` 記 `clean: true`，看門狗當成退出碼 0。普通程式沒有 `state`，照樣算當掉。這條是裁定裡「你用指令停掉的不受影響」那句的後半。
- `kernel kill`、`kernel sleep` 停掉的，`by` 寫著是誰停的，不動。
- 很少見的例外：關起來跑的 proc 認回後結束、自動再起又失敗，這時才對它下 `kernel kill`，kernel 不改原本的 `by`，看門狗仍會起它。

## B 的樣子

- `--watch` 收一個檔或一整夾；不給就讀 `$AOS_WATCH_DIR`，再沒有就 `~/aos/watch`。沒有對得上的 proc 就不多這一欄。
- 每格：`-` 沒在看、`ok`、`1/3 tries` 用掉幾次、`gave_up` 鎖住了、`left` 停著、看門狗不動它、出什麼事；括號是多久前看的。
- 狀態檔多記 `kernel`、`listed`、`checked`、`tries`。舊檔沒有 `kernel`，整夾讀時放不進去；換版後第一輪看門狗就會補上。

## 要他定的

1. **每個 proc 圍一個 cgroup（第 5 步）現在做嗎？** 好處是自己另開 session 的孫子也收得乾淨。還沒定的：開關放哪、跟 eca 名額已有的 scope 怎麼疊、scope 名字怎麼記。
   - 甲（推薦）：先不做，等真的看到收不乾淨的再規劃。
   - 乙：現在開一條線規劃，做成預設關著的選項。

## 做法

opus 帶隊，sonnet 寫 WATCH 欄與測試初稿；三隻新的 opus 冷讀 diff，最後一隻連前兩個 commit 帶隊自己改的也讀過，找到的兩個錯（關起來跑的會誤記 clean、剛起來就被認回的認不出好好停）都修了。看門狗那兩行與測試的改寫是裁定下來後帶隊自己改的。採納的：拿掉名單的 proc 不再顯示成有在看、測試等對的 socket、慢機器上的時間字。
