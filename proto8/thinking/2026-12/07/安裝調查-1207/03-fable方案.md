這檔是「安裝 aos（$AOS_HOME 像 apt 裝完）」調查的 fable 設計稿：Q1～Q12 各方案評估與比較表、推薦、條文擬稿、示範操作、repo→佈局對照表、拍板題初稿、原型改動估計。

依據：[02-匯總](02-匯總.md)（F1～F20、Q1～Q12、六個坑）、三份蒐集、UA＝`proto9/user-advice/20261207-aos呼叫格式.md`（行號照 12-07 下午的檔）、自己看過的 `proto9/py/`、`proto9/experiments/agent-1207/`、`proto9/home/`、`proto8/install.py`、`proto8/env.sh`。全部是推薦與【擬】，沒有一條已定；只寫了這一個檔，沒裝任何東西、沒做實驗。

## 一、先結論

1. **安裝程式是一支 `proto9/install`（Python 標準庫）加一份對照表 `proto9/install.json`**。預設抄一份（像 apt），`--link` 是每個檔連回 repo（開發用，改了馬上生效）。裝好後它自己也在 `bin/aos-install`。
2. **預設裝到 `~/.local/share/aos`**，不用 sudo。安裝程式不看 env 的 `AOS_HOME`（現在那是 proto8 的夾，照它裝會把 proto9 寫進 proto8）。
3. **`AOS_HOME`、PATH 由一個檔設：`$AOS_HOME/lib/env.sh`**，只做兩件事（設 `AOS_HOME`、把 `bin/` 放 PATH 最前）。安裝程式不改 rc，只印那一行。
4. **程式檔全放 `lib/`，`bin/<指令>` 是連到 `../lib/<檔>` 的連結**：原型的 import 一行不用改（F4）。
5. **整棵樹是一個單位**：升級＝旁邊做好新的一棵再換；移除＝認記號檔後整棵刪。不做逐檔清單、不做多版本並存。
6. **記號與版本是同一個檔 `lib/aos-release.json`**（apt 裝完的系統也有 `/usr/lib/os-release`）：從哪個 commit 裝的、抄或連、實作到哪幾版規範。不加頂層夾。
7. **並存：一個殼一套**。rc 照舊是 proto8；要用 proto9 的那個殼自己 `. ~/.local/share/aos/lib/env.sh`。proto8 的 `aos-user` 在那個殼裡照樣叫得到（PATH 後面還有 proto8）。
8. **執行中的東西**：慣例 `~/.aos/`，最上層 kernel 的根基 `~/.aos/k`，暫存 `~/.aos/scratch/`，log 跟著各根基；proto8 的 `~/.aos/user`、`~/.aos/stack` 不碰。
9. 條文：安裝佈局 v0.1.1（加 6 條）＋新一小塊「aos安裝程式 v0.1.0」（8 條），合計約 22 行。

## 二、各題評估

### Q1 安裝程式是什麼

| 做法 | 好處 | 壞處 |
|---|---|---|
| **A 一支 Python 程式＋JSON 對照表**【推薦】 | 對照表是資料、好讀好改；版本檔是 JSON，Python 直接寫；跟 proto8 install.py 同一個做法，兩台機器都有 Python | 多一個檔（對照表） |
| B `make install PREFIX= DESTDIR=` | 慣例；以後打包的人認得 | proto9 沒有要編的東西；對照表寫在 Makefile 裡難讀；JSON 要另外叫程式寫 |
| C POSIX sh | 不靠 Python | 對照表、JSON、整棵換掉的錯誤處理用 sh 寫很彆扭；而被裝的程式本來就全是 Python |

以後的 .deb：同一支程式帶 `--destdir` 裝進打包用的暫存根，不另寫。

### Q2 從哪裡裝

現在只有 repo。條文只說「原始碼所在的地方」，不綁 git：以後的 release 壓縮檔＝repo 裡對照表列到的檔＋這支程式＋對照表，解開後跑同一支。不是 git 的來源，版本檔的 `commit` 就寫 null。這版不做 release，只是不把路堵死。

