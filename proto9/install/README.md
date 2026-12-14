aos 的安裝程式：把原型 `proto9/experiments/agent-1207` 照安裝佈局複製成一棵 `$AOS_HOME`，附起停腳本。

# proto9/install：安裝程式

← [proto9](../README.md)｜佈局：[spec/aos/home.md](../spec/aos/home.md)｜開發經過看 git 歷史

## 怎麼裝

```sh
proto9/install/install ~/aos9/home                  # 目的夾要不存在或是空的，不然退 2、什麼都不動
export AOS_HOME=~/aos9/home PATH=~/aos9/home/bin:$PATH   # 寫進殼設定，安裝程式不碰
```

全部用複製的，裝完 repo 拿掉也能跑。`--commit 雜湊` 只是記下來源；來源寫在 `doc/installed-from`。

## 裝出什麼

```
bin/   kernel aos aos-mcp eca-llm llm-kernel webchat webchat-llm layout-check aos9-up aos9-down
lib/   程式（agent-1207/、aos/、aostool/、aos9/）
src/   eca-claude（Claude Code 的 eca）、human（你自己當一隻 agent）、kernel、llm（llm kernel，只有假模型）
tool/  base/（十支基本工具）、demo/
doc/   agent.md（給 agent 讀）、spec/（規範複本）、installed-from
```

`src/eca-claude/agent/system.md` 是這夾的 `system.md` 接 `eca-claude-system.md`（五百字內）。`$AOS_HOME` 裡只放裝進去的：跑起來的東西、金鑰、自己的設定都放外面，重裝會整棵蓋掉。

## 起停

```sh
mkdir -p ~/aos9/conf && : > ~/aos9/conf/root.env    # 一份 <名>.env 起一個 kernel，根在 ~/aos9/run/<名>
AOS9_CWD=~/repo/aos aos9-up                          # 第一次起順便起 eca，工作夾是 AOS9_CWD
aos exec ~/aos9/run/root/kernel/procs/eca-claude/eca open -a   # 接畫面；離開 Ctrl-] d
aos9-down                                            # 全部停（記成 sleeping，下次 aos9-up 叫醒）
```

兩支都有 `--help`。手動也行：`kernel K &`，`aos req K kernel exec $AOS_HOME/src/eca-claude`，`aos req K ctl stop`。

## 換版

```sh
aos9-down && rm -rf "$AOS_HOME" && proto9/install/install "$AOS_HOME" && aos9-up
```

一定裝回同一個路徑（樹裡記的都是指進 `$AOS_HOME` 的絕對路徑）。先停再裝；沒停就裝，跑著的用舊程式到下次重起。退回＝checkout 舊 commit 再做一次。舊的 agent 留著舊的系統提示與工具，要新的就重起一隻。`aos9-switch`（帶日期夾的舊換法）等 aos-boot 做出來就刪。

## 常見問題

- **eca 做事會問人嗎？** 不會：`agent/llm` 帶 `--dangerously-skip-permissions`。不要就 `aos req X agent llm set …` 換旗標。
- **第一次開畫面卡住？** Claude Code 在問信不信任這個夾：接畫面答一次，之前外面的話投不進去。
- **log 在哪？** 預設不寫；`kernel exec --log log.txt …`（最上層 `kernel --log log.txt K`）才寫進本體的 `log.txt`。
- **重起後 agent 沒回來？** 名單 `K/kernel/registry.json` 預設開；`K/kernel/conf.json` 寫 `{"registry": "off"}` 才關，關了就不叫醒。
- **另一個 Claude 帳號？** `aos req R kernel exec --name alt --env CLAUDE_CONFIG_DIR=$HOME/.claude-alt $AOS_HOME/src/kernel`，再往 alt 底下起 eca。
- **接真模型？** 把 `src/llm` 複製到 `$AOS_HOME` 外面改 `llm/conf.json`，金鑰檔也放外面。
- **改了 `src/` 裡的東西？** 重裝會蓋回去：複製到外面再改，從那裡 `kernel exec`。

## 這夾的檔

| 檔 | 做什麼 |
|---|---|
| `install` | 安裝程式 |
| `system.md`、`eca-claude-system.md` | 系統提示：通用那份、eca 多的兩句 |
| `agent.md` | 裝成 `doc/agent.md` |
| `aos9-up`、`aos9-down` | 起停，裝進 `bin/` |
| `aos9-switch`、`aos9-switch-p9ft` | 舊換法，從 repo 跑，不裝 |
