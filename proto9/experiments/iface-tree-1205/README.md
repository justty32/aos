介面原型第五版（12-05）：照 `spec/iface.md` 做的檢查程式，介面是資料夾或 `.schema.json`，拿去量一個物件路徑。

# iface-tree-1205：介面原型第五版

**結論：能跑。`./run.sh` 114 項都照預期（家機 12-05 晚，`out.txt`；前一版 106 項，這次照第 54、55 段加第 4 節 6 項〔空行跟 `{}` 一樣、`true`／`false` 回 2〕、第 5 節 2 項〔`all_required` 那層要是資料夾〕）。** 檢查程式 `aos-fits` 一支 python，158 行；它不自己量，先把資料夾寫的介面翻成一份 JSON Schema，然後跟 `.schema.json` 走同一條路——組裝與 meta-schema 用 [`../iface-spec-1205/check.py`](../iface-spec-1205/check.py)，量物件用 [`../iface-spec-1205/fits.py`](../iface-spec-1205/fits.py)，兩支原樣 import、沒抄（12-05 第 54 段起 `fits.py` 多了「`all_required` 那層要是資料夾」）。一次檢查約 70 ms（大多是載 `jsonschema`）。

條文在 [`spec/iface.md`](../../spec/iface.md)，原話在 [介面表示規範-1205](../../../proto8/thinking/2026-12/05/介面表示規範-1205.md)（第 1～21 段）。條文標「定」的照做；標【擬】的照條文寫的做；條文沒說的照最單純的做，列在最後「拿不準」。小原型，丟掉也不可惜。

## 放哪

前四版都在 [`iface-tree-1204/`](../iface-tree-1204/README.md) 同一夾裡覆蓋，舊版靠 commit 找回。這次不准動第四版，所以開新夾 `iface-tree-1205/`（名字照實驗夾「名字-日期」的慣例），第四版原封不動。

```
iface-tree-1205/
├── aos-fits     檢查程式
├── iface/       五個好介面，資料夾與 .schema.json 各寫一次（kernel-a01、kernel-a02、procs-a01、proc-a01、agent-a01）；
│                外加檢查本身的介面 fits-a01.schema.json（只寫 .schema.json，規範 §9）
├── bad/         放得進 git 的壞介面（第一行壞、程式失敗、.aos/mode 太短、override 繞圈、退休的 .aif 與第四版 <名>.json）
├── run.sh       一鍵跑全部；物件與要特殊權限的介面臨時建在 mktemp 夾，跑完刪掉
└── out.txt      上一次 run.sh 的結果
```

## 怎麼跑

要 python3 的 `jsonschema`，與 proto8 的 `aos-directive`（`aos-fits` 自己把 repo 的 `proto8/bin` 加進 PATH，先在 proto8 跑過 `install.py`）。

```
./aos-fits <物件路徑> <介面>      # 0 合；1 不合，一行一個「路徑: 原因」；2 用錯、打不開、介面寫壞
./aos-fits --run=no --wait=1 <物件路徑> <介面>   # 選項（規範 §9）：不執行帶 x 的葉子；執行的葉子最多等幾秒（預設 yes、5）
./aos-fits --schema <介面>        # 印出組好的那份 JSON Schema（檢查用的就是它）
./run.sh > out.txt 2>&1           # 全部例子；最後一行「N as wanted, M not」，M 不是 0 就回 1
```

`<介面>` 是資料夾、`.schema.json`、或其他任何檔（一個葉子的介面）；不帶 `/` 的當名字，先找 `iface/<名>/`，再找 `iface/<名>.schema.json`。

```
$ aos-fits obj/K1 kernel-a02
  procs: missing
  procs_ctl: missing
  -> 1
$ aos-fits obj/Knox kernel-a01
  exec: mode is -rw-r--r--, want aaaxaaaaaa
  -> 1
$ aos-fits obj/R bad/firstline-text
  aos-fits: bad/firstline-text/x: the first line is neither empty nor one JSON object
  -> 2
```

## 做了什麼（對到條文）