### Q3 `$AOS_HOME` 預設在哪

| 位置 | 好處 | 壞處 |
|---|---|---|
| **`~/.local/share/aos`**【推薦】 | 不用 sudo；pipx 這類使用者級安裝的慣例；跟 `~/.aos`（執行中的）分得開 | 路徑長一點；不是「sudo apt」的真位置 |
| `/usr/lib/aos` | 就是 apt 會裝的位置 | 要 sudo；原型每天改，不適合；等 .deb 再用（`--destdir` 已留路） |
| `/opt/aos` | 整包自帶 | 要 sudo，也不是 apt 的慣例 |
| `~/.aos/home` 之類 | 短、好記 | 跟第 113 段「執行中的不放 `$AOS_HOME`，例如 `~/.aos/`」攪在一起：整個 `~/.aos` 不能再當「可以整個備份或清掉的執行資料」 |
| repo 裡的 `proto9/home` | 不碰 repo 以外 | 安裝樹在原始碼裡，就是 proto8 的毛病 |

預設只是「沒給夾時」用的；任何時候都能自己給一個夾。

### Q4 `AOS_HOME`、PATH 誰設

`AOS_HOME` 一定要在 env 裡（F2：介面檔第一行靠它），所以「程式自己找自己在哪」不夠用，最少要有一行 export。

| 做法 | 評 |
|---|---|
| **裝的時候生一個 `lib/env.sh`，人 source 它**【推薦】 | 一行就好；路徑是裝的時候寫進去的絕對路徑，bash、zsh、sh 都能 source，不用猜自己在哪 |
| 只印兩行 export 讓人自己貼 | 也行，但每次切殼要打兩行 |
| 安裝程式改 rc | 不做（約束 4；proto8 也不改） |
| 把指令連進 `~/.local/bin`（pipx 的做法） | PATH 不用動，但 `AOS_HOME` 還是要設，省不到；而且移除時要多清一處 |

`env.sh` **不清別的 `AOS_*`**（proto8 env.sh 清全部，01-proto8 評為太粗）；proto8 留下的 `AOS_DAEMON`、`AOS_LLM_KERNEL` proto9 不讀，留著無害。

### Q5 抄還是連

| | 抄（像 apt） | `--link`（連回 repo） |
|---|---|---|
| 改 repo 之後 | 要重裝才生效 | 馬上生效 |
| repo 換分支、搬走 | 不受影響 | 跟著變、搬走就斷 |
| `bin/<指令>` | 連到 `../lib/<檔>` | 直接連到 repo 的那支檔 |
| `lib/`、`iface/`、`doc/` 的檔 | 抄 | 一個檔一條連結 |
| repo 新增檔 | 重裝 | 也要重跑一次（對照表有新列才會有新連結） |

兩種都要有：測試與每天開發用 `--link`，給別人或給 agent 長期用的用抄。哪個當預設是拍板題 2。連的單位是「檔」不是「夾」：`lib/` 的來源分在 repo 兩個夾（F5），整夾連不起來。

### Q6 升級、移除

| 做法 | 評 |
|---|---|
| **整棵換、整棵刪**【推薦】 | `$AOS_HOME` 裡全是裝的、裝完不再寫入，所以不用清單。升級：在 `<夾>.new` 做好 → 舊的改名 `<夾>.old` → 新的改名成 `<夾>` → 刪舊的。失敗時舊的還在 |
| 逐檔清單（dpkg、pip 的 RECORD） | 樹裡混著別人的檔才需要；這裡沒有 |
| `versions/<版>/`＋`current` 連結（Nix、Homebrew） | 能回滾，但多一層夾、`AOS_HOME` 變成連結；原型沒有「版」可言，commit 就是版。要回滾就 `git checkout` 舊 commit 再裝一次 |

