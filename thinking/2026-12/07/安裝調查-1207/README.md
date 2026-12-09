這夾是「安裝 aos」的調查與擬稿：`$AOS_HOME` 怎麼變成 apt 裝完的樣子，取代 proto8 的 install.py。這份是給使用者看的入口：結論、擬稿、方案比較、拍板題、各檔連結。

**已定案（12-08 第 192 段「都用推薦。」）**：佈局寫成「aos安裝佈局（$AOS_HOME）v0.1.1」（同 v0.1.0，加 5 條），在 `proto9/user-advice/20261207-aos呼叫格式.md`；安裝程式不寫成條文，下面擬稿的「aos安裝程式」、`aos-release.json`、`env.sh`、`~/.aos/k` 都改成程式 README 的做法。6 題都照 05 的推薦（推薦全是 AI 推的）；`proto9/home` 退場只記決定、沒動。條文、6 題結果、README 做法清單、出廠附的東西（含 mail 改丙後多的 `.exec`）、拿不準的看 [06-第192段定案](06-第192段定案.md)。

（以下是答題前的草擬，留著當想法。）

題目原話：
- 第 112 段：「…然後這題：我預期是$AOS_HOME就是一個有bin, lib, tool, src等等的東西，想想看，就是我們sudo apt安裝之後會長啥樣的」
- 第 113 段：「甲」（bin／lib／src／tool／iface／doc，執行中的不放 `$AOS_HOME`，例如 `~/.aos/`）→ UA「aos安裝佈局（$AOS_HOME）v0.1.0」
- 第 124 段：「…但剩下的都得做。」（安裝在剩下的清單裡）；第 129 段：「剩下的就一次全派出去吧」

全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動，這台機器上沒裝任何東西（`~/.local`、`~/.aos` 都沒碰；只在暫存夾手鋪一棵試過）。網頁：[`proto9/docs/pages/drafts-1207/install.html`](../../../../proto9/archive/docs/pages/drafts-1207/install.html)。

## 結論

1. **安裝程式就是 repo 裡的一支 `proto9/install`（Python，只用標準庫），加一份對照表 `proto9/install.json`**（repo 的哪個檔裝到哪裡）。不用 make，也先不做 .deb。不過留了 `--destdir`，以後打包時用得到。
2. **預設裝到 `~/.local/share/aos`，不用 sudo。** 它不看 env 的 `AOS_HOME`，因為你殼裡那個現在是 proto8 的夾，照它裝就會寫進 proto8。
3. **預設是抄一份**，跟 apt 一樣，改了 repo 要重裝才生效。**`--link` 是每個檔連回 repo**，改了馬上生效，給開發和測試用。
4. **程式本體放 `lib/`，`bin/<指令>` 是連到 `../lib/` 的連結**，原型的 import 幾乎不用改。已在暫存夾手鋪一棵驗過：kernel 起得來、`kernel exec $AOS_HOME/src/agent` 起得來、`agent ask` 答得出來。唯一要改的是 `iface/tool` 的 1 行。
5. **整棵樹是一個單位。** 升級＝旁邊做好新的一棵再整棵換；移除＝整棵刪，執行中的東西都在 `~/.aos/`，不受影響。`lib/aos-release.json` 同時是記號和版本：有它才算裝好的 aos，裡面記著哪個 commit、抄或連、實作到哪幾版規範。
6. **`AOS_HOME` 和 PATH 由 `lib/env.sh` 設**，source 一行就好。安裝程式不改你的 rc。
7. **過渡期一個殼一套**：rc 照舊是 proto8；要用 proto9 的那個殼 source `env.sh`，proto8 的 `aos-user` 在那個殼裡照樣叫得到。
8. **執行中的東西照慣例放 `~/.aos/`**：最上層 kernel 在 `~/.aos/k`（要短，`.sock` 路徑有長度上限），暫存放 `~/.aos/scratch/`，log 跟著各自的根基。proto8 的 `~/.aos/user`、`~/.aos/stack` 不碰。

## 擬稿（全部【擬】；名字與版號是 AI 取的，進 UA 時照當時順序再對一次）

