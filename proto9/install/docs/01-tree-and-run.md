安裝程式裝出來的 `$AOS_HOME` 裡有什麼，以及裝好以後怎麼起、接畫面、掛載、停。

← [入口](../README.md)｜涵蓋：裝出什麼、起停｜下一份 [02-model](02-model.md)

## 裝出什麼

```
bin/   aos aos-kernel aos-boot aos-shutdown aos-mount aos-unmount aos-mcp aos-eca-llm aos-eca-usage aos-llm-kernel aos-webchat aos-webchat-llm aos-layout-check aos-me aos-peer-setup aos-tg
lib/   程式：base/、proc/、llm/、webchat/、agent/（照規範的領域，proto9/lib 原樣）、aostool/、p9ft/、peer/（港口的程式與 eca-peer 樣板，見 proto9/tool/peer/README.md）、tg/（Telegram 橋，見 proto9/tool/tg/README.md；上樹的 tg-up、butler-src 不裝，從 repo 跑）
src/   eca-claude（Claude Code 的 eca）、fsm-text（沒有殼的 fsm，走 llm kernel）、fsm-image（同 fsm-text，帶擴充 image、模型名 `smart-and-can-see-image`）、human（你自己當一隻 agent）、kernel、llm（llm kernel，只有假模型，見 [02](02-model.md)「先接一個模型」）、tg（Telegram 橋當一隻 proc，`.exec` 連到 `lib/tg/tg`，見 proto9/tool/tg/setup.md）
tool/  base/（十支基本工具）、demo/
doc/   handbook/（給 agent 查的手冊，從 handbook/readme.md 讀起）、agent.md（連到 handbook/readme.md 的相對連結）、installed-from
iface/ 規範全文（proto9/spec 原樣，從 iface/readme.md 讀起）
```

`bin/` 裡的名字是 `aos`，或以 `aos-` 開頭。**過渡用、活樹換成新名字後就拿掉**：舊名字 `kernel`、`eca-llm`、`eca-usage`、`llm-kernel`、`webchat`、`webchat-llm`、`layout-check`、`me` 也裝在 `bin/`，各是連到新名字的相對連結（活樹的實例裡記著 `$AOS_HOME/bin/kernel`、`bin/eca-llm` 這類絕對路徑）。

`src/eca-claude/agent/system.md` 是這夾的 `system.md` 接 `eca-claude-system.md`。每個 `src/<名>` 多一個 `.decl`：安裝時照它 `help` 印的那幾列寫的宣告，說這個原始碼夾本身能怎麼叫（`aos decl $AOS_HOME/src/<名>` 看得到）。`$AOS_HOME` 裡只放裝進去的：跑起來的東西、金鑰、自己的設定都放外面，重裝會整棵蓋掉。

## 起停

```sh
aos-boot ~/aos/run/root        # 起最上層 kernel；根要在 $AOS_HOME 外面，不在就建，上層缺的整條都建
aos req ~/aos/run/root kernel exec --name eca-claude --cwd ~/repo/aos $AOS_HOME/src/eca-claude   # 第一次：起 eca
aos exec ~/aos/run/root/kernel/procs/eca-claude/eca open -a   # 接畫面；離開 Ctrl-] d
aos-mount ~/aos/run/root       # 攤平掛到 $XDG_RUNTIME_DIR/aos-mount/root-normal，印出路徑；卸：aos-unmount <路徑>
aos-shutdown ~/aos/run/root    # 停；在跑的記成 sleeping，下次 aos-boot 叫醒
```

四支都可以不給路徑：`aos-boot`、`aos-shutdown`、`aos-mount` 的根預設 `~/aos/run/root`，`aos-mount`、`aos-unmount` 的掛載點預設 `~/aos/mnt`（只給根時 `aos-mount` 照舊掛到 `$XDG_RUNTIME_DIR` 底下；不給路徑而 `~/aos/mnt` 已經掛著時 `aos-mount` 報錯退 1，要另一種檢視就自己給掛載點，例如 `aos-mount --view agent ~/aos/run/root ~/aos/mnt-agent`）；預設的根不在就報錯、不建（要建就把路徑寫出來）。`aos-boot --log log.txt <root>` 才寫 log。kernel 拿到的是下指令那個殼的環境。兩支都有 `--help`；起不來時轉述 kernel 那一行 `error:`，停完還有活著的會列 pid、不殺。
