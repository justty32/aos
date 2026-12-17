這份講轉正時兩台的活樹（`~/aos/home`、`~/aos/run`）與隔壁 repo `~/repo/aos-comp-wsl` 怎麼過：誰記著舊路徑、換版那天會怎樣、之後怎麼收，還有順路看到已經壞掉的一件事。

# 06 活樹與 comp-wsl

← [入口](README.md)｜上一份 [05-整套驗法](05-整套驗法.md)｜下一份 [07-待裁](07-待裁.md)

## 一句話

**換版還是正規那一行，不加東西**：`aos-shutdown R && rm -rf "$AOS_HOME" && proto9/install/install "$AOS_HOME" && aos-boot R`。舊路徑由 install 做的連結頂著，所以 run 樹與 comp-wsl 一個字都不用先改。你 12-15 說過要你做的只給正規那一行，這份照這條。

## 誰記著 `lib/agent-1207`（公司這台，今天 08:35 重裝、全部重起之後掃的）

| 在哪 | 記了什麼 | 幾處 | 重起之後 |
|---|---|---|---|
| 連結 `X/agent/mail/.exec` | `mail-exec` | 14 | **自己換新**：程式起來時比路徑，不一樣就重做 |
| 連結 `X/eca/.exec` | `eca-attach` | 9 | 自己換新，同上 |
| `eca/mcp.json` 8 份 | `aos-mcp` | 8 | 自己換新：CLI 每次起來重寫 |
| `eca/a2a/settings.json` 5 份 | `eca-a2a-hook` 20、`eca-steps-hook` 15、`eca-guard-hook` 5 | 40 | 自己換新，同上 |
| `agent/save.json` 13 份 | `eca-llm` 9、`llm/openai-text` 2、`human-llm` 1、`llm/litellm` 1；goal 的 `goal_remind` 3、`goal_done` 3；`compact_auto` 2、`compact_idle` 2 | 23 | **不會換**：重起時照存的接著用 |

- 「自己換新」是讀程式看到的，第 4 批在暫存夾實際驗一次（[05](05-整套驗法.md)「舊路徑還能用」那列順便看）。
- 所以換版之後，預期只剩 `save.json` 那 23 處還寫舊路徑。它們經過舊名連結照跑。
- 沒有人記 `lib/aos/…`。`kernel/registry.json` 記的是 `src/…`，不受影響。
- `save.json` 裡有兩處已經是 `$AOS_HOME/lib/agent-1207/llm/openai-text` 這種「每次跑才換開」的寫法。它少掉的是前半段，`lib/agent-1207` 那一段還是舊名，一樣靠連結。

## 那 23 處之後怎麼收

不急，連結在就不會壞。要收的時候，一隻一隻用本來就有的指令：

- llm 那一行：`aos req X agent llm set <新路徑> <原來的旗標>`。
- goal：`goal clear` 再 `goal set`（第 3 批改過之後清得掉舊的）。
- compact 的兩支 hook：`agent hook <事件> rm <名字>` 再 `add`。

掃描說清零、你說可以，才拿掉連結（[07](07-待裁.md) 第 6 題）。

## 掃描（只讀，兩台都能跑）

```sh
cd ~/aos/run
find . -type l -printf '%l\n' | grep -o 'lib/[a-z0-9-]*/[A-Za-z0-9_./-]*' | sort | uniq -c        # 連結
grep -rIoh --exclude='*.jsonl' --exclude='*.log' 'lib/agent-1207/[A-Za-z0-9_./-]*\|lib/aos/[A-Za-z0-9_./-]*' . | sort | uniq -c   # 檔
```

`*.jsonl` 與 log 是舊紀錄，不算。換版前跑一次存起來，換版後再跑一次比。

## 家機

- 沒掃（這次在公司）。佈局一樣是 `~/aos`，根是 `~/aos/run`。
- 家機另有一個放在 `~/repo/aos-private/argon` 的原始碼夾（12-16 晚照 `defs/agy` 做的），它的 `.exec` 與 hook 也是連進 `lib/agent-1207`。一樣靠連結過。
- 回家後：pull、照正規那一行換、跑上面的掃描。腳本家機沒有，照清單重做或從公司抄。
- 兩台不用同一天換。每一批都是完整的 commit，一台新一台舊不會互相影響（run 樹不跟 git 走）。

## comp-wsl（只讀，沒動）

| 那邊的東西 | 記了什麼 | 搬家那天 | 之後建議改成 |
|---|---|---|---|
| `fsm-sol`、`eca-agy`、`mcp-vscode`、`wca-maigpt` 的 `.exec` | `~/aos/home/lib/agent-1207/agent-src` | 連結頂著，照跑 | `…/lib/agent/agent-src` |
| `webchat-maigpt/.exec` | `…/lib/agent-1207/webchat` | 同上 | `…/lib/webchat/webchat` |
| `fsm-sol`、`eca-agy` 的 `mail_notify` | `…/lib/agent-1207/builtin/mail_notify` | 同上 | `…/lib/agent/mail/mail_notify` |
| `eca-agy/agent/llm` | `…/lib/agent-1207/eca-llm agy …` | 同上 | `…/lib/agent/eca/eca-llm` |
| `mcp-vscode/agent/llm` | `…/lib/agent-1207/human-llm --mode ack` | 同上 | `…/lib/llm/human-llm` |
| `fsm-sol/agent/llm` | `…/lib/agent-1207/llm/litellm …` | **現在就是壞的**，見下 | `…/lib/llm/openai-text --url … --model …` |
| 工具連結 28 條 | `…/tool/base/<工具>` | 不受影響 | 不用改 |
| `win-proc/install` | 抄 `$AOS_HOME/lib/aos/aoswire.py` | 連結頂著 | `lib/base/req/aoswire.py` |
| `win-kernel/install` | 從**固定的 commit** 取 `proto9/aos` 3 檔、agent-1207 7 檔 | 不受影響 | 升版時照 `moves.tsv` 換路徑：`aosmt`→`lib/base`、`aosreq`、`aossock`→`lib/base/req`、`aosargs`、`aoshelp`→`lib/base`、`kern*` 五支→`lib/proc/kernel` |

那邊是你的 repo，什麼時候改你定。改的時候 `agent/llm` 那一行可以寫 `$AOS_HOME/lib/…`（12-16 晚起每次跑才換開），之後 `~/aos` 換地方也不用再改。

## 順路看到：`litellm` 已經不在，兩處還記著

`llm/litellm` 12-16 晚拆成 `llm/openai-text` 與 `llm/openai-image`（`fd355c5a8`），裝好的樹裡沒有這個檔了。還記著它的：

1. comp-wsl 的 `fsm-sol/agent/llm`：從這個夾新起的 fsm，第一次叫模型就會失敗。
2. 公司活樹的 `guanyu/model-entry-se/eli5-sol`：`save.json` 的 llm 那行。

沒有實際叫它們驗，是看檔看到的。這跟搬家無關，現在就是這樣。修法：第 1 處改那一行（照 repo 的 `defs/fsm/agent/llm` 的寫法，`--url` 現在一定要給）；第 2 處 `agent llm set`。舊名連結**不替它補**：補了等於把一支已經拿掉的程式名字又留下來。
