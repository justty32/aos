`proto9/install` 這夾每個檔做什麼，以及改系統提示與手冊那幾份字的規矩。

← [入口](../README.md)｜涵蓋：這夾的檔、改這幾份字的規矩｜上一份 [03-update-and-faq](03-update-and-faq.md)｜下一份 [05-eca-kernel](05-eca-kernel.md)

## 這夾的檔

| 檔 | 做什麼 |
|---|---|
| `install` | 安裝程式的入口：查參數與目的夾、建 `bin/ lib/ src/ tool/ doc/`，依序在同一個殼裡跑下面三步（三支都不單獨跑），寫 `doc/installed-from` |
| `install-copy` | 第一步：抄 `lib/`、工具包、`src/`（連同系統提示與各夾的 `.decl`）、`doc/`、`iface/` |
| `install-bin` | 第二步：做 `bin/`，每個指令一個相對連結，連到 `lib/` 底下那一支同名檔；名字是 `aos` 或 `aos-` 開頭：`aos`、`aos-kernel`、`aos-boot`、`aos-shutdown`、`aos-mount`、`aos-unmount`、`aos-mcp`、`aos-eca-llm`、`aos-eca-usage`、`aos-llm-kernel`、`aos-webchat`、`aos-webchat-llm`、`aos-layout-check`、`aos-me`、`aos-peer-setup`、`aos-tg`、`aos-eca-kernel`、`aos-eca-run`，另有過渡用的舊名字連結 |
| `install-end` | 最後一步：先編好模組、拿掉別人的寫權、查 `proto9/tool/` 每一套是不是都歸了類（沒歸類的由 `install` 報、退 3） |
| `decl-src` | 安裝程式的一步：抄好 `src/*` 之後，照各原始碼夾 `S help` 印的那幾列寫它的 `S/.decl`（一個檔；規範 `base/decl` 的「Who writes declarations」）；`.decl` 不放 repo |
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
