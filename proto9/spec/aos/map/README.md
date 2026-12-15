這夾放 aos 規範夾每個檔的出處：以現行條號為鍵，每一條出自 UA 哪版哪條或原話第幾段、哪個 commit，檔頭「需要」列了誰各因為哪一條，與還開著的拿不準。現行的 map 不記各版改了什麼、字動了哪些（看 git 與 tag）；以前以版號為軸的對照與紀錄凍結在 `history/`（見下面）。不是規範。base、iface、iface-check、tooldef 四份 12-15 搬進各自的夾，叫 `map.md`；其餘的還在這夾。

← [aos 規範夾](../README.md)

每份以現行條號為鍵，分四節：「現行版本」（只指回規範檔頭，版號不在這裡抄）、「每條的出處」（含「檔頭的需要」）、「還開著的」（拿不準、洞、規範與程式不一致的註記）、「歷史」。以前以 UA 版號或舊條號為軸的對照表，12-12 原文搬到 `history/<份>.md`（凍結，不再更新）。

檔名跟規範檔同名；擴充的叫 `ext-<短名字>.md`。擴充 goal、compact、tools-call、as-kernel 沒有自己的檔，併在 [agent.md](agent/README.md)。

| 對照表 | 規範檔 |
|---|---|
| [kernel.md](kernel.md) | [../kernel.md](../kernel/README.md) |
| [proc.md](proc.md) | [../proc.md](../proc/README.md) |
| [agent-src.md](agent-src.md) | [../agent-src.md](../agent-src.md) |
| [../base/map.md](../base/map.md) | [../base.md](../base/README.md) |
| [req.md](req.md) | [../req.md](../req.md) |
| [aos-cmd.md](aos-cmd.md) | [../aos-cmd.md](../aos-cmd.md) |
| [agent.md](agent/README.md) | [../agent.md](../agent/README.md) |
| [timer.md](timer.md) | [../timer.md](../timer.md) |
| [mail.md](mail.md) | [../mail.md](../mail.md) |
| [../tooldef/map.md](../tooldef/map.md) | [../tooldef.md](../tooldef/README.md) |
| [hook.md](hook.md) | [../hook.md](../hook.md) |
| [llm.md](llm.md) | [../llm.md](../llm/README.md) |
| [eca.md](eca.md) | [../eca.md](../eca/README.md) |
| [webchat.md](webchat.md) | [../webchat.md](../webchat.md) |
| [wca.md](wca.md) | [../wca.md](../wca.md) |
| — | [../user.md](../user.md)（已拿掉，沒有出處表；檔裡「人類就是一隻普通的agent…」那句出自第 303、304、307 段） |
| [llm-kernel.md](llm-kernel.md) | [../llm-kernel.md](../llm-kernel.md) |
| [../iface/map.md](../iface/map.md) | [../iface.md](../iface/README.md) |
| [../iface/iface-check/map.md](../iface/iface-check/map.md) | [../iface-check.md](../iface/iface-check/README.md) |
| [home.md](home.md) | [../home.md](../home.md) |
| [ext-common.md](ext-common.md) | [../ext-common.md](../ext-common.md) |
| [tool-shell.md](tool-shell.md)（只記拿掉的依據段號） | [../tool-shell.md](../tool-shell.md)（已拿掉，給人用的指令改成 [../aos-cmd.md](../aos-cmd.md)） |
| [agent.md](agent/README.md)（併在一起） | [../ext/goal.md](../ext/goal.md) |
| [agent.md](agent/README.md)（併在一起） | [../ext/compact.md](../ext/compact.md) |
| [agent.md](agent/README.md)（併在一起） | [../ext/tools-call.md](../ext/tools-call.md) |
| [ext-llm-self.md](ext-llm-self.md) | [../ext/llm-self.md](../ext/llm-self.md) |
| [agent.md](agent/README.md)（併在一起） | [../ext/as-kernel.md](../ext/as-kernel.md) |
| [ext-aos-mcp.md](ext-aos-mcp.md) | [../ext/aos-mcp.md](../ext/aos-mcp.md) |
| [ext-eca-a2a.md](ext-eca-a2a.md) | [../ext/eca-a2a.md](../ext/eca-a2a.md) |