換的那一下是兩次改名，中間有一瞬間 `<夾>` 不存在；正在跑的 kernel、agent 已經載入的程式不受影響，之後才去讀的檔（例如 `lib/builtin/goal_done`）會讀到新的。要完全不停就先停 kernel 再升級；這版不替它上鎖。

### Q7 版本

`lib/aos-release.json` 一個檔三個用途：記號（有它才算裝好的 aos，安裝程式只肯覆蓋、刪除有它的夾）、來源（`from`、`commit`、`dirty`、`mode`、`time`）、實作到的規範版號（`spec`）。`spec` 從對照表裡手寫的那一格照抄（程式檔頭自己寫了「kernel spec v0.1.0-v0.1.5」這類，現在沒有機器可讀的來源）。不另取 aos 的版號：commit 就是。

放 `lib/` 而不放頂層：佈局 v0.1.0 的頂層只有六個夾，不想為一個檔開例外。另一個讀法（頂層 `VERSION`，Go 的做法）列在「AI 取的」第 3 條。

### Q8 對照表與 `aos-directive`

對照表見第六節。`aos-directive`（`schema-check` 的 `$ref`、`$env` 要它，F3）：

| 做法 | 評 |
|---|---|
| **裝的時候從 `proto8/bin/` 抄一份進 `bin/`**【現在推薦】 | 它是靜態執行檔（3.2 MB），抄了就能跑；proto8 沒建好時印一行警告、照裝（沒用到 `$ref`、`$env` 的介面檔照樣能量） |
| proto9 自己用 Python 重寫 | 才算真的不靠 proto8；要先讀 proto8 的 C++ 定出 `$ref`、`$env` 的行為，另一件工作 |
| 靠 PATH 上那支 | 現況；proto8 的 bin 不在 PATH 就壞 |

### Q9 執行中的東西（`~/.aos/`）

- `~/.aos/` 是慣例，程式不寫死（agent-1207 的測試寫死 `$HOME/.aos/scratch` 是測試腳本自己的事）。
- 最上層 kernel 的根基 `~/.aos/k`：別的草稿例子都用它（F10）。短是必要的（F9）：`/home/guanyu/.aos/k` 19 個位元組，每套一層 agent 多 `/kernel/procs/<id>` 約 22 個，最後 `/agent/.sock` 12 個，上限 107——從 `~/.aos/k` 起大約能套 3 層；從 `~/.aos/scratch/agent-1207/run-…/K`（約 70 個）起只能 1 層。所以條文寫一句「路徑要短」。
- 暫存 `~/.aos/scratch/` 照舊。log 跟著各根基（`X/log`、`K/kernel/log`），沒有共用的 log 夾。
- proto8 佔的 `~/.aos/user/`、`~/.aos/stack/` 不碰；proto9 的人腦位置由 `AOS_USER` 指（使用者專區草稿），不在這份。
- 不照 XDG 拆成 state／runtime 兩處：使用者已經說了 `~/.aos/`，一處就好。
- 誰起最上層 kernel、人的殼裡要不要有一個 env 指它：是「怎麼開機」的題目，這份不定（見第九節）。

### Q10 `proto9/home` 與 `tests/aos-home.sh`

兩個都是手做的假 `AOS_HOME`，都缺 `lib/ src/ tool/ doc/`。有了安裝程式之後：

| 做法 | 評 |
|---|---|
| **`proto9/home` 的兩條連結拿掉，只留 README 指到安裝程式；`aos-home.sh` 改成叫 `proto9/install --link <暫存夾>`**【推薦】 | 假的 home 只剩一種做法，測試量的就是真的佈局 |
| `proto9/home` 留著，改成 `install --link proto9/home` 的固定目標（內容不進 git） | repo 裡有固定路徑可用；但安裝樹又回到原始碼裡，`.gitignore` 要補好幾條 |
| 都不動 | 佈局條文跟實際一直對不上 |

