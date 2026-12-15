← [入口](../dev-env.md)｜涵蓋：Done when ／ proto9：裝、起停、換版（現在跑的）｜下一份 [05-流程proto8與指令表](05-流程proto8與指令表.md)

## Done when

- proto9：`install` 退 0（12-14 起沒有測試，使用者第 679 段），`aos-boot ~/aos9/run/root` 印 `up:`。
- proto8：照「流程」走完，[testing「proto8」](../testing/01-驗證表與proto9及proto8.md#proto8)的建置指令（`python3 install.py`）回傳 0，`proto8/bin/` 底下有 9 支 C++ 執行檔。
- 要使用者親自做的（帳號、授權、金鑰）各當場問，或由窗口 main/main、alt/main 寄一封到他的信箱（只有這兩個窗口可以寄，第 440 段；見 [common/user.md](../common/user.md)；進度記在 [progress.json](../../progress.json)、標「等使用者」）。

## proto9：裝、起停、換版（現在跑的）

指令照 [proto9/install/README](../../../proto9/install/README.md)。proto9 是 Python 與 sh，不用建；用安裝程式整棵複製成一個 `$AOS_HOME`，裝完不靠 repo。

```sh
cd ~/repo/aos
proto9/install/install ~/aos9/home    # 真的夾；目的夾要不存在或是空的，不然退 2、什麼都不動
export AOS_HOME="$HOME/aos9/home"; export PATH="$AOS_HOME/bin:$PATH"   # 殼設定，自己加（安裝程式不碰）
aos-boot ~/aos9/run/root         # 起最上層 kernel；在跑的 agent 下次起時叫醒
aos-shutdown ~/aos9/run/root     # 停；agent 記成 sleeping
```

- 換版：`aos-shutdown R && rm -rf "$AOS_HOME" && proto9/install/install "$AOS_HOME" && aos-boot R`（一定裝回同一個路徑；退回＝拿舊 commit 再裝一次）。
- 跑起來的東西（kernel 的根、對話、信、log）在 `~/aos9/run`，不在 `$AOS_HOME`；公司掛在哪、範本換版要重抄，見 手冊第 0 節 `~/aos9/persist/company/handbook/README.md`。
- 家機的殼設定（`~/.zshrc`）只設 `AOS_HOME`、把 `aos` 包成函式，沒把 `$AOS_HOME/bin` 放進 PATH，所以要打全路徑 `$AOS_HOME/bin/aos-boot`。家機還沒換：那台仍是 `~/aos9/home` 連到 `home-<日期>`、用它 home 裡的 `aos9-up`／`aos9-down`，等使用者回家換。
- 公司那台：`~/aos9` 只起 `root` 一個 kernel；細節見 [cmain/03-1214實況](../../ws/cmain/03-1214實況.md)。
