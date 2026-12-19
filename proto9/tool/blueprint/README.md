藍圖工具：把一棵樹（哪些 proc、在哪一層、用哪個原始碼夾）寫成一支 Python 短腳本（藍圖），再用 `aos-blueprint` 看、建、讀回；藍圖本身放 `proto9/blueprints/`；不裝。

# proto9/tool/blueprint：藍圖工具

← [proto9/tool](../README.md)｜藍圖：[proto9/blueprints](../../blueprints/README.md)｜規劃：[template-portable-1217](../../../thinking/2026-12/17/template-portable-1217/README.md)

12-17 從 `proto9/blueprints/` 搬來（使用者 12-17：「~/repo/aos/proto9/blueprints底下的實作，應該是放在tool/blueprint，而proto9/blueprints/example才是他應該有的內容。」）；那一夾現在只放藍圖。

這層是給 AI 用的基礎接口：參數寫明、一個函式做一件事、不猜。人好寫的上層以後另做，接在這層上面。

## 用法

```sh
proto9/tool/blueprint/aos-blueprint show  work.py ~/aos/run/root --src /data/src   # 只印會做什麼，磁碟與樹都不看、不動
proto9/tool/blueprint/aos-blueprint build work.py ~/aos/run/root --src /data/src   # 先整份檢查，再只補缺的
proto9/tool/blueprint/aos-blueprint read  ~/aos/run/root > tree.py                 # 從跑著的樹寫出藍圖
```

要 `AOS_HOME`；呼叫一律走 `$AOS_HOME/bin/aos`。退出碼與細節看 `aos-blueprint --help`。藍圖檔放哪都可以：`from aos_blueprint import …` 那個模組由 `aos-blueprint` 自己從它所在的夾找，藍圖裡不用寫路徑。

## 藍圖裡的四個函式（`aos_blueprint.py`）

| 函式 | 做什麼 |
|---|---|
| `blueprint({id: proc(…)})` | 整棵樹，一個檔叫一次 |
| `proc(target, cwd=, env=, env_set=, ext_add=, ext_rm=, procs=)` | 一隻：`kernel exec`，再 `ext add`／`ext rm`；`procs` 是它底下的 |
| `src(name, base, system=, llm=, tools_add=, tools_rm=, hooks_add=, hooks_rm=, ext_add=, ext_rm=)` | 自己的原始碼夾：從 `base` 複製到 `<--src>/<name>`，改給的那幾樣 |
| `ref('work/llm')` | 指樹裡另一隻的根，建的時候換成真路徑；只用在 `env_set` |

- 路徑寫絕對的，或 `$AOS_HOME/` 開頭（建的時候換成那個值）。`cwd` 尾巴的 `/` 會去掉（`/a/b/` 與 `/a/b` 當同一個夾）。
- `env` 只寫名字，值從跑 `build` 的殼拿，藍圖裡不放金鑰；`env_set` 是寫死在藍圖裡的值。
- `ext_add`／`ext_rm` 是「哪一級 → 名字」：`'.'` 是 X 那一級（`X ext add`），`'agent'` 是 `X agent ext add`；`src()` 裡改的是那一級的 `meta.json`。
- 出廠三份藍圖在 [proto9/blueprints/example/](../../blueprints/example/)：`minimal.py`（一個 kernel、一隻 eca-claude）、`team.py`（一個工作夾一隊，含一個 `src()`）、`llm-kernel.py`（llm kernel 加用它的兩隻 fsm）。最上面幾行是每台不同的，先改。

## 怎麼做的

- **載入**：藍圖本身看得出來的錯，`show` 與 `build` 都在載入時擋下、退 2：寫錯的參數、`ref` 指不到或指到後面才起的、同一個 `src()` 名字寫了兩份不一樣的內容。
- **建**：先檢查（根的 kernel 在跑、target 與 cwd 在、`env` 的名字殼裡有、`--src` 寫得進去），外面現成的原始碼夾連結沒斷，有一樣不對就一個呼叫都不發、一次列完。再做原始碼夾，再一層一層問 `kernel ls -j`：沒有就 `exec`，在跑就跳過，停著或睡著就停下、印叫醒那一行；名單沒有但夾在也停下。已經在的只報不一樣（`differs`），從不改、不刪（擴充只補從沒有過的；人拿掉的不加回），所以可以重跑。`ext_rm` 只在那一級的 `ext-deleted` 已有它時才算做過（預設帶著的不在 `ext`，不能拿「不在 `ext`」當拿掉了）。同名的那隻是 `kernel add` 進來的、或 target 跟藍圖寫的不一樣，就不是藍圖說的那一隻：只報，一個 `ext` 請求都不送給它，藍圖寫在它底下的 proc 也一隻都不建（`kernel add` 進來的指到別人的樹，往下建就是在別人的樹裡起 proc）；各報一行 `differs`，藍圖其他部分照常建。之後要起的某一隻用 `ref` 指到那底下沒建的，就停在那一隻、不起它（退 1）。
- **原始碼夾**：寫在旁邊的暫存夾，寫完才換進位置。指出 base 的相對連結改成絕對的；`agent/llm` 開頭的相對路徑在 home 裡就寫成 `$AOS_HOME/…`。夾已經在就只比對、報哪裡不一樣；要換新的自己移走再跑。
- **讀回**：`kernel ls -j` 加各級 `meta.json` 的 `ext-added`、`ext-deleted`。只讀照原始碼重建的那隻會有的那幾級（上一級的 `ext` 現在列著、或是預設帶著而沒拿掉——原始碼夾的 llm 是 Claude Code 的 eca 的 `claude`——自己有 `meta.json`），一路往下到 `eca/claude`；`ext-deleted` 裡現在不在 `ext` 的都寫成 `ext_rm`（預設帶著的只記在那裡；建的時候 rm 一個沒帶的什麼都不做）；拿掉的那一級（例如 `ext rm eca` 之後的 `eca`，或原始碼夾的 llm 是別的 CLI、又沒列著的 `eca/claude`）夾還留在磁碟上，不讀。看的是原始碼夾的 llm、不是那隻現在的：建的時候每隻照原始碼起、llm 那行不帶過去，所以 `claude` 預設帶不帶，看原始碼夾 `agent/` 裡叫 llm 的那個檔（跟 agent 讀原始碼一樣：`llm` > `llm.json` > `llm.md` > `llm.txt` > 其他 `llm.*`）的第一行，是 `eca-llm claude …` 就帶；相對的程式從那個夾算；`$AOS_…` 字只把 `$AOS_HOME` 換成這份安裝，其他照寫的看（只看程式名）。照 id 排；`ref` 讀不回來（只寫 env 的名字）；起來後才改的（llm、工具、目標）不讀；`kernel add` 進來的寫成註解。
- 剛起的那隻，`kernel exec` 一回來就送它的 `ext` 請求，不用等（以前 lib 在這時收 `ext add kernel` 會退出，所以要先等 `X/ext/.sock`；lib 已修，這段等待拿掉了）。
- `--env` 的值經 argv 交給 `aos`，跑的當下 `ps` 看得到；藍圖檔與輸出都不放值。

## 檔

| 檔 | 做什麼 |
|---|---|
| `aos-blueprint` | 入口：show、build、read |
| `aos_blueprint.py` | 藍圖用的字（`blueprint`、`proc`、`src`、`ref`）與載入一個藍圖檔 |
| `aos_blueprint_run.py` | 看、檢查、建 |
| `aos_blueprint_src.py` | 做自己的原始碼夾、跟已經在的比 |
| `aos_blueprint_read.py` | 讀回 |

只用 Python 標準庫。
