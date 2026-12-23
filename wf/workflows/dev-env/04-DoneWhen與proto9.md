← [入口](../dev-env.md)｜涵蓋：Done when ／ proto9：裝、起停、換版（現在跑的）｜下一份 [05-流程proto8與指令表](05-流程proto8與指令表.md)

## Done when

- proto9：`install` 退 0（12-14 起沒有測試，使用者第 679 段），`aos-boot <根>` 印 `up:`（根見下）。
- proto8：照「流程」走完，[testing「proto8」](../testing/01-驗證表與proto9及proto8.md#proto8)的建置指令（`python3 install.py`）回傳 0，`proto8/bin/` 底下有 9 支 C++ 執行檔。
- 要使用者親自做的（帳號、授權、金鑰）各當場問，他不在就只記進度（見 [common/user.md](../common/user.md)；進度記在 [progress.json](../../progress.json)、標「等使用者」）。

## proto9：裝、起停、換版（現在跑的）

指令照 [proto9/install/README](../../../proto9/install/README.md)。proto9 是 Python 與 sh，不用建；用安裝程式整棵複製成一個 `$AOS_HOME`，裝完不靠 repo。下面用公司的路徑；`~/aos` 這個夾放哪都可以（使用者 12-15 晚（家機）：「放哪都沒差。」），家機是 `~/aos/home`、根 `~/aos/run`。

```sh
cd ~/repo/aos
proto9/install/install ~/aos/home     # 真的夾；目的夾要不存在或是空的，不然退 2、什麼都不動
export AOS_HOME="$HOME/aos/home"; export PATH="$AOS_HOME/bin:$PATH"   # 殼設定，自己加（安裝程式不碰）
aos-boot ~/aos/run/root          # 起最上層 kernel；在跑的 agent 下次起時叫醒
aos-shutdown ~/aos/run/root      # 停；agent 記成 sleeping
```

- 換版：`aos-shutdown R && rm -rf "$AOS_HOME" && proto9/install/install "$AOS_HOME" && aos-boot R`（一定裝回同一個路徑；退回＝拿舊 commit 再裝一次）。這行只給自己的暫存樹用。
- **活樹換版不用上面那行**，照 [07-換版](07-換版.md) 做：先開保險 session、在 scratch 實走，舊 `$AOS_HOME` 用 `mv` 搬開留退路（不刪），換完看。
- 跑起來的東西（kernel 的根、對話、信、log）就是活樹，在 `~/aos/run`，不在 `$AOS_HOME`；公司掛在哪、範本換版要重抄，原本寫在手冊第 0 節 `~/aos9/persist/company/handbook/README.md`（12-16 隨 persist 不在了）。
- 家機：12-15 晚換成新佈局，在 `~/aos`（home、run、mnt、mnt.ctl，12-17 起多 peer；
  活樹是 `run`：root kernel 底下 repo-aos、它底下 main；沒有 persist、user 信箱；各是什麼見 [aos-teams/06「現況」](../dispatch/aos-teams/06-公司WSL活樹與任務書硬規則/01-現況.md#現況)）。
  殼設定（`~/.zshrc`）設 `AOS_HOME`，`aos`、`aos-boot`、`aos-shutdown`、`aos-mount` 是 alias（後三個帶好 `~/aos/run`），沒把 `$AOS_HOME/bin` 放進 PATH。12-23 晚家機也收攏了：llms 底下 api-proxy、eca-kernel，peer 底下 comp-wsl。
- 公司那台：12-16 起也換成 `~/aos`（`AOS_HOME=~/aos/home`、根 `~/aos/run/root`；
  12-23 起 root 底下 guanyu、llms、peer、repo-aos、user；llms 底下 api-local、api-proxy、eca-kernel、webchat-maigpt；peer 底下 duet、manjaro；沒有 persist、user 信箱）；
  原本的 `~/aos9` 已不在，12-14 的舊樣子原本記在 `wf/ws/cmain/03-1214實況.md`（12-17 隨 `wf/ws` 刪了，看 git 歷史）。