要注意：`aos-home.sh` 現在把 `proto9/py/` 每支可執行檔都連進 `bin/`，包括 12-06 的舊程式；`tests/run.sh`、`tests/tool.sh` 用到那些舊程式。安裝程式不裝舊的（坑 4），所以這兩個測試要嘛跟舊程式一起退場，要嘛 `aos-home.sh` 在 `--link` 之後自己再補連那幾支。動手前要先定（第九節 2）。

### Q11 跟 proto8 並存

| 做法 | 評 |
|---|---|
| **甲 一個殼一套，rc 不動**【推薦】 | proto8 完全不用改；要用 proto9 的殼 source 一行 |
| 乙 rc 現在就換成 proto9 | proto8 的 env.sh、`AGENTS.md:11`、定義裡的 `$env AOS_HOME` 都要先改，等於先動 proto8；第 114 段說過渡期 proto8 照用 |
| 丙 proto9 換變數名 | 違反第 107 段、12-06「可以用AOS_HOME」 |

甲要寫明的四件事：
1. **切過去的殼裡**：`AOS_HOME` 是 proto9，PATH 是 proto9 的 `bin/` 在最前、proto8 的還在後面。所以 `aos-user`（proto8 `frontend/bin`）照樣叫得到，它不靠 `AOS_HOME` 找自己的程式（F17）。兩邊指令名除了 `aos-directive` 沒有撞的（F18），那一支用 proto9 `bin/` 裡的。
2. **那個殼裡不要操作 proto8 的樹**（它的定義用 `$env AOS_HOME` 指檔，會指錯，F17），**也不要從那個殼開 Claude 工作**（`AGENTS.md:11` 的知識庫路徑會錯，坑 3）。
3. **子殼是混的**：再開的子殼會重跑 rc，`AOS_HOME` 被改回 proto8，但 PATH 是繼承來的、proto9 的 `bin/` 還在最前（proto8 env.sh 只在 PATH 沒有時才加）。這時直接執行介面檔會找 proto8 夾底下不存在的 `bin/schema-check`。要在子殼裡用 proto9 就再 source 一次；新開的終端機則乾淨地是 proto8。
4. **proto9 的 kernel 起的 proc**：直接繼承 env，不經過 rc，一路都是 proto9（F12）。

proto8 退場那天：rc 那段換成一行 `. ~/.local/share/aos/lib/env.sh`。

### Q12 寫成哪一塊

佈局 v0.1.1 只補「樹裡有什麼、樹外放哪」；「怎麼把樹變出來」另開一小塊「aos安裝程式」。分開的理由：以後 .deb 也能變出同一棵樹，那時安裝程式那塊可以不適用，佈局那塊照舊。兩塊都照 v0.1.0 註明「不是呼叫格式上的規範」。

## 三、比較表（各題的推薦與次佳）

| 題 | 推薦 | 次佳 | 不採 |
|---|---|---|---|
| Q1 | Python 程式＋JSON 對照表 | sh | Makefile |
| Q2 | 只做 repo；條文不綁 git | — | 現在就做 release |
| Q3 | `~/.local/share/aos` | 每次自己給夾 | `/usr/lib/aos`（等 .deb）、`~/.aos/home` |
| Q4 | 生 `lib/env.sh`，人 source | 只印兩行 export | 改 rc、連進 `~/.local/bin` |
| Q5 | 抄是預設、`--link` 開發用 | `--link` 是預設 | 只有一種 |
| Q6 | 整棵換、整棵刪 | — | 逐檔清單、多版本並存 |
| Q7 | `lib/aos-release.json` | 頂層 `VERSION` | 不記 |
| Q8 | 對照表；`aos-directive` 先從 proto8 抄 | 用 Python 重寫 | 靠 PATH |
| Q9 | `~/.aos/k`、`~/.aos/scratch/`，log 跟根基 | — | 照 XDG 拆兩處 |
| Q10 | `proto9/home` 退場、`aos-home.sh` 改叫安裝程式 | home 當 `--link` 的固定目標 | 不動 |
| Q11 | 一個殼一套 | — | 現在換 rc、換變數名 |
| Q12 | 佈局 v0.1.1＋安裝程式 v0.1.0 | 全塞進佈局 v0.1.1 | — |

