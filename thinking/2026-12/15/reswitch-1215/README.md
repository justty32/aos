這份是公司這台活樹 `~/aos9` 今天下班前再換一次版的準備：步驟單、這次會裝進什麼、刪 home 的防護、會被影響的在途工作、暫存區試裝結果（線 reswitch-1215，只準備，沒動活樹）。

# 下班前換版準備（12-15）

← [2026-12-15](../README.md)｜要貼的指令原文：[01-貼的指令](01-貼的指令.md)｜上午的流程：[換版施工-1215/04](../換版施工-1215/04-乙-公司這台操作單.md)、[09:48 那次](../spec-aos合併整理-1215/09-重裝執行紀錄.md)

**16:20 更正**：他：「難道不是走正規更新流程嗎？…你搞這麼一坨，路人根本不會想用我們的」。換版就是正規那一行：`aos9down && rm -rf "$AOS_HOME" && ~/repo/aos/proto9/install/install "$AOS_HOME" && aos9up`（掛載先卸後掛）。下面與 01 是窗口自己事前事後的檢查，不叫他貼。

## 步驟單：總共 4 步，一定要他本人的 1 步（第 2 步）

裝的是**貼的那一刻 repo 的 HEAD**（用 `git archive`，工作樹裡沒交的字不會進去）。這份試裝時的 HEAD 是 `6b4412d21`；之後進來的 wca 修正會一起帶進去。

1. **窗口（樹內，貼之前）**：①要帶的 commit 都交了；②`lib/agent-1207/wcreload.py` 進 `$AOS_HOME` 他點過頭（見下表，**沒點頭就不換**）；③跟他說「會停整棵樹，四個開著的畫面會關、alt 與 main 手上的事會斷」；④窗口自己手上的事收好、記進交接（停樹後窗口不在）。
2. **他本人，在普通終端機貼 [01](01-貼的指令.md)「換版」那一段**（約 15 秒）。一段走完：試裝 → 記現況 → 卸掛載 → 停 → 打包 `run` → 防護 → 刪 home → 裝 → 起 → 照原 view 掛回 → 驗。看到 `ALL DONE` 就成；看到 `STOP` 照下面退路。不能交給 Claude Code 跑：它的殼帶 `CLAUDE*` 變數，第一關就會停（故意的，免得整棵樹跑在別的帳號上）。
3. **他本人，要用的畫面才做**：`aos exec ~/aos9/run/root/kernel/procs/<…>/eca open -a`，接回原本那段對話。停之前開著的是 `eca-claude`、`guanyu/ops`、`guanyu/control_sender`、`repo-aos/alt`（12:20 看的，換時以 `before/screens` 為準）。
4. **窗口（起來後）**：看 `swap-…/` 裡的結果、`W` 是 `idle`、改 `wf/ws/cmain/03-1214實況.md` 與 HANDOFF 第 4 條、寫執行紀錄。

**退路**（`STOP` 那行最後的數字）：
- **0**：什麼都沒停。照訊息處理後重貼（卸掛載失敗多半是有殼 `cd` 在 `~/aos9/mnt` 裡）。
- **1**：已停、home 沒刪。打 `aos9up`，有掛就 `aos-mount --view <before/mount 的 view> ~/aos9/run/root ~/aos9/mnt`。
- **2、3**：home 已刪或新版已起。貼 [01](01-貼的指令.md)「退回」那段（裝回 `fe11907a4`、起）。`run` 在 `swap-…/run-before.tgz`，上午兩份在 `~/.aos/scratch/swap-1215/`；拿它蓋回 `run` 等於刪 `run`，**要他當場說**。

## 這次會裝進什麼（`fe11907a4` → `6b4412d21`，名字與大小比對）

新裝的 `home-new`（暫存）對活樹 `~/aos9/home`：320 對 318 項（不算 `__pycache__`）。**消失 0、改名 0**。

| 新增 | 哪筆帶進來 | 他同意過嗎 |
|---|---|---|
| `lib/aos/aosiface.py`（＋`lib/aos/__pycache__/aosiface.cpython-312.pyc`） | `76e14632f` aos-mount `--view` 新找法 | **有**：選項框「多裝一個小模組 (Recommended)」（[介面定義來源 07](../介面定義來源-1215/07-施工紀錄.md)） |
| `lib/agent-1207/wcreload.py`（＋`lib/agent-1207/__pycache__/wcreload.cpython-312.pyc`） | `ea00550bc` W 的 `webchat reload-page` | **沒找到**：wca 計畫 20～22 沒問過；install 整夾抄 `agent-1207` 所以自動進來（他 12-15 早「塞之前要給我確認」之後才交的，11:40） |

改了內容（大小變）的 10 個：`iface/other/home/README.md`（佈局 0.6.0）、`lib/aos/aos-mount`、`lib/aos/README.md`、`lib/agent-1207/` 的 `webchat`、`wcbase.py`、`wcllmsession.py`、`wcllmtext.py`、`wcpage.py`、`wcsend.py`、`wcsession.py`。`bin/`、`src/`、`tool/`、`doc/agent.md`、系統提示、`maildoor` 都沒變：**跑著的 9 隻不用再換提示**。

