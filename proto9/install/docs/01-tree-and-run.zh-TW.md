安裝程式裝出來的 `$AOS_HOME` 裡有什麼，以及裝好以後怎麼起、接畫面、掛載、停。

[English](01-tree-and-run.md) | 繁體中文

← [入口](../README.zh-TW.md)｜涵蓋：裝出什麼、起停｜下一份 [02-model](02-model.zh-TW.md)

## 裝出什麼

```
bin/   aos aos-kernel aos-boot aos-shutdown aos-mount aos-unmount aos-mcp aos-eca-llm aos-eca-usage aos-eca-kernel aos-eca-run aos-llm-kernel aos-webchat aos-webchat-llm aos-layout-check aos-me aos-peer-setup aos-top aos-watch aos-ping aos-fork
lib/   程式：base/、proc/、llm/、webchat/、agent/（照規範的領域，proto9/lib 原樣）、aos_tool/、p9ft/、peer/（港口的程式與 eca-peer 樣板，見 proto9/tool/peer/README.md）
src/   eca-claude（Claude Code 的 eca）、fsm-text（沒有殼的 fsm，走 llm kernel）、fsm-image（同 fsm-text，帶擴充 image、模型名 `smart-and-can-see-image`）、fsm-image-gen（同 fsm-image，模型名 `smart-and-can-draw-image`，會畫圖的）、human（你自己當一隻 agent）、kernel、eca-kernel（eca kernel，一台電腦一隻，見 [05](05-eca-kernel.zh-TW.md)）、llm（llm kernel，只有假模型，見 [02](02-model.zh-TW.md)「先接一個模型」）
tool/  base/（十支基本工具）、demo/
doc/   handbook/（給 agent 查的手冊，從 handbook/readme.md 讀起）、agent.md（連到 handbook/readme.md 的相對連結）、installed-from
spec/ 規範全文（proto9/spec 原樣，從 spec/readme.md 讀起）
```

`bin/` 裡的名字是 `aos`，或以 `aos-` 開頭。過渡用的舊名字（`kernel`、`eca-llm`、`eca-usage`、`llm-kernel`、`webchat`、`webchat-llm`、`layout-check`、`me`）已經拿掉，`bin/` 裡不再有。

`src/eca-claude/agent/system.md` 是這夾的 `system.md` 接 `eca-claude-system.md`。`$AOS_HOME` 裡只放裝進去的：跑起來的東西、金鑰、自己的設定都放外面，重裝會整棵蓋掉。

## 起停

```sh
aos-boot ~/aos/run/root        # 起最上層 kernel；根要在 $AOS_HOME 外面，不在就建，上層缺的整條都建
aos req ~/aos/run/root kernel exec --name eca-claude --cwd ~/repo/aos $AOS_HOME/src/eca-claude   # 第一次：起 eca
aos exec ~/aos/run/root/kernel/procs/eca-claude/eca open -a   # 接畫面；離開 Ctrl-] d
aos req ~/aos/run/root/kernel/procs/eca-claude agent ask -t 120 "Say OK in one word."   # 問它一句；eca 跟別的 agent 一樣用 agent ask
aos req ~/aos/run/root kernel ls -l   # 列出跑著的東西、狀態和從哪起的
aos-mount ~/aos/run/root       # 攤平掛到 $XDG_RUNTIME_DIR/aos-mount/root-normal，印出路徑；卸：aos-unmount <路徑>
aos-shutdown ~/aos/run/root    # 停；在跑的記成 sleeping，下次 aos-boot 叫醒（叫醒後畫面是關的，要再 eca open）
```

`eca open` 不帶 `-a` 只開不接（印出 `attach:` 那行）。第一次開畫面，Claude Code 會問信不信任這個夾（Trust this folder?），要接上畫面答一次。沒開畫面時 `agent ask` 照常回答；只有畫面開著、這題又還沒答時，`agent ask` 投不進去、退 3，見 [03 常見問題](03-update-and-faq.zh-TW.md)。

四支都可以不給路徑：`aos-boot`、`aos-shutdown` 的根預設 `~/aos/run/root`，`aos-mount` 的根預設 `~/aos/run/root`、只有 `~/aos/run` 是 kernel 根時用 `~/aos/run`，`aos-mount`、`aos-unmount` 的掛載點預設 `~/aos/mnt`（只給根時 `aos-mount` 照舊掛到 `$XDG_RUNTIME_DIR` 底下；不給路徑而 `~/aos/mnt` 已經掛著時 `aos-mount` 報錯退 1，要另一種檢視就自己給掛載點，例如 `aos-mount --view agent ~/aos/run/root ~/aos/mnt-agent`）；預設的根不在就報錯、不建（要建就把路徑寫出來）。`aos-boot --log log.txt <root>` 才寫 log。kernel 拿到的是下指令那個殼的環境。兩支都有 `--help`；起不來時轉述 kernel 那一行 `error:`，停完還有活著的會列 pid、不殺。
