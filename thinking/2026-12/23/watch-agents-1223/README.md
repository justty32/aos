watch-agents-1223：看門狗可以只寄信、不重起了（政策檔寫 `"restart": "never"`），給 ops、comp-wsl、alt 這種幹活的 agent 用；政策檔草稿好了，等下次換版後由 alt 放上去。

# watch-agents-1223

← [12-23](../README.md)｜他的話（12-23，alt 的畫面）：alt 問要不要把 ops、comp-wsl、alt 加進看門狗，只通知、不自動重起，他答「可以加入看門狗」。

## 改了什麼

- `restart` 多一個值 `never`：停了（當掉、被訊號殺、不知道怎麼結束）寄一封 `<id> down`，信裡有起它的那行指令，好了寄 `recovered`；不起、不 kill、不用額度。狀態檔記成 `incident.what: "down"`。
- 正常結束、被 `kernel kill`、`ctl stop` 停的，跟以前一樣不寄信。
- `never` 時沒寫 `unresponsive` 就當 `notify`；明寫 `"unresponsive": "restart"` 會被拒。選「拒絕」不選「默默當成 notify」：兩句互相矛盾時，先試跑就會看到錯。代價是那份政策檔整份不跑，所以一定要先試跑。
- 改成 `never` 之前看門狗剛 kill、還沒起回來的：算 `down`、寄信，不會被當成「好了」。
- 人起了又馬上當掉（中間看門狗沒看到它跑）也會再寄一封。
- 還留著的小洞（本來 `notify` 就有）：看門狗的 kill 還沒做完、剛好那幾秒改了政策檔，那次停掉會被當成人停的，不寄 `down`。
- 沒寫 `never` 的政策檔行為不變。

測試：`proto9/test/misc/p-watch-never.sh`，82 過（連三次）；原有的 p-watch 62、p-watch-fail 109、p-watch-taken 32、p-watch-bg 33，都 0 不過。沒看過的 opus 讀過一遍，找到的五件小事都改了。

## 換版後 alt 要做的（現在都還沒放）

**一定要等換版後**：現在裝的版本不認得 `never`，會整份政策檔都不跑，`chores` 也跟著沒人看。先確認裝的是新版：`grep -c never ~/aos/home/lib/proc/watch/aos-watch` 要大於 0。

草稿都在這個夾：

| 檔 | 放到 | 內容 |
|---|---|---|
| [repo-aos.json](repo-aos.json) | `~/aos/watch/repo-aos.json`（取代） | 多了 alt、comp-wsl |
| [guanyu.json](guanyu.json) | `~/aos/watch/guanyu.json`（新） | ops |
| [split-repo-aos.json](split-repo-aos.json)、[split-alt.json](split-alt.json) | 見下面「看 alt 自己」 | 建議的分開放法 |

1. 先用草稿試跑（不帶 `--act`，什麼都不改、不寄信）：

   ```
   D=~/repo/aos/thinking/2026-12/23/watch-agents-1223; R=/home/guanyu/aos/run/root; T=$(mktemp -d)
   aos-watch $R/kernel/procs/guanyu $D/guanyu.json --state $T/a; echo "exit $?"
   aos-watch $R/kernel/procs/repo-aos $D/repo-aos.json --state $T/b; echo "exit $?"
   ```

   沒事的樣子：每支一行 `<id>	ok	-`，最後 `exit 0`。`exit 2` 是政策檔不對或裝的是舊版，不要放。`left` 是停著（好好停的），`missing` 是名字或 kernel 寫錯。`overdue`、`stalled`、`parked`、`background` 是那支當下真的卡著，放上去就會寄信。
2. 把檔複製到 `~/aos/watch/`。
3. `crontab -e` 在最後加一行（`$P $B $R $W` 前面已經有）：

   ```
   * * * * * [ -e $P ] || $B $R/kernel/procs/guanyu $W/guanyu.json --act >/dev/null 2>>$W/watch.log
   ```
4. 兩分鐘後：`~/aos/watch/watch.log` 沒有新的行，`aos-top` 的 WATCH 欄三支都是 `ok`。
5. 更新 `wf/workflows/dev-env/08-看門狗.md` 的「看誰」表和「沒看的」那行。

要退回舊版時，先把有 `never` 的政策檔換回去；舊版也不認得狀態檔裡的 `down`，會把狀態檔搬成 `.bad` 從頭記。

## 看 alt 自己

信都寄給 alt，所以「alt 出事」的信也寄給 alt：

- **alt 停了**：信躺在 alt 的信箱，等它起來才讀得到。這段時間沒有人知道，等於沒看。
- **alt 只剩背景工作、回合逾期**：不會一直循環，但白花：信要等那一輪結束才看得到，好了又一封，多叫 alt 一兩輪。
- **alt 的回合失敗停住（`stalled`，例如額度用完）**：會害事。新信到了會對 alt 說一句話，停住的那一輪就跟著重跑。如果重跑拖過一分鐘才又失敗，看門狗會先寄 `recovered`、再寄 `stalled`，每封又讓它重跑一次，直到模型恢復。這是讀程式推的，沒有實跑。

建議：alt 另放一份政策檔，信寄給 comp-wsl（一行都不用改程式）。做法是第 2 步改放 `split-repo-aos.json`（存成 `repo-aos.json`）和 `split-alt.json`（存成 `alt.json`），試跑也換成這兩份，crontab 再多一行：

```
* * * * * [ -e $P ] || $B $R/kernel/procs/repo-aos $W/alt.json --act >/dev/null 2>>$W/watch.log
```

不建議直接寄給 `user`：暫存樹上試過，那個節點沒帶 attention 時，信只進信箱，不會出現在待答清單；活樹上的有沒有帶沒查。

要他定的一題：alt 出事時信寄給誰（建議 comp-wsl）。
