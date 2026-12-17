aos 的安裝程式：把 `proto9/lib`（程式）、`proto9/src`（出廠的原始碼夾）與工具包照安裝佈局複製成一棵 `$AOS_HOME`，起停用裝進去的 `aos-boot`、`aos-shutdown`。

# proto9/install：安裝程式

← [proto9](../README.md)｜佈局：[spec/base/home/](../spec/base/home/readme.md)｜開發經過看 git 歷史

## 怎麼裝

```sh
proto9/install/install ~/aos/home                  # 目的夾要不存在或是空的，不然退 2、什麼都不動
export AOS_HOME=~/aos/home PATH=~/aos/home/bin:$PATH   # 寫進殼設定，安裝程式不碰
```

例子的 `~/aos`、根 `~/aos/run/root` 換成哪裡都可以。

全部用複製的，裝完 repo 拿掉也能跑。`--commit 雜湊` 只是記下來源；來源寫在 `doc/installed-from`。

## 裝出什麼

```
bin/   kernel aos aos-boot aos-shutdown aos-mount aos-mcp eca-llm llm-kernel webchat webchat-llm layout-check
lib/   程式：base/、proc/、llm/、webchat/、agent/（照規範的領域，proto9/lib 原樣）、aostool/、p9ft/；另有搬走前的舊名，是連到新位置的連結（old-names.tsv）
src/   eca-claude（Claude Code 的 eca）、fsm-text（沒有殼的 fsm，走 llm kernel）、fsm-image（同 fsm-text，帶擴充 image、模型名 `smart-and-can-see-image`）、human（你自己當一隻 agent）、kernel、llm（llm kernel，只有假模型，見「先接一個模型」）
tool/  base/（十支基本工具）、demo/
doc/   handbook/（給 agent 查的手冊，從 handbook/readme.md 讀起）、agent.md（連到 handbook/readme.md 的相對連結）、installed-from
iface/ 規範全文（proto9/spec 原樣，從 iface/readme.md 讀起）
```

`src/eca-claude/agent/system.md` 是這夾的 `system.md` 接 `eca-claude-system.md`。`$AOS_HOME` 裡只放裝進去的：跑起來的東西、金鑰、自己的設定都放外面，重裝會整棵蓋掉。

## 起停

```sh
aos-boot ~/aos/run/root        # 起最上層 kernel；根要在 $AOS_HOME 外面，不在就建，上層缺的整條都建
aos req ~/aos/run/root kernel exec --name eca-claude --cwd ~/repo/aos $AOS_HOME/src/eca-claude   # 第一次：起 eca
aos exec ~/aos/run/root/kernel/procs/eca-claude/eca open -a   # 接畫面；離開 Ctrl-] d
aos-mount ~/aos/run/root       # 攤平掛到 $XDG_RUNTIME_DIR/aos-mount/root-normal，印出路徑；卸：fusermount3 -u <路徑>
aos-shutdown ~/aos/run/root    # 停；在跑的記成 sleeping，下次 aos-boot 叫醒
```

`aos-boot --log log.txt <root>` 才寫 log。kernel 拿到的是下指令那個殼的環境。兩支都有 `--help`；起不來時轉述 kernel 那一行 `error:`，停完還有活著的會列 pid、不殺。

## 先接一個模型（出廠的 llm 是假的）

出廠的 [`src/llm`](../src/llm/llm/conf.json) 是 **fake**：只有假模型 `fake`，不連網，只回 `echo: <你說的話>`；`fsm-text` 要的 `smart-good` 它也沒有。要真的用，**至少準備一項**：