## 四、條文擬稿（全部【擬】；名字與版號是 AI 取的，進 UA 時要重對——今天別的草稿可能已經用掉下一號）

```
aos安裝佈局（$AOS_HOME）v0.1.1（同v0.1.0，加上以下；不是呼叫格式上的規範）【擬】：
    1.AOS_HOME要在env裡（絕對路徑），程式不猜；它照env一路往下傳，kernel、agent、工具、hook都拿得到。
    2.$AOS_HOME/bin/ 只放人會打的指令，可以是連結；程式本身與程式庫放 lib/。
    3.$AOS_HOME/lib/aos-release.json：這棵樹的記號與版本，有這個檔才算一棵裝好的aos。
        內容：{"from": 從哪裡裝的, "commit": ..., "dirty": true|false, "mode": "copy"|"link", "time": ..., "spec": {規範名: 實作到的版號}}
    4.$AOS_HOME/lib/env.sh：source它，就設好AOS_HOME、把bin/放到PATH最前面。只做這兩件事。
    5.$AOS_HOME裡全是裝進去的東西，裝完不再寫入：整棵樹可以整個換掉、整個刪掉。
    6.執行中的東西，慣例放 ~/.aos/（程式不寫死這個路徑）：
        最上層kernel的根基：~/.aos/k。路徑要短（.sock的路徑有長度上限）。
        暫存：~/.aos/scratch/。
        log跟著各自的根基，沒有共用的log夾。

aos安裝程式v0.1.0（把$AOS_HOME變出來；不是呼叫格式上的規範）【擬】：
    1.aos-install [--link] [<夾>]：把aos裝成<夾>，佈局照安裝佈局。<夾>沒給是 ~/.local/share/aos。不看env的AOS_HOME。不用sudo。
        預設是抄一份（像apt）；--link 是每個檔連回原始碼所在的地方，改了原始碼馬上生效（開發用）。
    2.<夾>只能是：不存在、空的、或已經是一棵裝好的aos。其他的拒絕，返回碼非0。
    3.再裝一次就是升級：先在旁邊做好新的一棵，再整棵換掉。做到一半失敗，舊的那棵照舊。
    4.aos-install --remove [<夾>]：整棵刪掉；不是裝好的aos就拒絕。~/.aos/ 不碰。
    5.aos-install --info [<夾>]：印那棵樹的 lib/aos-release.json。
    6.不改使用者的殼設定檔；裝完印出要source的那一行。
    7.--destdir <D>：實際寫到 <D><夾>，寫進檔案裡的路徑照<夾>（打包用）。
    8.哪個檔裝到哪裡，寫在一份對照表裡；沒列的不裝。
```

條文裡的 `aos-install`：在 repo 裡是 `proto9/install`，裝好之後是 `$AOS_HOME/bin/aos-install`（同一支）。抄的那棵沒有原始碼在旁邊，所以它的 `aos-install` 只能 `--info`、`--remove`；要升級回 repo 跑。

## 五、示範操作

```
# 裝（抄一份到預設位置）
$ cd ~/repo/aos && proto9/install
installed: /home/u/.local/share/aos  (copy, commit 0c07a8c73, dirty)
to use it in this shell:   . /home/u/.local/share/aos/lib/env.sh

# 開發時改成連回 repo（同一個位置，再裝一次就換掉）
$ proto9/install --link

# 這個殼用 proto9；rc 不動，別的殼照舊是 proto8
$ . ~/.local/share/aos/lib/env.sh
$ echo $AOS_HOME                  # /home/u/.local/share/aos
$ aos-install --info              # 哪個 commit、抄或連、實作到哪幾版規範
$ $AOS_HOME/iface/tool 某工具; echo $?        # 介面檔直接執行
$ kernel ~/.aos/k &                           # 最上層 kernel
$ aoscall ~/.aos/k kernel exec $AOS_HOME/src/agent
$ aos-user ls                     # proto8 的，照樣叫得到

# 升級：repo 拉新的之後再裝一次（--link 的那棵只有對照表變了才需要）
$ git pull && proto9/install

# 移除
$ aos-install --remove
removed: /home/u/.local/share/aos   (~/.aos is left alone)

# 另裝一棵到別處試（測試就是這樣做暫存的 home）
$ proto9/install --link /tmp/x/home && . /tmp/x/home/lib/env.sh
```

