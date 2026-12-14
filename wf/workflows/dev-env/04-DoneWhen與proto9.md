← [入口](../dev-env.md)｜涵蓋：Done when ／ proto9：裝、起停、換版（現在跑的）｜下一份 [05-流程proto8與指令表](05-流程proto8與指令表.md)

## Done when

- proto9：`proto9/install/test.sh` 最後一行 0 FAIL，`~/aos9/home` 連到新裝的那一夾，`aos9-up` 印 `kernel <名> is up`（只起 `~/aos9/conf/<名>.env` 有的，main 也要有 `main.env`）。
- proto8：照「流程」走完，[testing「proto8」](../testing/01-驗證表與proto9及proto8.md#proto8)的建置指令（`python3 install.py`）回傳 0，`proto8/bin/` 底下有 9 支 C++ 執行檔。
- 要使用者親自做的（帳號、授權、金鑰）各當場問，或由窗口 main/main、alt/main 寄一封到他的信箱（只有這兩個窗口可以寄，第 440 段；見 [common/user.md](../common/user.md)；進度記在 [progress.json](../../progress.json)、標「等使用者」）。

## proto9：裝、起停、換版（現在跑的）

指令照 [proto9/install/README](../../../proto9/install/README.md)。proto9 是 Python 與 sh，不用建；用安裝程式整棵複製成一個 `$AOS_HOME`，裝完不靠 repo。

```sh
cd ~/repo/aos
proto9/install/install ~/aos9/home-$(date +%Y%m%d)    # 目的夾要不存在或是空的，不然退 2、什麼都不動；之後換版用 proto9/install/aos9-switch all（同一天再換一樣叫 home-<日期>，上一版變 home-backup）
ln -sfn home-$(date +%Y%m%d) ~/aos9/home
export AOS_HOME="$HOME/aos9/home"; export PATH="$AOS_HOME/bin:$PATH"   # 殼設定，自己加（安裝程式不碰）
AOS9_CWD=~/repo/aos aos9-up      # 替每個 ~/aos9/conf/<名>.env 起一個 kernel（沒有 main.env 就不起 main）；AOS9_CWD 只有第一次起用得到，不給＝下指令時的夾
aos9-down                        # 每個 kernel 停下、agent 睡著，下次 up 叫醒
```

- 換版：裝到新的日期夾 → `aos9-down` → `ln -sfn` 換連結 → `aos9-up`；退回舊版一樣只換連結。
- 跑起來的東西（kernel 的根、對話、信、log）在 `~/aos9/run`，不在 `$AOS_HOME`；公司掛在哪、範本換版要重抄，見 手冊第 0 節 `~/aos9/persist/company/handbook/README.md`。
- 家機的殼設定（`~/.zshrc`）只設 `AOS_HOME`、把 `aos` 包成函式，沒把 `$AOS_HOME/bin` 放進 PATH，所以 `aos9-up`／`aos9-down` 要打全路徑 `~/aos9/home/bin/aos9-up`。
- 公司那台：`~/aos9` 只起 `root` 一個 kernel（`conf/root.env`）；細節見 [cmain/03-1214實況](../../ws/cmain/03-1214實況.md)。
- 測試怎麼跑見 [testing「proto9」](../testing/01-驗證表與proto9及proto8.md#proto9)。