```
aos安裝佈局（$AOS_HOME）v0.1.1（同v0.1.0，加上以下；不是呼叫格式上的規範）【擬】：
    1.AOS_HOME要在env裡（絕對路徑，不能有空白），程式不猜；它照env一路往下傳，kernel、agent、工具、hook都拿得到。
    2.$AOS_HOME/bin/ 只放人會打的指令，可以是連結；程式本身與程式庫放 lib/。
    3.kernel是指令，放bin/；src/放能被kernel exec起的原始碼夾，例如 src/agent。
    4.$AOS_HOME/lib/aos-release.json：這棵樹的記號與版本，有這個檔才算一棵裝好的aos。
        內容：{"from": 從哪裡裝的, "commit": ..., "dirty": true|false, "mode": "copy"|"link", "time": ..., "spec": {規範名: 實作到的版號}}
    5.$AOS_HOME/lib/env.sh：source它，就設好AOS_HOME、把bin/放到PATH最前面。只做這兩件事。
    6.$AOS_HOME裡全是裝進去的東西，aos的程式不往裡寫：整棵樹可以整個換掉、整個刪掉。
    7.執行中的東西，慣例放 ~/.aos/（程式不寫死這個路徑）：
        最上層kernel的根基：~/.aos/k。路徑要短（.sock的路徑有長度上限）。
        暫存：~/.aos/scratch/。
        log跟著各自的根基，沒有共用的log夾。
        金鑰與每台機器自己的設定也不放$AOS_HOME。

aos安裝程式v0.1.0（把$AOS_HOME變出來；不是呼叫格式上的規範）【擬】：
    1.aos-install [--link] [<夾>]：從原始碼所在的地方跑，把aos裝成<夾>，佈局照安裝佈局。<夾>沒給是 ~/.local/share/aos。不看env的AOS_HOME。不用sudo。
        預設是抄一份（像apt）；--link 是每個檔連回原始碼，改了原始碼馬上生效（開發用）。
    2.<夾>只能是：不存在、空的、或已經是一棵裝好的aos；路徑不能有空白。其他的拒絕，返回碼非0。
    3.再裝一次就是升級：先在旁邊做好新的一棵，再整棵換掉。做到一半失敗，舊的那棵照舊。
    4.aos-install --remove [<夾>]：整棵刪掉；不是裝好的aos就拒絕。~/.aos/ 不碰。
    5.aos-install --info [<夾>]：印那棵樹的 lib/aos-release.json。
    6.不改使用者的殼設定檔；裝完印出要source的那一行。
    7.--destdir <D>：實際寫到 <D><夾>，寫進檔案裡的路徑照<夾>（打包用）。
    8.哪個檔裝到哪裡，寫在一份對照表裡；沒列的不裝。
```

`aos-install` 在 repo 裡是 `proto9/install`，裝好後是 `$AOS_HOME/bin/aos-install`。抄的那棵旁邊沒有原始碼，所以它只能用 `--info` 和 `--remove`，要裝或升級得回 repo 跑。

例子：

```
$ cd ~/repo/aos && proto9/install                  # 抄一份到 ~/.local/share/aos
installed: /home/u/.local/share/aos  (copy, commit 0c07a8c73, dirty)
to use it in this shell:   . /home/u/.local/share/aos/lib/env.sh

$ . ~/.local/share/aos/lib/env.sh                  # 只有這個殼用 proto9；別的殼照舊是 proto8
$ kernel ~/.aos/k &                                # 最上層 kernel（要在 proto9 的殼起，它的 agent 才拿得到對的 AOS_HOME）
$ aoscall ~/.aos/k kernel exec $AOS_HOME/src/agent # 回 id：agent
$ aoscall ~/.aos/k/kernel/procs/agent agent ask 你好
$ aos-user ls                                      # proto8 的，照樣叫得到

$ git pull && proto9/install                       # 升級：再裝一次
$ aos-install --remove                             # 移除整棵；~/.aos 不碰
$ proto9/install --link /tmp/x/home                # 開發、測試用：每個檔連回 repo
```

裝進去的是什麼（現在的原型）：`bin/` 有 `schema-check`、`iface-check`、`iface-ls`、`iface-test`、`kernel`、`aoscall`、`layout-check`、`aos-install`，都連到 `lib/`，另外抄一支 `aos-directive`；`lib/` 放這些程式本身、`agent.py`、`aoslib.py`、`kernlib.py`、`agent-src`、`builtin/`、`llm/litellm`；`src/agent/` 是一份出廠的原始碼夾；`iface/` 放 `tool`、`tools`；`doc/` 放 spec 與 UA 條文；`tool/` 是空夾。**不裝**的有：12-06 的舊程式（`aos-kernel`、`agent`、`tool-call`…，新舊名字會撞）、測試和夾具、`aos-user`（等 proto9 的人腦 B 做好）。完整表見 04-細化（中間稿已刪，看 git 歷史） 第七節。

## 方案比較