| 你有的 | 怎麼接 | 要改的檔 |
|---|---|---|
| 能打通的 OpenAI 相容 API 端點（加金鑰） | 甲：起 `src/fsm-text` 後換它的 llm（下面第一行）；乙：自己做一隻 llm kernel 登記 `smart-good`，fsm 起時給 `--env AOS_LLM_KERNEL=<它的根>` | [fsm-text/agent/llm](../src/fsm-text/agent/llm)、[llm/conf.json](../src/llm/llm/conf.json) |
| eca 支援的 CLI 之一（裝好、登入過）：Claude Code、codex、pi、agy | Claude Code 直接起 `src/eca-claude`（上面「起停」第二行）；agy 起範例 `proto9/example/agy`；codex、pi 照甲起 `src/eca-claude` 再 `agent llm set $AOS_HOME/bin/eca-llm codex`（或 `pi`） | [eca-claude/agent/llm](../src/eca-claude/agent/llm)、[example/agy/agent/llm](../example/agy/agent/llm) |

```sh
# 甲：起一隻 fsm-text（沒給 AOS_LLM_KERNEL 也起得來），換它的 llm；金鑰檔放 $AOS_HOME 外面
aos req ~/aos/run/root kernel exec --name f1 --cwd <工作夾> $AOS_HOME/src/fsm-text
aos req ~/aos/run/root/kernel/procs/f1 agent llm set $AOS_HOME/lib/llm/openai-text --url https://<主機>/v1/chat/completions --model <上游的真名> --key-file <金鑰檔>
# 乙：$AOS_HOME 外面開夾 L，只放這個連結與 L/llm/conf.json，再 kernel exec L
ln -s $AOS_HOME/lib/llm/kernel/llm-kernel L/.exec
{"models": [{"name": "smart-good", "about": "…", "openai": {"url": "https://<主機>/v1/chat/completions", "model": "<上游的真名>"}, "key_file": "<金鑰檔>"}], "presets": []}
```

乙別整個複製 `src/llm`（`.exec` 是相對連結，搬出去就斷）；`llm models` 對一次名字；`fsm-image` 要 `smart-and-can-see-image` 加 `"media": ["image"]`（規範 `llm/kernel/impl.md`）。

## 換版

```sh
aos-shutdown R && rm -rf "$AOS_HOME" && proto9/install/install "$AOS_HOME" && aos-boot R
```

一定裝回同一個路徑（樹裡記的都是指進 `$AOS_HOME` 的絕對路徑）。先停再裝；沒停就裝，跑著的用舊程式到下次重起。退回＝checkout 舊 commit 再做一次。舊的 agent 留著舊的系統提示與工具，要新的就重起一隻。只裝 commit 過的：`git archive HEAD proto9 | tar -x -C <暫存夾>`，跑那份的 `install --commit <雜湊> "$AOS_HOME"`。

## 常見問題

- **eca 做事會問人嗎？** 不會：`agent/llm` 帶 `--dangerously-skip-permissions`。不要就 `aos req X agent llm set …` 換旗標。
- **第一次開畫面卡住？** Claude Code 在問信不信任這個夾：接畫面答一次，之前外面的話投不進去。
- **log 在哪？** 預設不寫；`kernel exec --log log.txt …`（最上層 `aos-boot --log log.txt R`）才寫進本體的 `log.txt`。
- **重起後 agent 沒回來？** 名單 `K/kernel/registry.json` 預設開；`K/kernel/conf.json` 寫 `{"registry": "off"}` 才關，關了就不叫醒。
- **另一個 Claude 帳號？** `aos req R kernel exec --name alt --env CLAUDE_CONFIG_DIR=$HOME/.claude-alt $AOS_HOME/src/kernel`，再往 alt 底下起 eca。
- **改了 `src/` 裡的東西？** 重裝會蓋回去：複製到外面再改，從那裡 `kernel exec`。

## 這夾的檔

