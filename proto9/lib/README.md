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
| `base/` | 共用模組：`aospath`、`aoslib`（把下面各模組的名字集中轉出，`import aoslib as L`）、`aosargs`（一次呼叫的字）、`aoshelp`（`help` 的回答）、`aosdata`（讀原始碼夾與 tooldef）、`aosmt`（metatable 的找法）、讀宣告的六支（不叫 X）：`aosdecl`（鍵：哪些鍵看、寫得對不對、哪一條來答、哪些以這些字開頭、help 會印的那幾行）、`aosdeclfields`（一個呼叫的欄位該長怎樣、一條成本）、`aosdeclread`（一份宣告的 JSON：`decl`、`calls`、自己的條、`include` 的各項、`.decl` 夾裡的檔）、`aosdeclinc`（include 的位址：怎麼印、指到哪、讀出那份宣告）、`aosdeclflat`（一份宣告連同 include 攤平：照順序、`at`、一樣的只算一次、自己的條疊上去）、`aosdeclload`（載入 X 的宣告 `Decl`：找 `.decl`、檔或夾裡每個檔攤平再合、工具夾、`.json` 檔當一份）、`aosdeclw`（寫的那邊：help 列變成宣告的條、照面向分檔、一個檔的宣告、起來時整夾寫）、`aosdeclfile`（`.decl` 的檔：一份宣告的全文與文字、`X/.decl/` 一個檔一個檔寫、拿掉、起來時清掉、一行警告）、`aosdeclclaim`（寫的人宣稱哪些介面：認得的介面與掛在哪、include 哪些、剩下的額外條；讀不到或讀回來會少東西就照舊全寫）、`aoslog`（proc 的 log：一行的格式、修剪、開檔） |
| [base/cmd/](base/cmd/README.md) | `aos` 指令 |
| [base/req/](base/req/README.md) | 發請求與收請求、`layout-check` |
| `base/ext/` | `extdom.py`：ext 本身，`ExtList` 是一級的清單（ls、add、rm、help 與存進本體的那份），agent、eca、kernel 各級共用 |
| `base/iface/` | `aosiface.py`：照名字找節點介面的定義（`aos-mount --view` 用）；`places()` 也是 `.decl` 的 include 找 `aos-spec/…` 的地方 |
| `proc/` | `proclib.py`：不是 agent 的 proc 共用的那半（llm kernel、webchat 用；`own_list` 讓 proc 有自己的清單，llm kernel 用） |
| `proc/hook/` | `prochook.py`：proc 自己領域的 hook（llm kernel、webchat 用） |
| [proc/kernel/](proc/kernel/README.md) | kernel、`aos-boot`、`aos-shutdown` |
| [proc/ns/](proc/ns/README.md) | 關起來跑（`--ns`） |
| [llm/](llm/README.md) | 出廠的 llm |
| [llm/kernel/](llm/kernel/README.md) | llm kernel（自己一隻 proc，或帶在 agent 身上） |
| [webchat/](webchat/README.md) | webchat proc |
| [agent/](agent/README.md) | agent 本身；底下 `image/`（`agentmedia.py`，沒有入口）與各擴充的夾，見那份 |

`aos-mount` 與它包的 p9ft 不在這裡，在 [tool/p9ft/](../tool/p9ft/README.md)，裝好在 `lib/p9ft/`。