## 六、repo → 佈局對照表（現在的原型；`py`＝`proto9/py`，`a7`＝`proto9/experiments/agent-1207`）

| 佈局 | 內容 | 來自 |
|---|---|---|
| `bin/` | `schema-check`、`iface-check`、`iface-ls`、`iface-test` → `../lib/` 同名 | `py/` |
| `bin/` | `kernel`、`aoscall`、`layout-check` → `../lib/` 同名 | `a7/` |
| `bin/` | `aos-install` → `../lib/aos-install` | `proto9/install` |
| `bin/` | `aos-directive`（抄的執行檔，不是連結） | `proto8/bin/aos-directive` |
| `lib/` | 上面七支程式本身；`iface_lib.py` | `py/` |
| `lib/` | `agent-src`、`agent.py`、`aoslib.py`、`kernlib.py`、`builtin/goal_done`、`builtin/goal_remind`、`llm/litellm` | `a7/` |
| `lib/` | `aos-release.json`、`env.sh`（裝的時候生的）；`install.json`（對照表抄一份） | 安裝程式 |
| `src/agent/` | 一份出廠的原始碼夾：`.exec` → `../../lib/agent-src`、`agent/system.md`、`agent/llm`（一行 `../../../lib/llm/litellm`） | 新的 `proto9/dist/src/agent/`（要新做，3 個小檔） |
| `src/kernel` | **現在沒有東西可放**：`kernel` 是帶 argv 的指令（`kernel K`），不是能被 `kernel exec` 起的原始碼夾。先放 `bin/kernel`，`src/kernel` 等它有那個形狀再補 | — |
| `tool/` | 空夾（還沒有出廠工具包；`tool/agent/compact` 等用量草稿定了再加一列） | — |
| `iface/` | `tool`、`tools` | `proto9/iface/` |
| `doc/` | `spec/` 五份（README、concept、iface、obey、tool）與 UA 條文那一份 | `proto9/spec/`、`proto9/user-advice/` |

**不裝的**：
- 12-06 舊程式：`py/aos-kernel`、`aos-kclient`、`aos_kernel_lib.py`、`agent`、`agent-client`、`aos-call`、`tool-call`、`tool-ls`、`tool_lib.py`、`fake-llm`（跟新的 `agent`、`kernel` 名字會撞，也不合現在的條文）。
- 測試與夾具：`py/tests/`、`py/alice/`、`iface/tools-cases`、`a7/run.sh`、`real.sh`、`out.txt`、`real-out.txt`、`a7/fake-llm`、`a7/tools/`（add、echo、fail、notool、sleep）、`a7/defs/alice`。
- 文件與其他：各 README、`docs/pages/`、`experiments/` 其餘各夾、`__pycache__`。

對照表裡現在有很多 `experiments/agent-1207/` 的路徑；原型搬家時只改對照表（坑 5）。別的草稿加的東西（`bin/aos-user`、`src/llm`、`iface/{proc,kernel,agent,eca,tooldef,root}`、`tool/agent/compact`，F11）做出來時各加一列。

## 七、拍板題初稿（5 題）

**第 1 題　沒給夾時，裝到哪裡**
- 甲【推薦】`~/.local/share/aos`。不用 sudo；跟 `~/.aos/`（執行中的）分開。
- 乙 沒有預設，每次都要自己給夾。不會裝錯地方；每次多打一段。
- 丙 `/usr/lib/aos`（真的 apt 位置）。要 sudo，原型階段每次升級都要；建議等 .deb。
理由：甲現在就能用，丙以後用 `--destdir` 打包時照樣走得到。

