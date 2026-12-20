照規範做的程式：夾照規範的領域擺，規範 `spec/<路徑>` 的程式在 `lib/<同一個路徑>`。

# proto9/lib

← [proto9](../README.md)｜規範：[spec/impl/main.md](../spec/impl/main.md)「One folder per program」、[spec/impl/py/main.md](../spec/impl/py/main.md)「An entry finds its modules by its real path」｜安裝：[install](../install/README.md)

在 repo 裡直接跑，或裝好後在 `$AOS_HOME/lib/`（安裝原樣複製，`bin/` 是連到這裡的連結）。兩邊佈局一樣，相對路徑在兩邊指到同一個東西。

## 入口怎麼找模組

- 入口從自己的真實路徑往上找到有 `base/aospath.py` 的夾（就是 `lib/`），把那個 `base/` 放進 `sys.path`、`import aospath`。
- `aospath` 把 `DIRS` 列的模組夾依序放到 `sys.path` 最前面，所以模組彼此都用光名字 import。它是唯一知道東西在哪的地方：`prog(<名>)` 給一支程式的絕對路徑（不在 `PROGS` 裡就報錯，不猜），`roots()` 給要綁進籠子的夾（`lib/` 本身）。搬一個檔就是改它在 `DIRS` 或 `PROGS` 的那一列。
- sh 寫的 hook 不走 aospath：從自己的真實路徑算相對位置（`../base/cmd/aos`）。

## 夾

| 夾 | 放什麼 |
|---|---|
| `base/` | 共用模組：`aospath`、`aoslib`（把下面各模組的名字集中轉出，`import aoslib as L`）、`aosargs`（一次呼叫的字）、`aoshelp`（`help` 的回答）、`aosdata`（讀原始碼夾與 tooldef）、`aosmt`（metatable 的找法）、讀宣告的九支（不叫 X）：`aosdecl`（鍵、哪一條來答、help 會印的行）、`aosdeclfields`（一個呼叫的欄位、一條成本）、`aosdeclread`（一份宣告的 JSON）、`aosdeclinc`（include 的位址）、`aosdeclflat`（連同 include 攤平）、`aosdeclload`（載入 X 的宣告 `Decl`）、`aosdeclw`（寫的那邊：help 列變成宣告的條、照面向分檔）、`aosdeclfile`（`X/.decl/` 的檔：寫、拿掉、清掉）、`aosdeclclaim`（寫的人宣稱哪些介面）、`aoslog`（proc 的 log：一行的格式、修剪、開檔）、`aoslogfind`（找 X 的 log、加一行、看尾巴）、`aostime`（aos 寫的 UTC 時間：2026-12-07T14:46:38Z）、`aosfile`（寫整個檔：同夾暫存檔再改名；JSON 照這樣讀寫）、`aoslimit`（eca、llm 兩個 kernel 共用的上限表：`limits.json` 的讀、檢查、`ls`、`set`，`num`） |
| [base/cmd/](base/cmd/README.md) | `aos` 指令 |
| [base/req/](base/req/README.md) | 發請求與收請求、`layout-check` |
| `base/ext/` | `extdom.py`：ext 本身，`ExtList` 是一級的清單（ls、add、rm、help），agent、eca、kernel 各級共用；`extdomlist.py`：`ExtBase`，清單的狀態與 add、rm；`extdomreg.py`：存進本體的那份（meta.json）；`extdomsrc.py`：從原始碼夾讀一級的清單 |
| `base/iface/` | `aosiface.py`：照名字找節點介面的定義（`aos-mount --view` 用）；`places()` 也是 `.decl` 的 include 找 `aos-spec/…` 的地方 |
| `proc/` | `proclib.py`：不是 agent 的 proc 共用的那半（llm kernel、webchat 用）；`procown.py`：proc 自己的清單（`OwnList`，llm kernel 用）與宣告（`declare`），`proclib.Proc` 的基底 |
| `proc/hook/` | `prochook.py`：proc 自己領域的 hook（llm kernel、webchat 用） |
| [proc/kernel/](proc/kernel/README.md) | kernel、`aos-boot`、`aos-shutdown` |
| [proc/ns/](proc/ns/README.md) | 關起來跑（`--ns`） |
| [llm/](llm/README.md) | 出廠的 llm |
| [llm/kernel/](llm/kernel/README.md) | llm kernel（自己一隻 proc，或帶在 agent 身上） |
| [webchat/](webchat/README.md) | webchat proc |
| [agent/](agent/README.md) | agent 本身；底下 `image/`（`agentmedia.py`，沒有入口）與各擴充的夾，見那份 |

`aos-mount` 與它包的 p9ft 不在這裡，在 [tool/p9ft/](../tool/p9ft/README.md)，裝好在 `lib/p9ft/`。