## 刪 home 的防護

[01](01-貼的指令.md) 第 D 段第一行，不成立就停（退路 1，什麼都沒刪）：

```bash
[ "${H##*/}" = home ] && [ -d "$H" ] && [ ! -L "$H" ] && [ -f "$H/doc/installed-from" ] && [ "$AOS_HOME" = "$H" ] && ! findmnt -rn -o TARGET | grep -q "^$H\(/\|$\)" || stop "D: guard" 1
```

`H` 寫死 `~/aos9/home`，又要求終端機的 `AOS_HOME` 等於它：`AOS_HOME` 被設成 `~/aos9` 時 A 段第二行就停。暫存區假佈局試過：`aos9/home` 過；`aos9`、`aos9/tool`、空字串、連結、`AOS_HOME` 不一致都停。

**建議（程式改動，沒做）**：不做進 `install`（`install` 本來就不刪東西，要它刪得加新旗標＝新名字）；改兩處文件的那行就好：`proto9/install/README.md`「換版」的 `rm -rf "$AOS_HOME"` 換成 `[ "${AOS_HOME##*/}" = home ] && [ -f "${AOS_HOME:?}/doc/installed-from" ] && rm -rf -- "$AOS_HOME"`；`cmain/03`「換版與退路」同。

## 會被換版影響的在途工作（只列事實）

- **W（`webchat-maigpt`）**：在 root 名單裡，`aos-boot` 會叫醒。`~/webchat-maigpt/.exec` 指 `~/aos9/home/lib/agent-1207/webchat`（照 cmain/03，這次沒碰那夾）；同路徑重裝後還指得到，HEAD 仍裝 webchat。搬家（webchat 不再由 aos 裝）還沒做，所以這次**不用**先改 `.exec`；搬完之後的換版才要。新 W 對分頁只多了選用的 `reload`（讀程式），分頁裡的 0.3.8 照舊能接。上午兩次 W 一起來就 `idle`。
- **9 隻 eca 的對話**：對話 id 存在 `run` 裡（`eca/session.json`），換版不碰；下一輪用 `--resume` 接（`ecalib.py`）。上午兩次 9 隻都醒、全 running、door 換新；但**沒有讓任何一隻真的問模型，所以「接著原本那段」沒實測過**。
- **開著的畫面**：停的時候 eca 自己把畫面關掉（`agenteca.py` `screen_stop_start`），裡面正在跑的那輪被切；起來後不會自己開，要第 3 步。因畫面擋住的信件那輪，起來後會自己重跑。
- **alt（派這條線的）與 main**：停的時候斷，起來後是閒著的，**不會自己接著做**；alt 派出去的子 agent（含本線）跟著沒了、不會重起。有新信才會再動。各隻有沒有排著的 timer 沒查。
- **掛載**：`~/aos9/mnt` 11:01 由他的終端機掛著（view `normal`，`mnt.ctl` 在旁邊）；第 2 步會卸掉、用新的 p9ft 照同樣 view 掛回。

## 暫存區試裝結果（`~/.aos/scratch/reswitch-1215/`，全程 `AOS_*`、`CLAUDE*` 清掉、PATH 拿掉 `~/aos9`）

- `install`（HEAD `6b4412d21`，`git archive`）退 0，`installed-from` 對、`dirty no`。
- 小樹：`aos-boot` 起 root＋巢狀 kernel，kernel 環境 `AOS_*` 只有 `AOS_HOME`（指暫存）；`aos-shutdown` → `aos-boot` 巢狀那隻醒回 running。`aos-mount --view nosuch` 退 2、印 `no interface nosuch defined`；`--view agent`、`--view kernel` 掛得起、卸得掉。
- **整段演練**：照 `~/aos9` 的樣子在 `t/aos9` 起一棵 `fe11907a4` 的樹（root 底下 `guanyu`、`repo-aos`，`guanyu` 底下一隻，掛 view `normal`），把 01 那段只換根路徑與埠號後照貼進 zsh：`ALL DONE`、名單一樣、全 running、掛回、新找法在；`AOS_HOME` 設成 `aos9` 時在 A 停、什麼都沒動；「退回」那段也跑過，回到 `fe11907a4`、全醒。
- 收尾：暫存的行程 0、掛載只剩活樹原本那個；活樹行程前後都是 35 行。

## 沒驗到的

- 真的 eca（Claude Code）、W、真分頁都沒在暫存區起（W 會搶 41319）；W 叫醒、分頁接回只靠上午兩次的紀錄。
- 有畫面開著時停樹（screen 關掉的那段）沒在暫存區演；上午兩次換版時都沒有開著的畫面。
- 他的終端機是否真的沒有其他 `CLAUDE*` 變數、`AOS_HOME` 是否就是 `~/aos9/home`：上午看過是，A 段會再擋。
- 下班前才進來的 commit 沒試裝過；A 段會先試裝一次，裝不起來就在停樹前停。