| 題 | 推薦 | 次佳 | 不採 |
|---|---|---|---|
| 安裝程式 | **Python 一支＋JSON 對照表** | POSIX sh | `make install`（沒東西要編，對照表寫在 Makefile 難讀） |
| 從哪裝 | **repo；條文不綁 git**，以後的壓縮檔跑同一支 | — | 現在就做 release、.deb |
| 預設位置 | **`~/.local/share/aos`** | 每次自己給 | `/usr/lib/aos`（要 sudo，等 .deb）、`~/.aos/home`（跟執行中的混） |
| AOS_HOME、PATH | **`lib/env.sh`，source 一行** | 印兩行 export | 改 rc、連進 `~/.local/bin`（`AOS_HOME` 還是要設） |
| 抄或連 | **預設抄，`--link` 開發用** | 預設連 | 只有一種 |
| 升級、移除 | **整棵換、整棵刪** | — | 逐檔清單（樹裡沒別人的檔，用不到）、多版本並存＋`current` 連結（原型沒有版可言） |
| 版本 | **`lib/aos-release.json`**（記號兼版本） | 頂層 `VERSION` | 不記 |
| aos-directive | **先從 proto8 抄** | 用 Python 重寫 | 靠 PATH |
| 執行中的 | **`~/.aos/k`、`~/.aos/scratch/`，log 跟根基** | — | 照 XDG 拆兩處（你已說 `~/.aos/`） |
| proto9/home | **退場，改叫安裝程式** | 當 `--link` 固定目標 | 不動 |
| 並存 | **一個殼一套** | — | 現在換 rc、換變數名（違反第 108 段） |

## 拍板題（5 題）

「第 N 段」指你這次回答的段號。

**第 1 題　沒給夾時裝到哪裡**
- 甲【推薦】`~/.local/share/aos`：不用 sudo；跟 `~/.aos/`（執行中的）分開。
- 乙　沒有預設，每次都自己給夾：不會裝錯；每次多打一段。
- 丙　`/usr/lib/aos`（真的 apt 位置）：要 sudo，原型每次升級都要；建議等做 .deb 再用。

理由：甲現在就能用；丙以後打包時用 `--destdir` 照樣做得到。

**第 2 題　預設抄還是連**
- 甲【推薦】預設抄（像 apt），開發與測試加 `--link`。
- 乙　原型階段預設連，要抄才加 `--copy`：少打一個旗標；但「裝好的」那棵會跟著 repo 換分支而變，給 agent 長期用時要記得加 `--copy`。

理由：「裝」的意思從現在到 .deb 都一樣。你自己天天改的那棵，裝一次 `--link` 就不用再管。

**第 3 題　`proto9/home` 怎麼辦**
- 甲【推薦】退場：拿掉 `bin`、`iface` 兩條連結，README 改成「用 `proto9/install --link <夾>`」；`tests/aos-home.sh` 改叫安裝程式。
- 乙　留著當 `--link` 的固定目標（內容不進 git）：repo 裡有固定路徑；但安裝樹又回到原始碼裡，`.gitignore` 要補。
- 丙　都不動：兩套手做的 home 繼續缺 `lib/ src/ tool/ doc/`，跟佈局對不上。

理由：假的 home 只剩一種做法，測試量的就是真的佈局。

**第 4 題　過渡期怎麼跟 proto8 並存**
- 甲【推薦】一個殼一套：rc 照舊是 proto8，要用 proto9 的殼 source `lib/env.sh`。在那個殼裡不操作 proto8 的樹，也不開 Claude 工作（`AGENTS.md:11` 讀 `$AOS_HOME/knowledge`）。從那個殼再開的子殼會被 rc 改回 proto8 的 `AOS_HOME`，要再 source 一次。proto8 退場那天，rc 那段換成這一行。
- 乙　現在就把 rc 換成 proto9：要先改 proto8 的 env.sh（它沒看到 `install.py` 就拒絕）、`AGENTS.md`、proto8 定義裡指 `AOS_HOME` 的地方，等於先動 proto8。

理由：第 114 段說過渡期 proto8 的 `aos-user` 照用；甲一行 proto8 都不用改。兩邊的指令名除了 `aos-directive` 都沒撞（帶隊逐一比過）。

**第 5 題　`aos-directive`（`schema-check` 處理 `$ref`、`$env` 靠它，現在是 proto8 編出來的 C++ 執行檔）**
- 甲【推薦】先從 `proto8/bin/` 抄一份進 `bin/`，proto9 自己重寫另外排。proto8 沒編過時印警告、照裝。
- 乙　這次就用 Python 重寫：安裝完全不靠 proto8；但要先把 `$ref`、`$env` 的行為從 C++ 讀清楚，是另一件工作。