**第 2 題　預設是抄還是連**
- 甲【推薦】預設抄（像 apt），開發與測試自己加 `--link`。「裝」的意思從現在到 .deb 都一樣；你平常用的那棵裝一次 `--link` 就不用再管。
- 乙 原型階段預設連，要抄才加 `--copy`。少打一個旗標；但「裝好」的那棵會跟著 repo 換分支而變，給 agent 長期用時要記得加 `--copy`。
理由：兩種都會做，只差預設。

**第 3 題　`proto9/home` 怎麼辦**
- 甲【推薦】退場：兩條連結拿掉，只留 README 說「用 `proto9/install --link <夾>`」；`tests/aos-home.sh` 改成叫安裝程式。
- 乙 留著當 `--link` 的固定目標（`proto9/install --link proto9/home`，內容不進 git）。repo 裡有固定路徑；安裝樹又在原始碼裡。
- 丙 都不動，安裝程式另做。兩套假的 home 繼續跟佈局對不上。

**第 4 題　過渡期怎麼跟 proto8 並存**
- 甲【推薦】一個殼一套：rc 照舊 proto8，要用 proto9 的殼 source `lib/env.sh`；`aos-user` 用 proto8 的。那個殼裡不操作 proto8 的樹、不開 Claude 工作。proto8 退場那天才改 rc。
- 乙 現在就把 rc 換成 proto9。要先改 proto8 的 env.sh、AGENTS.md、定義裡指 `AOS_HOME` 的地方。
理由：第 114 段說過渡期 proto8 的 `aos-user` 照用；甲一行 proto8 都不用動。

**第 5 題　`aos-directive`（`schema-check` 的 `$ref`、`$env` 靠它，現在是 proto8 編出來的）**
- 甲【推薦】先從 `proto8/bin/` 抄一份進 `$AOS_HOME/bin/`；proto9 自己重寫另外排。
- 乙 這次就用 Python 在 proto9 重寫，安裝完全不靠 proto8。要先把 `$ref`、`$env` 的行為從 proto8 的 C++ 讀出來定清楚，是另一件工作。
理由：要取代 proto8，乙遲早要做；只是不必卡住安裝。

**不問，AI 取的（做了會報）**

1. 安裝程式在 repo 是 `proto9/install`、對照表 `proto9/install.json`、裝好後叫 `aos-install`；旗標 `--link`、`--remove`、`--info`、`--destdir`。
2. 程式檔放 `lib/`、`bin/` 是相對連結（抄的那棵整個搬家後連結還對，只有 `lib/env.sh` 裡的路徑要重生）。
3. 記號與版本檔叫 `lib/aos-release.json`，不放頂層；鍵名 `from`、`commit`、`dirty`、`mode`、`time`、`spec`。
4. `spec` 那格的版號是對照表裡手寫的，照程式檔頭自己說的填。
5. `lib/env.sh` 裡的路徑是裝的時候寫死的絕對路徑；不清別的 `AOS_*`；同一個殼 source 兩次不重複加 PATH。
6. 升級用兩次改名（`<夾>.new`、`<夾>.old`），不上鎖、不留舊的那棵；多版本並存與回滾不做。
7. `aos-directive` 找不到時印一行警告、照裝。
8. `--link` 的單位是檔；`src/agent/` 這種夾是真的夾，裡面的檔才是連結。
9. 不檢查相依（只要 `python3`）；`litellm` 要的本機 proxy 不歸安裝管。
10. `doc/` 先放 `spec/` 五份與 UA 條文那份；`tool/` 是空夾。
11. `src/kernel` 這版沒有；`kernel` 放 `bin/`。
12. `~/.aos/k`、`~/.aos/scratch/` 安裝程式不建，誰用誰建。
13. 出廠原始碼在 repo 裡放 `proto9/dist/src/agent/`。

