線 aoscall-shell-1209 給調度者的回報：做完沒、怎麼試、替使用者做的設計決定、還留著的坑。

# 給調度者：aoscall 介面（線 aoscall-shell-1209）

← [工作區 README](README.md)

## 結論

**做完、已 commit `60d3476ec`、已裝進 `~/aos9`**（使用者第 284 段放行）。

- 測試（乾淨複本）：`run.sh` 1536/0、`install/test.sh` 108/0（多一條 2.27）、`tool/test.sh` 113/0；新測試 `tests/shell.sh` 27/0。同一支新測試在裝好的 `~/aos9/home/lib/agent-1207` 上也是 27/0。
- 另外手動對一隻跑著的假模型 agent 驗過：`agent status`、`agent say "hello world"` 轉得過去；打錯字 `sl` 不會被送進 agent，印 `zsh: command not found`；`agent ␣<Tab>` 列出 say、ask、chat、mail、tools 等。
- 裝到 `~/aos9/home-20261209d`（從 `60d3476ec` 的乾淨複本加 proto8 的 `aos-directive`，所以 `bin/aos-directive` 有了）；`~/aos9/home` 連結從 `home-20261209c` 換到 `home-20261209d`。舊的三個 home 與 `run/` 沒動，也沒起 aos9。

## 怎麼試

他平常的 zsh（殼設定已經把 `~/aos9/home/bin` 放進 PATH 的話）：

```sh
cd ~/repo/aos && aoscall        # 提示字前面多 [aos repo/aos]；exit 或 Ctrl-D 出來
ls; git status                  # 平常的照舊
aos9-up                         # 起了之後：
cd ~/aos9/run/main/kernel/procs/eca-claude
agent <Tab>                     # say ask chat … mail
agent say "hello"               # = aoscall $PWD agent say "hello"
AOS_CALL_PREFER=target          # 這個資料夾的入口蓋過同名的真指令；unset 就回來
```

不碰 `~/aos9` 的試法：`git archive HEAD proto9/experiments/agent-1207 | tar -x -C <空夾>`，進那份的 `agent-1207/`，`./aoscall`；或直接跑 `proto9/experiments/agent-1207/tests/shell.sh`（約 10 秒，假 HOME、假目標，不連網）。

## 替他做的設計決定（每條一句）

1. 進去的是非 login 的 `zsh -i`，用 `exec`（訊號、tty 直接給 zsh），暫時 `ZDOTDIR` 在 `.zshrc` 第一行就自己刪掉。
2. 他原本的 `ZDOTDIR` 有設就照它、沒設就 `$HOME`；他的 `.zshenv`、`.zshrc` 照讀，`.zprofile`、`.zlogin` 不讀（非 login 殼本來就不讀）。
3. Ubuntu 的 `/etc/zsh/zshrc` 先跑 compinit 那段先擋掉、還原 `ZDOTDIR` 之後才補跑，`.zcompdump` 落在原位置；歷史檔不碰（先還原 `ZDOTDIR` 再讀他的設定，`HISTFILE` 照他的）。
4. 提示字前綴 `[aos <最後兩層，~ 代 HOME>]`、青色，每個提示字最後補一次，主題重設 PROMPT 也蓋不掉。
5. 「zsh 不認得的字」不是無條件轉：目標底下有這名字、或跑著的目標的用法行裡有這個字才轉；目標自己是 `.exec` 或問不到用法時照轉，失敗多印一行英文說明；其餘交回他原本的 handler，都沒有就是平常的 `zsh: command not found`、127。不靠返回碼 127 判斷（127 也可能是對方自己的）。
6. 他原本的 `command_not_found_handler` 每個提示字檢查一次，外掛晚定義的也包得到；重入有旗標擋（實驗證實不擋會無限遞迴、段錯誤）。
7. 補全資料不寫死：子項名＋對 `.sock`／`.in.out` 送空 argv 拿到的用法行（proc 第6條 nothing done）；`.exec` 不送東西。所以沒在跑的 agent 補不出 `say`、`ask`。
8. 環境變數叫 `AOS_CALL_PREFER`，值 `command`（預設）／`target`；在介面裡設普通變數就好，下一個提示字生效；**說明寫不要 export**（`run.sh` 看到環境裡有 `AOS_*` 會拒跑）。
9. `target` 時：照目標入口臨時定義函式、`cd` 走了收掉，他同名的函式與 alias 先存後還；zsh 內建、保留字、`_` 開頭、`cd exit logout builtin command aoscall` 永遠不蓋。
10. 介面裡再打不帶參數的 `aoscall`：不巢狀，印一行 `already inside`、退 0；帶參數照常。
11. 不是終端機（stdin 或 stdout 任一不是）時不帶參數：照舊印用法、退 2；沒裝 zsh：英文錯誤、退 127。
12. 程式放原型夾（`aoscall`、`aoscallsh.py`、`aoscall-shell.zsh`），安裝程式本體不用改（原型夾本來就整夾抄進 `lib/agent-1207/`）；說明主文寫在 `proto9/tool/README.md`；新測試自己一支、不掛進 `run.sh`。
13. 正式規範沒動；條文草稿在 [thinking/2026-12/09/aoscall介面-條文草稿-1209](../../../../thinking/2026-12/09/aoscall介面-條文草稿-1209.md)，推薦另開工具包短規範、不進 base。

## 還留著的坑

- 沒在跑的 agent 補不出子指令（agent 規範沒有「列出自己子指令」的出口）；要的話得改 agent 規範（草稿裡列了）。
- 在一個 `.exec` 定義夾的根裡（或 kernel 根）打錯字，會照轉給它（它回用法錯誤），多印一行說明。
- 沒專門測：powerlevel10k instant prompt、oh-my-zsh、zinit 延後 compinit、他自己 `.zshrc` 裡 `exec tmux` 這類；他的外掛若在我們之後又包一層 handler 而且叫回我們，他原本那支會被跳過（不會死循環）。
- `AOS_CALL_PREFER` 帶 `AOS_` 前綴，export 了會讓原型的 `run.sh` 拒跑；要不要換名字等他看。
- 介面裡 `agent ask …` 不接 stdin 時，`aoscall` 的 stdin 抽取執行緒跟平常手打 `aoscall . agent ask` 一樣會等終端機輸入（沒改、沒另驗）。
- 只做 zsh，bash 沒做。
- `~/aos9/home` 換成 `home-20261209d` 之後他還沒起過；這版也帶上了 `aos-directive`（待辦清單 11:08 那條）。
