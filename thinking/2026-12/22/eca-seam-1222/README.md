eca-seam-1222：win-eca 第 1 步的縫（1a）：eca 畫面上的 tmux 動作收進 `ecascreen.py` 一檔，Linux 行為不變；只剩 `agentecaopen.py` 開畫面那三處還沒改叫它（那檔被 agent-ops-1222 佔著），並記下他裁的 win-eca 四題

# eca-seam-1222

← [12-22](../README.md)｜上游 [win-eca-1222](../win-eca-1222/README.md)（plan.md 第 1 步 1a）

## 做了什麼

- `proto9/lib/agent/eca/ecascreen.py` 現在放畫面上的全部動作：命名與接上（原有）、`missing`（tmux 在不在）、`start`（開畫面）、`set_keys`、`up`／`screen_open`（還在不在）、`text`（讀字）、`keys`、`escape`、`end_cmd`（手動關的指令）。
- `close`（停伺服器、等 CLI 與它留下的行程、移除 socket）從 `agentscreen.py` 整段搬進來。
- 改叫它的：`agentscreen.py`（關畫面）、`agenteca.py`（`screen_up`）、`claude/ecausage.py`（讀字、送鍵、信任問題）、`eca-a2a/ecaa2aesc.py`（送一個 Escape）、`eca_ext.py`（`ext rm eca` 的提示）。
- 每一處照搬原本的 argv、環境（`cli_env` 或不帶）、stderr 去向、逾時與錯誤字串，所以 Linux 上一個字都不變；兩種跑法（帶 `cli_env`、併 stderr 的 `tmux`，與不帶環境、丟 stderr 的 `_quiet`）都留著，sol 審出來不能合併。
- `aos_lib` 只在 `close`、`end_cli` 裡才載入：`ecalib` 一載入就連帶載入這檔，eca-llm 每輪、hook 每次事件都會用到它，放在檔頭會多花約 40 ms。
- 規範 `proto9/spec/agent/eca/impl/main.md` 的「open」一節加一條：畫面的動作都在這一個模組，移植到別的系統只換它。模組說明 `docs/01-modules.md`、`README.md` 跟著改。
- [win-eca-1222/README.md](../win-eca-1222/README.md) 加「他裁的」一節。

## 還沒做的

- `agentecaopen.py` 還自己組 `new-session` 與設鍵，`agentscreen.py` 留著一行 `from ecascreen import tmux` 給它用。那檔被 agent-ops-1222 佔著（7b），等它放掉再改。
- 要改的三處：`E.found('tmux')` 改成 `S.missing()`；`new-session` 改成 `S.start(root, name, cwd, [(E.SELF_ENV, proc)] + 有值的環境, cmd)`；設鍵改成 `S.set_keys(root)`。改完拿掉 `agentscreen.py` 那行轉出。
- plan 說要加一個「eca 夾裡除了 ecascreen 沒有別處叫 tmux」的測試。測試要登記在 `proto9/test/run` 與 `test/eca/README.md`，這兩檔 cost-step3-1222 有還沒交的修改，所以這次沒加，先用下面的 grep 代替。
- 1b～1f（hook 的指令、絕對路徑、檔鎖、收件口、agy 收整棵）是另外幾件，這條線沒做。「`--eca-kernel` 在 Windows 拒絕」照 plan 歸第 2 步（comp-wsl），aos 這邊不動。

## 怎麼驗

- 用真 tmux 加一支假的 `pi`（不叫模型）寫了一支腳本，起兩套 scratch：HEAD 一套，HEAD 加這次的檔一套，各跑一次。
- 腳本做：開畫面兩次、`peek`、窗格的環境、設的鍵、讀字、送鍵、信任問題、a2a 的 Escape（造 waiting、events、busy 三個記號）、`ext rm eca` 的提示。
- 也看：關畫面後 socket 與假 CLI 都不在、agent 停時畫面跟著關、log。兩份輸出除了路徑長短讓換行位置不同以外完全一樣。
- `proto9/test/run --only eca-peek-llm eca-kernel-line eca-guard eca-usage-mask eca-clear hook-robust compact-hold`：182 項過、1 項不過。
- 不過的是 compact-hold 的 `c4a-status`：HEAD 不加這次的檔也一樣不過，是 status 多了 `round:` 那行造成的，跟這次的修改無關。`misc/p-eca.sh` 8 項全過。
- `grep -rnE "\btmux\(|tmux_argv\(|'tmux'|SCREEN_KEYS" proto9/lib/agent/eca`：除了 `ecascreen.py`，只剩 `ecalib.py` 的轉出與 `agentecaopen.py` 那三處。
- 沒跑整套測試，也沒叫真模型。
