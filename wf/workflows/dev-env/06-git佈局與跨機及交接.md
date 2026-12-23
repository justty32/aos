← [入口](../dev-env.md)｜涵蓋：git 佈局：aos 是獨立 repo；只有一個 `main`、不開 worktree 分支 ／ 跨機、外部工具、模型端點 ／ 交接｜上一份 [05-流程proto8與指令表](05-流程proto8與指令表.md)｜下一份 [07-換版](07-換版.md)

## git 佈局：aos 是獨立 repo；只有一個 `main`、不開 worktree 分支

兩台的工作 repo 都是獨立 clone 的 `~/repo/aos`（自己的 `.git` 資料夾，origin `github.com:justty32/aos`）。家機的 `~/repo/simple_tools/aos`（`simple_tools` 的 submodule，`.git` 是指標檔）不是工作 repo，留在磁碟上（使用者「不用刪」），別在那裡改。

**規則**（使用者 2026-11-03 晚，原話在 [common/user.md](../common/user.md)「分支慣例」那格）：**本地與遠端都只有一個 `main`**。所有線直接在 `~/repo/aos` 這一棵工作樹的 `main` 上做，不開分支、不開 worktree 分支（派子 agent 時不用 `isolation: worktree`／EnterWorktree），不 push 別的分支。

- **多條線同時改同一棵工作樹**：靠 `commit-request claim` 先宣告自己在改哪些檔，不靠 worktree 隔開；交件也走 `wf/tools/commit-request`（鐵律 3，用法見 [dispatch/aos-teams](../dispatch/aos-teams.md)「1. commit」）。
- **不准自己刪 worktree 或分支**：真的看到有殘留的，回報、不自己清（清理可能清掉 gitdir、丟掉未 push 的 commit）。
- **push 由頂層在使用者點頭後做**（鐵律 2；授權怎麼問見 [user.md「什麼要先問他」](../common/user.md#什麼要先問他)），各線不 push。還沒 push 的 commit 只存在本機，本機 gitdir 不算可靠。

## 跨機、外部工具、模型端點

**Windows 機**：使用者在 Windows 機（`C:\code\mine\simple_tools\aos`）工作時，這台有 WSL Ubuntu，實跑（build、proto8 的程式與試驗場）都在 WSL 那邊做（使用者 10-28：「這台有wsl ubuntu，可能之後都要在那邊做處理」）。WSL 裡的 clone 是 `~/repo/aos`（唯一一份；跑的是 `~/aos`（12-16 起；之前是 `~/aos9`），見上面「proto9」；每台各有各的，見[每台設定說明書](03-換機.md)）。**不要在 `/mnt/c` 底下跑**：那裡每個檔都帶 `+x`，aos-exec 會把 JSON 當可執行檔（N-61）。從 Windows 端經 `\\wsl.localhost\Ubuntu\…` 改檔會把 `+x` 弄掉，改完要在 WSL `chmod +x`。

## 交接

- 環境就緒要開工 → [feature-dev](../feature-dev/README.md)；先確認驗證跑得動 → [testing](../testing.md)。
- 同一個裝機坑第二次撞到 → [wf/public 坑的主題表](../../public/README.md#主題)。
