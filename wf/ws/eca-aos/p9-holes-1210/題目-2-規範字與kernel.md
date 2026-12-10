規範還開著的洞，第二組：條文的字、kernel 領域、停了之後留下的狀態檔，第 10～17 題。

← [總覽](題目.md)｜上一組 [題目-1](題目-1-擴充清單.md)｜下一組 [題目-3](題目-3-工具與丙.md)

標記：〔規範〕＝規範條文已經寫的；〔原型〕＝程式自己定的；〔推〕＝我推的。

## 第二組：eca 與 agent 的條文

**10. eca 的清單忘了寫 llm-self，怎麼辦？**（甲；洞 221，map/eca.md）
- 例子：有人做一個 eca 原始碼夾，`S/agent/meta.json` 寫 `{"ext": ["goal", "compact", "tools-call", "aos-mcp"]}`，漏了 llm-self。起來後 CLI 拿不到 `AOS_AGENT_SELF`，認不出自己是哪隻，eca 第8條做不到，變成一次性的對話。
- 〔規範〕eca 檔頭寫需要擴充 llm-self；擴充通用規範寫「沒列的不帶」。兩句碰在一起沒人說怎麼辦。
- 甲：eca 第11條寫明「eca 的 agent 清單一定要列 llm-self」，程式在沒列時警告一行（推；一句話加一行警告）。
- 乙：eca 不看清單，自己一定帶 llm-self。
- 丙：照現在，沒列就是沒有，做的人自己負責。

**11. 斷掉的工具或 hook 連結，警告印在 stderr，跟「不往 stderr 印」對不上。**（甲；洞 211，map/agent/03-拿不準與需要.md）
- 例子：`S/agent/hooks/…` 裡有一個連到不存在的檔的連結。一次性的 `aoscall $S agent hook ls` 在 stderr 多印 `source hook …: a link to nothing (…); it is kept and fails when called`。跑著的那隻：警告只在 `aoscall $X agent status` 第二行之後與 `$X/log`。
- 〔規範〕agent 第8條：agent 的指令一律不往 stderr 印東西。〔原型〕照你第 297 段「壞了要警告」加的。
- 甲：條文補例外「一次性的指令，原始碼夾裡斷掉的連結可以在 stderr 警告」（推；你要的就是看得到）。
- 乙：程式改成一次性的也不印 stderr，只寫 log（人打指令時看不到）。

**12. 基礎通用規範・呼叫第8條「目前還不需要meta，先預留位置」這半句要不要拿掉？**（乙；洞 223，map/agent-src.md）
- 例子：擴充通用規範第5條已經在用 meta（`S/.aosm` → `S/meta.json` 的 `{"ext": [...]}`），那半句已經不準。
- 甲：拿掉那半句，基礎通用規範升版號（推）。
- 乙：照留。

**13. 基礎通用規範・呼叫第9條建議的頂層擺法，要不要加上 `meta.json`？**（乙；洞 254，map/ext-common.md）
- 例子：你第 333 段把 X 這一級的清單放在 `$X/meta.json`；可是第9條建議根基頂層只放 `.sock`、`.in`、`.out`、`.exec`、`.iface`、`.aosm` 與 `state`、`log`、`src`，沒有 `meta.json`。
- 〔原型〕`layout-check` 已把頂層的 `meta.json` 算成建議的擺法、不提醒。
- 甲：第9條加上 `meta.json`（推；跟第 333 段對上）。
- 乙：不加，`layout-check` 改回會提醒。

## 第三組：kernel 領域（第 14 題是上游）

**14. as-kernel 這份規範要不要改名、搬家？**（甲；洞 232，map/agent/03-拿不準與需要.md）
- 例子：指令早就是 `aoscall $X ext add kernel`，可是規範檔還叫 `proto9/spec/aos/ext/as-kernel.md`，標題「aos as-kernel 0.2.0」，放在擴充夾，出處併在 map/agent.md。你第 314 段說它不是 agent 的擴充，是 X 這一級多帶的 kernel 領域。
- 甲：搬出 `ext/`，改叫「agent 兼 kernel」（檔名例 `agent-kernel.md`），出處另開 map 檔（推；名字跟它講的事對上：agent 帶了 kernel 領域時多的規矩）。
- 乙：併進 kernel 規範，當其中一節。
- 丙：照舊。

**15. 「agent 暫停時，它起的 proc 照跑」要不要寫進條文？**（乙；HANDOFF 12-09 早記的「as-kernel 第1條末尾 pause 那句」）
- 例子：alice 帶了 kernel，底下起了 bob。`aoscall $X agent ctl pause` 之後 alice 停在兩步之間，bob 照跑，`aoscall $X kernel ls` 照常回。
- 〔原型〕本來就這樣（agent 的 pause 不碰 kernel 那塊）。道理是你第 249 段說的「agent 停下來，不代表同物件的 kernel 功能也要停」，現在只記在原話裡。
- 甲：在 as-kernel 第1條末尾補這一句（推；免得別的實作以為要一起停）。
- 乙：不寫，留在原話。

## 第四組：停了之後留下的狀態檔（第 16 題是上游）

**16. proc 結束了就拿掉 `X/state`，行嗎？**（乙；洞 210，map/proc.md）
- 例子：`aoscall $K kernel kill bob` 之後，`ls $K/kernel/procs/bob` 沒有 `state` 這個檔，不會再印 stopping。
- 〔原型〕照你第 297 段「停了還印 stopping 要修」做的，拿掉檔是程式自己定的。
- 甲：照現在（推）。
- 乙：留著檔、寫成 stopped（proc 第2條要改成第一行可以是 stopped）。

**17. 領域自己的狀態檔，停了之後還寫著舊的，要不要收？**（甲；洞 213、214，map/kernel.md、map/llm-kernel.md）
- 例子一：alice 被 `kill -9`。kernel 拿掉了 `$X/state` 和 sock，可是 `$X/agent/status` 還寫 `idle`，`aoscall $X agent status` 照樣印 idle、回 0。
- 例子二：llm kernel 正常停了，`$L/llm/status` 還寫 `stopping`，`aoscall $L llm status` 照印。跟第 297 段你要修的「停了還印 stopping」是同一種。
- 〔原型〕agent 正常停時已經會拿掉自己的 `X/agent/status`；llm kernel 沒有；被 kill -9 時沒人收。
- 甲：誰寫的誰收：llm kernel 補上「停時拿掉」；被 kill -9 留下的不管，規範寫明「`X/state` 不在，就別信領域的狀態檔」（推）。
- 乙：kernel 收拾時連 `X/<領域>/status` 一起拿掉（kernel 要認得別的領域的檔）。
- 丙：照現在，只在規範寫明會留舊的。