## 八、原型改動估計（只估，沒動）

| 檔 | 做什麼 | 約幾行 |
|---|---|---|
| `proto9/install`（新） | 讀對照表；解析旗標；檢查目標夾（不存在／空／有記號）；在 `<夾>.new` 鋪樹（抄或連、`bin/` 連結、抄 `aos-directive`）；寫 `aos-release.json`（`git rev-parse`、`git status --porcelain`）與 `env.sh`；兩次改名換上；`--remove`、`--info`、`--destdir`；印下一步 | 170 |
| `proto9/install.json`（新） | 對照表：每列「來源 → 佈局位置」、哪些是 `bin/` 指令、`spec` 版號 | 45 |
| `proto9/dist/src/agent/`（新） | `.exec` 連結、`agent/system.md`、`agent/llm` | 3 個小檔 |
| `proto9/py/tests/install.sh`（新） | 約 16 個測項：抄與連各裝一次、六個夾都在、`bin/` 每支跑得起來、介面檔直接執行回 0、`src/agent` 用假 llm 能 `agent ask`、再裝一次內容換新、目標不是 aos 的夾會拒絕（含指到有 `install.py` 的假 proto8 夾）、env 有 `AOS_HOME` 也不照它裝、`--remove` 只刪有記號的、`--destdir`、`env.sh` source 兩次 PATH 不重複 | 90 |
| `proto9/py/tests/aos-home.sh` | 改成叫 `proto9/install --link "$1"` 再 source 它的 `env.sh` | 11 → 約 6 |
| `proto9/home/` | 拿掉 `bin`、`iface` 兩條連結，README 改寫（照第 3 題） | — |
| `proto9/py/schema-check`、`iface-test`、`a7/*` | 不用改（import 靠 realpath，`aos-directive` 本來就先找 `$AOS_HOME/bin`） | 0 |

程式合計約 220 行、測試約 90 行。全部在暫存夾裡驗，不碰 `~/.local`、`~/.aos`。

## 九、證據不足與沒處理的

1. **沒做實驗**：「程式檔放 `lib/`、`bin/` 連過去就不用改 import」是照 F4 與我看到的四支程式開頭（`realpath(__file__)`）推的；`agent.py` 找 `builtin/`、`goal_done` 找上一層也是照同一招，推得通，但沒有真的鋪一棵跑過。
2. **舊測試**：`py/tests/run.sh`、`tool.sh`、`schema-check.sh` 與三個實驗的 `run.sh` 提到 12-06 舊程式或 `aos-home.sh`；改 `aos-home.sh` 之前要逐個看它們要不要舊程式在 `bin/`。
3. **`src/kernel`**：佈局 v0.1.0 舉了這個例子，但現在的 `kernel` 不是原始碼夾的形狀。是條文的例子要改，還是 kernel 要能被 `kernel exec` 起，沒有答案。
4. **最上層 kernel 誰起、人的殼裡用什麼指它**（例如 `AOS_KERNEL=~/.aos/k`）：是開機的題目，這份只定了位置的慣例。
5. **`src/agent` 的預設 llm**：寫成 `lib/llm/litellm` 是因為原型只有這一支真的；它寫死本機 proxy 與模型名，當出廠預設合不合適要等 llm kernel 草稿（`src/llm`）定。
6. **業界那份全憑記憶**；這份只用了大方向（安裝樹與執行資料分開、source 一個 env 檔、整棵換、`DESTDIR`），沒有照抄細節。
7. **`.sock` 路徑長度的算法**是用 8 個字的 id 粗估的，實際的 id 長度與 `/proc/self/fd` 繞法（洞 83）會讓數字不同；「要短」這個結論不變。
8. **版號**：安裝佈局 v0.1.1 與「aos安裝程式 v0.1.0」沒有跟今天其他草稿對過；別的草稿往 `$AOS_HOME` 加東西（F11）時若也開了佈局新版，進 UA 時要合成一版。