理由：要取代 proto8，乙遲早要做；只是不必卡住安裝。

**不問，AI 取的（做了會報）**：
- 名字：`proto9/install`、`proto9/install.json`、裝好後叫 `aos-install`。旗標 `--link`、`--remove`、`--info`、`--destdir`。記號兼版本檔 `lib/aos-release.json`，放 `lib/` 而不放頂層，因為頂層只有那六個夾。
- 程式放 `lib/`，`bin/` 用相對連結連過去。kernel 放 `bin/`；佈局 v0.1.0 舉的 `src/kernel` 這版先沒有，因為現在的 kernel 是指令（`kernel K`），不是能被 `kernel exec` 起的原始碼夾。
- 抄的那棵在裝的時候就編好 `.pyc`。實驗看到 Python 會在 `lib/` 寫 `.pyc`，跟「aos 的程式不往裡寫」相反。
- `tool_lib.py` 照裝；`iface/tool` 第 18 行改成先找 `../lib` 再找 `../py`。實驗看到抄的那棵跑 `iface/tool` 會 `ModuleNotFoundError`。
- 夾的路徑有空白就拒絕，因為 `env -S ${AOS_HOME}/bin/schema-check` 會在空白處切開。
- `aos-user` 等 proto9 的人腦 B 做好才放進 `bin/`。不然在 proto9 的殼裡它會蓋掉 proto8 那支。
- 金鑰與每台機器自己的設定不放 `$AOS_HOME`。
- `lib/env.sh` 不清別的 `AOS_*`；source 兩次 PATH 不重複。
- 升級用兩次換名，不上鎖、不留舊的。有 kernel 正從那棵在跑也不擋，文件寫「先停 kernel」。
- `~/.aos/k`、`~/.aos/scratch/` 不由安裝程式建，誰用誰建。
- 出廠原始碼夾在 repo 放 `proto9/dist/src/agent/`；`tool/` 先是空夾；`doc/` 先放 spec 五份與 UA 條文。
- 舊測試要用的 12-06 程式，由 `aos-home.sh` 在 `--link` 之後補連，直到那些程式退場。

全部細節見 04-細化（中間稿已刪，看 git 歷史） 第三、五、八節。

## 證據不足

- **只手鋪過抄的那種**，安裝程式本身還沒寫，升級時的換名、`--destdir` 都沒跑過。`--link` 那種等於 `tests/aos-home.sh` 每天在用的做法。
- **最上層 kernel 誰起、人的殼裡用什麼指它**（例如設 `AOS_KERNEL=~/.aos/k`）是「怎麼開機」的題目，這份只定了位置的慣例。
- **`src/agent` 的預設 llm** 寫成 `lib/llm/litellm`，因為原型只有這一支是真的。它寫死本機 proxy 與模型名，當出廠預設合不合適，要等 llm kernel 草稿（`src/llm`）定。
- **`spec` 那格的版號**要人手寫在對照表裡，照程式檔頭自己說的填。現在沒有機器讀得到的來源。
- 業界那份全憑記憶，沒有上網查。只拿了大方向：安裝樹與執行資料分開、source 一個 env 檔、整棵換、`DESTDIR`。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| 01-蒐集-規範與原型（中間稿已刪，看 git 歷史） | 佈局條文逐字；原型哪裡讀 `AOS_HOME`、哪裡寫死 `~/.aos`；`proto9/home` 與 `aos-home.sh`；別的草稿往 `$AOS_HOME` 塞了什麼；11 個沒定的 | sonnet |
| 01-蒐集-proto8（中間稿已刪，看 git 歷史） | install.py 逐步、env.sh、實際裝出來的樹與 `~/.aos`、`aos-user` 與撞名、好用的與該丟的 | sonnet |
| 01-蒐集-業界（中間稿已刪，看 git 歷史） | FHS、XDG、git、rustup、nvm、Go、Nix、stow、pipx、Homebrew、dpkg、`make install DESTDIR`、Erlang release、venv（憑記憶） | sonnet |
| 02-匯總（中間稿已刪，看 git 歷史） | 事實 F1～F20、約束、題目 Q1～Q12、候選做法、帶隊先看到的六個坑 | opus（帶隊） |
| 03-fable方案（中間稿已刪，看 git 歷史） | Q1～Q12 評估與比較表、條文初稿、示範、對照表初稿、拍板題初稿、改動估計 | fable |
| 04-細化（中間稿已刪，看 git 歷史） | 暫存夾實驗 X1～X11、補正 K1～K9、對別的草稿、邊緣 E1～E9、條文定稿、對照表定稿、拍板題定稿 | opus |