- **兩種寫法、一條路**：資料夾翻成 JSON Schema（每個資料夾節點帶 `".aos": {"all_required": true}`，所以看得到的成員都必須有），再跟 `.schema.json` 一起：組裝（`$ref`、`$env` 交給 `aos-directive`，`$override` 照 check.py）→ meta-schema → 量物件。`run.sh` 第 2 節：10 個物件 × 3 個介面、再加 3 個，資料夾版與 `.schema.json` 版的結束碼與每一行都一樣（33 項）。
- **節點自己的權限是要求，擁有者、群組寫了才看**（§2、§3.3；owner、group 定・12-05 第 41 段）：資料夾節點要整個 `mode`（含第一個字 `d`）一樣；葉子的第一個字換成 `a`（§4.2，只要「要在」，物件那邊是檔是夾都行——`Kdir` 的 `exec` 是資料夾照樣合 kernel-a01）。`.aos/mode`、`.aos/owner`、`.aos/group` 或葉子第一行的 JSON 蓋過它。
- **`.aos/`**：`name`、`description`、`format`、`mode`、`owner`、`group` 讀成字串（不套第一行規則）；`.aos/.aos` 是物件自己的 `.aos`；`required`（一行一個名字）、`additionalProperties`（一棵樹，或一行 `false`）、`allOf`、`anyOf`（夾裡每一項一棵樹）、`override`（一行一個介面名）。不認得的名字不管。設了 `additionalProperties` 時，物件自己的 `.aos` 不算「其他成員」（open 小【擬】9）。
- **葉子先 x 後 r**（§4.3）：有 x 就直接 execve（不經 sh、不給參數、stdin `/dev/null`、cwd 葉子所在的夾、`--wait` 秒〔預設 5〕、結束碼要 0；`--run=no` 時不執行也不讀，只要求它的 `mode`），系統回 ENOEXEC 才改讀。例子：`iface/proc-a01/state` 是一支 `#!/bin/sh`，印出第一行 JSON；`iface/kernel-a01/exec` 是帶 x 的純文字，被系統拒絕後改讀。輸出與檔都要是 UTF-8；第一行空＝普通文字，否則要是一個 JSON 物件（就是這個葉子的 `.aos`）；BOM 算壞、行尾 `\r` 去掉；沒有 r 也沒有 x 算壞。第二行起放進那一格的 `description`。
- **連結**：照著走；斷掉的當不在；目標以 `.schema.json` 結尾就是那份介面（`run.sh` 第 6 節 `mix/procs -> procs-a01.schema.json`）。
- **退休與不收**：`.aif` 不再特別，`exec.aif` 就是一個叫 `exec.aif` 的成員；第四版的 `<名>.json` 只是一個檔，第一行是 `{` 不是一行 JSON，回 2；`type`、JSON Schema 的 `format`、`$ref` 指資料夾、`$override` 繞圈，都由 check.py 與 meta-schema 擋（`run.sh` 第 7 節直接拿 `iface-spec-1205/ex/bad/` 的檔跑）。

## 跟第四版差在哪

| | 第四版 | 第五版 |
|---|---|---|
| 程式 | Lua：`aos-fits` 160 行＋`fits.lua` 40 行，自帶 50 行 JSON 讀檔器 | python：`aos-fits` 158 行，量物件借 `jsonschema`（經 iface-spec-1205 的 `fits.py`） |
| JSON 寫的介面 | `<名>.json`，key 就是成員，沒有連結只能抄 | `.schema.json`（JSON Schema 2020-12＋`".aos"`），`$ref`、`$override` 可以引用 |
| 量什麼 | 只看在不在 | 在不在＋`mode`（夾的預設是介面自己那份）；owner、group 寫了才看 |
| 葉子 | 不讀（只讀 `.aos/table` 一個葉子） | 每個葉子都讀或執行，第一行是它的 `.aos` |
| 說明檔 | `NAME.aif` 算成員 `NAME` | `.aif` 退休，說明寫在葉子第二行起或 `.aos/description` |
| 表 | `.aos/table`＋物件的 `.aos/<表名>/` 查找 | 拿掉（§8.1 先不管）；`.aos/name` 只記名字 |
| 可有可無、名字不固定 | 寫不出來 | `.aos/required`、`.aos/additionalProperties`（`procs-a01` 用它，不用再 call 一支程式才抓到假名冊） |
| 「先滿足 a01」 | 把 a01 的葉子連進來 | `.aos/override`（資料夾）／`$override`（JSON） |
| `-i`（兩棵介面互比）、`.aos/decl` | 有 | 拿掉（§8.6 先不管）；`.aos/decl`、`.aos/.meta/` 讀到不管 |
| 測試 | static 127＋接真 kernel 33 | `run.sh` 114 項，沒接真 kernel |

第四版的洞，這版補上的：假名冊（`procs/junk` 是檔）、`procs` 是普通檔——都被 `daaaaaaaaa` 抓到（`Kjunk`、`Kfile`）。還在的：殭屍的夾照合（只看檔案系統）。

## 拿不準

規範沒說清楚、或照做以後覺得有問題的，都照最單純的做，沒改規範：