| 檔 | 做什麼 |
|---|---|
| `install` | 安裝程式 |
| `old-names.tsv` | 搬走的程式的舊名：一列「舊 TAB 新」（都從 `$AOS_HOME/lib/` 算），安裝做成 `lib/<舊>` 指到 `lib/<新>` 的相對連結，舊路徑照跑；每搬一批加那一批的列，沒人用、使用者說可以才拿掉（promote-1217 第 6 題） |
| `system.md`、`eca-claude-system.md` | 系統提示：通用那份（有殼的）、eca-claude 多的那段 |
| `system-noshell.md` | 系統提示：沒有殼的（fsm、wca）用的通用那份；安裝把它原樣當成 `src/fsm-text` 的 `agent/system.md`；範例 `proto9/example/fsm` 的 `agent/system.md` 是連到它的連結；`proto9/example/wca/agent/system.md` 的前半是它的抄本，改這份要一起改那份；別的原始碼夾由寫的人自己接 |
| `handbook/` | 給 agent 的手冊，整夾裝成 `doc/handbook/`：入口 `readme.md`、十三個對象一個一頁（照 tldr 的樣子：開頭一句；`# what` 這是啥、`# req`／`# exec` 幾個「- 做某事：」各配一行、`# works` 怎麼運作），加做法檔 `kernel-agent.md`（在自己底下起一隻 agent）；只寫英文。`doc/agent.md` 是安裝做的連結，指到 `handbook/readme.md`，給還拿著舊系統提示的 agent 讀；跑著的都重起過、使用者說可以才拿掉（跟轉正第 11 批拿舊名連結同一天），不寫進 `old-names.tsv`（規劃：thinking/2026-12/17/handbook-1217） |

## 改這幾份字的規矩

- 大小：通用那份（`system.md`、`system-noshell.md`）200 words 內，一種 agent 多的那段 100 words 內，一隻拿到的合計 300 words 內；手冊入口 `handbook/readme.md` 4 KB 內，其餘每頁 8 KB 內（滿了照規範的拆法搬到 `<對象>-<字>.md`，原處留一行指過去）；一個 `what` 兩句內，一個 `req`／`exec` 標題最多四個「做某事」、兩行 `Mind:`、900 bytes，一個 `works` 最多七步、1 KB。
- 系統提示只放幾乎不會變的：三個指令、幾條原則、去哪查（手冊入口）。旗標、規範的標題、入口以外的檔名不放：跑著的 agent 留著起來那時候的系統提示，重起才換。
- 手冊只寫英文，正本只有這一份；要給使用者審時另做中文審閱譯本，放當次的 `thinking/` 夾，不裝、不當正本。

手冊跟規範怎麼保持一致（只靠這六條，不寫檢查腳本）：

1. **手冊不立規則。** 跟規範不一樣時規範對（入口寫明）；發現不一樣就改手冊。`what` 的幾句、`works` 的每一步只說規範說過的。
2. **每條答案最後一行寫 `Spec:`，`works` 的每一步後面跟一個指標**：寫全成 `iface/<檔>.md#/<標題>`（從 `$AOS_HOME` 起算，`json_get` 直接收），一個標題一個，不縮寫、不用 md 的相對連結。改那一條的人 `grep -rn '<檔名>.md#/<標題>' proto9/install/handbook` 就找得到。
3. **例子行只用那一條規範裡寫著的字與旗標。** 規範沒寫的不進例子。「做某事」那一句裡不放冒號加空白與 `/`（讀檔工具拿它當名字）；寫完用 `json_ls 頁#/req` 給 depth 2 列一遍，看名字有沒有被切短。
4. **不抄數字與預設值。** 門檻、秒數、上限在 `impl.md`，手冊指過去。
5. **不寫 `lib/` 的路徑與原型的名字。** 只寫指令名、`iface/…`、`$AOS_HOME/bin/<指令>`、`src/<名>`、`tool/<套>/<工具>`（規範 `base/home`「Paths pointing in are an interface」）。
6. **改規範時順手改手冊**：改檔名或標題 → 改指到它的指標；多一個動作字 → 對象頁加一條；拿掉 → 刪那一條（規範 `spec/structure.md` 的「Headings」：提到它的地方一起改）。
