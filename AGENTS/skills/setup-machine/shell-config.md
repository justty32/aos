← [入口](SKILL.md)｜涵蓋：先講結論 ／ 殼設定檔怎麼寫

## 先講結論

- 現在跑的是 proto9 的活樹（兩台都是 `~/aos/run`，安裝在 `~/aos/home`；公司那台 12-16 起）：裝、起停、換版見 [dev-env「proto9」](../../notes/aos/install.md#proto9裝起停換版現在跑的)。
- **aos 跑起來的東西每台各有各的、不跟著 git 搬**，兩台可以同時各跑各的、互不相干；跟著 git 走的只有 repo 裡的檔（文件、程式；各 agent 的私有地盤 `wf/ws/` 12-17 整個刪了，使用者 12-17「ws整個刪掉」）。
  - 使用者 11-23：「Hmmm，我要把_stack改為.stack，因為我發現，把stack一起隨機器搬遷，不是一個好主意。這塊之後我會細說。」「就是說，直接變成.stack，然後把它git ignore，就這樣。換機那一套就不用了。」
- **殼設定檔寫好就好，用量與預算各台各記、不另設計**。使用者 11-22：「1.這塊就是精心設計.zshrc,.bashrc的事情，linux使用者都會的，只要說明書寫好。2.這個沒差，額度就是使用者自己心裏有數就好，等以後規模大了才需要另外設計」；決定與調查見 [01-決定與調查](../../../thinking/2026-11/22/工作區與stack-1122/01-決定與調查.md)。
- **公司那台用另一個 Claude 帳號（`~/.claude-alt`）**：用環境變數 `CLAUDE_CONFIG_DIR` 帶給要用它的那一棵，底下每一隻都拿得到。使用者 11-23：「啊不，其實還是用環境變數起活樹，會更靈活。」範本 `eca-claude-alt`（定義自己帶帳號；說明 [eca-claude-alt](../../../proto8/templates/agents/eca-claude-alt/README.md)）留著可選，不是預設。**不要把 `CLAUDE_CONFIG_DIR` 寫進殼設定檔**（會連主帳號的日常使用一起換掉）。

## 殼設定檔怎麼寫

兩台都用 zsh（`~/.zshrc`）。公司那台的 `~/.bashrc` 也放同一段（在 zsh 裡套 bash 跑東西時用得到）。proto9 的殼設定見 dev-env「proto9」；下面是 proto8 的，**寫法兩台一樣**，貼同一段：

```sh
# aos: skip inside an agent's shell (it carries AOS_STACK; the daemon gives it its own values)
if [[ -z $AOS_STACK ]]; then
  export AOS_HOME="$HOME/repo/aos/proto8"
  source "$AOS_HOME/env.sh"        # clears every AOS_* but AOS_HOME: the exports below must come after it
  # export AOS_KERNEL="$HOME/aos/scratch/perm/stack/requests"   # only while a permission station is really running
fi
```

三個要點，各一句：

1. **其他 `AOS_*` 的 export 一定寫在 `source env.sh` 後面。** `env.sh` 會把 `AOS_HOME` 以外的 `AOS_*` 全部清掉（這是為了不讓 agent 的值漏到人的視窗），寫在前面就白寫了。
2. **整段包在 `[[ -z $AOS_STACK ]]` 裡面。** agent 的殼（例如 Claude Code 的 Bash 工具）也會讀你的殼設定檔；它帶著 `AOS_STACK`，判斷不成立就跳過。寫在外面的話，暫存樹裡的 agent 會被改成指向真的 `.stack`，等於去踩正在跑的樹。
3. **`AOS_KERNEL` 平常不要打開。** 打開了卻沒有權限站在跑，底下每一隻收信、寄信、設計時器都會在 3 秒後失敗（`KernelFailed`）。

放哪一行：

- 放檔尾最省事；另有 source 別份 `env.sh` 的行，要移到這段前面（留在後面會再清一次 `AOS_*`）。
- `~/.bashrc`：Ubuntu 的開頭有一段「不是互動殼就 `return`」，這段要放在那段之後。
- 改完開一個**新的**終端機視窗才生效（已經開著的視窗可以 `source ~/.zshrc`）。VS Code 的終端機分頁一樣要開新的；VS Code 本身與它的擴充套件拿到的是 VS Code 啟動那一刻的環境，要重開 VS Code 視窗才換新值。

<details><summary>不 source <code>env.sh</code> 的寫法（export 順序就沒差）</summary>

`env.sh` 做的事只有：查 `AOS_HOME` 對不對、清 `AOS_*`、把 `$AOS_HOME/bin`（和有的話 `$AOS_HOME/frontend/bin`）放進 `PATH` 最前面。不想要它清，就自己放 `PATH`，跟 `proto8/cpp/aos-daemon/examples/root/` 的 systemd、s6 範例一樣：

```sh
if [[ -z $AOS_STACK ]]; then
  export AOS_HOME="$HOME/repo/aos/proto8"
  export PATH="$AOS_HOME/bin:$PATH"
  [[ -d $AOS_HOME/frontend/bin ]] && export PATH="$AOS_HOME/frontend/bin:$PATH"
fi
```

代價：少了 `env.sh` 的兩道保護——`AOS_HOME` 指錯時它會講、`aos-exec` 還沒裝時它會提醒 `install.py`。`env.sh` 也會拿掉 `CLAUDECODE` 這類 Claude Code 的變數，這種寫法不拿。

</details>