1. **owner、group 不寫就是不管**（12-05 第 41 段，取代第 22 段的 `?`；`?` 現在 meta-schema 擋、回 2）。所以資料夾節點自己的 owner、group 不再自動算要求——不然 lorkhan 寫的介面又會要求每個物件都是 lorkhan 的、而且沒辦法放寬。`run.sh` 第 3 節：`/`（root 的）合一個沒寫 owner 的介面；寫 `?` 回 2。`mode` 的「不管」從 `?` 改成 `a`（第 40 段）。
2. **`.aos/override` 疊底時，資料夾自己的 `mode` 永遠蓋過底的。** 資料夾一定有權限，照「同名自己贏」就是自己的贏，所以 `kernel-a02` 得把 `.aos/mode` 的 `daaaaaaaaa` 再寫一次，不然 a01 放寬的那條被 a02 夾的 `drwxr-xr-x` 蓋掉。
3. **夾的預設很嚴，又跟著機器走。** 介面夾是 `drwxr-xr-x`，物件夾就要一模一樣；git 不記夾的權限、只記檔的 x，換台 umask 不同的機器答案就變。例子裡每個介面頂層都寫了 `.aos/mode`，但 `agent-a01/.aos/.aos/.meta` 這種中間夾沒寫（要寫得 `.aos/.aos/.aos/mode`，疊三層），所以這幾項靠 umask 022。
4. **介面裡斷掉的連結＝不要求。** 照 §2.3「當作不在」。第四版是回 2（介面寫壞）。這樣介面裡連錯一個名字不會有人知道。
5. **介面裡連結繞圈回 2**（條文沒說）；介面裡有 FIFO、裝置這類既不是檔也不是夾的，也回 2（讀 FIFO 會卡住）。
6. **「至少有 r 或 x」看跑檢查的人**（`os.access`），不看權限位。用 root 跑永遠算有。
7. **葉子預設每次檢查都會被執行**，包括經 `override`、連結拉進來的；它的 stderr 丟掉。不想跑就給 `--run=no`（12-05 第 40 段）：這時帶 x 的葉子不執行也不讀，只要求物件那格在、`mode` 合——所以「靠執行印出第一行」的葉子（`proc-a01/state`）要求變成它自己的 `rwxr-xr-x`，`run.sh` 第 8 節那項回 1，照預期。（這樣可以：定・12-05 第 59 段）
8. **說明放兩處。** 葉子第二行起放進 JSON Schema 的 `description`；`.aos/description` 放進 `".aos"` 的 `description`（條文 §3 的表把它列在 `.aos`）。兩邊都不影響檢查。
9. **`.aos/additionalProperties` 是一個檔、內容不是 `false` 時**，當成一個葉子的介面：每個沒列名的成員都要在，而且要合那個葉子的預設權限（`arw-r--r--`）。條文只說「一棵介面樹，或一行 `false`」。
10. **`.aos/required` 照空白切**，名字裡有空白寫不出來；`.aos/override` 的名字帶 `/` 時從那個夾算（條文只說寫介面名）。
11. **命令列上不帶 `/` 的一律當名字**：目前夾裡的 `x.schema.json` 要寫 `./x.schema.json`（跟第四版一樣）。
12. **`iface-spec-1205` 的 `proc-a01.schema.json` 還要 `.aos/proc`**，§8.2 說 `.aos/proc` 先不管、proc 直接 `X/ctl`、`X/state`。這版的 `proc-a01` 照 §8.2 寫成 `ctl`、`state`；拿 iface-spec-1205 原樣的 kernel-a02 去量這版的物件，回 `procs/alice/.aos: missing`（`run.sh` 最後一項，預期就是 1）。兩個實驗的 proc-a01 對不上。
13. **`all_required` 會往下傳**（open 小【擬】12）：資料夾連進來的 `.schema.json` 也一樣，所以 `procs-a01.schema.json` 照 iface-spec-1205 的做法寫了 `"required": []`。
14. **訊息借 fits.py 的**：根節點寫成 `.`；`additionalProperties` 不合只印 `.: additionalProperties failed`，不說是哪個成員；物件打不開時開頭是 `fits:`。fits.py 從檔讀介面，所以 `aos-fits` 把組好的那份寫進一個暫存檔再交給它。
15. **`.aos/` 裡的檔只讀、不執行**（§3.7 只說不套第一行規則，沒說 x）。
16. **檢查本身的介面 `iface/fits-a01.schema.json` 只量得到「是一支能跑的程式」**（`mode` 第四個字 `x`）。選項 `run`、`wait` 與預設值寫在 `$defs/options`，JSON Schema 的 `$defs` 不拿去量物件，所以檢查程式收不收這兩個選項，aos-fits 量不出來；`run.sh` 第 8 節另外實跑。選項走命令列 `--名=值`，名字跟 `$defs/options` 的 key 一樣。選項名 `--run`、`--wait` 與 `fits-a01` 放在 `iface/` 定・12-05 第 59 段；`$defs/options` 的寫法還是【擬】。
