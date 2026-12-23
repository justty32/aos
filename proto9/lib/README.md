照規範做的程式：夾照規範的領域擺，規範 `spec/<路徑>` 的程式在 `lib/<同一個路徑>`。

# proto9/lib

← [proto9](../README.md)｜規範：[spec/impl/main.md](../spec/impl/main.md)「One folder per program」、[spec/impl/py/main.md](../spec/impl/py/main.md)「An entry finds its modules by its real path」｜安裝：[install](../install/README.md)

在 repo 裡直接跑，或裝好後在 `$AOS_HOME/lib/`（安裝原樣複製，`bin/` 是連到這裡的連結）。兩邊佈局一樣，相對路徑在兩邊指到同一個東西。

## 入口怎麼找模組

- 入口從自己的真實路徑往上找到有 `base/aos_path.py` 的夾（就是 `lib/`），把那個 `base/` 放進 `sys.path`、`import aos_path`。
- `aos_path` 把 `DIRS` 列的模組夾依序放到 `sys.path` 最前面，所以模組彼此都用光名字 import。它是唯一知道東西在哪的地方：`prog(<名>)` 給一支程式的絕對路徑（不在 `PROGS` 裡就報錯，不猜），`roots()` 給要綁進籠子的夾（`lib/` 本身）。搬一個檔就是改它在 `DIRS` 或 `PROGS` 的那一列。
- 舊名 `base/aospath.py`、`base/aoslib.py`、`$AOS_HOME/lib/aostool/` 只是轉接（12-22 aosxxx 改 aos_xxx），留給 aos 外的程式（aos-private 的 tg）；aos 自己的程式一律用新名。
- sh 寫的 hook 不走 aos_path：從自己的真實路徑算相對位置（`../base/cmd/aos`）。

## 夾

| 夾 | 放什麼 |
|---|---|
| `base/` | 共用模組：`aos_path`、`aos_lib`（把下面各模組的名字集中轉出，`import aos_lib as L`）、`aos_args`（一次呼叫的字）、`aos_help`（`help` 的回答）、`aos_data`（讀原始碼夾與 tooldef）、`aos_mt`（metatable 的找法）、`aos_log`（proc 的 log：一行的格式、修剪、開檔）、`aos_logfind`（找 X 的 log、加一行、看尾巴）、`aos_time`（aos 寫的 UTC 時間：2026-12-07T14:46:38Z）、`aos_file`（寫整個檔：同夾暫存檔再改名；JSON 照這樣讀寫）、`aos_limit`（eca、llm 兩個 kernel 共用的上限表：`limits.json` 的讀、檢查、`ls`、`set`，`num`）、`aos_stat`（成本型別的運算：add、sub、merge、compare、scalar、convert、diff）、`aos_stat_type`（成本型別的底層：常數、`OpError` 與 `Broken`、`type.json` 的讀與檢查；`aos_stat` 轉出同名）、`aos_stat_claim`（評估取用 part、match、limit_reading；宣稱檔的路徑 claim_path）、`aos_stat_fit`（型別夾合不合成本概念：comparable、addable、subtractable、scalar、reaches；值合不合型別 value_fits） |
| [base/cmd/](base/cmd/README.md) | `aos` 指令 |
| [base/req/](base/req/README.md) | 發請求與收請求、`layout-check` |
| `base/ext/` | `extdom.py`：ext 本身，`ExtList` 是一級的清單（ls、add、rm、help），agent、eca、kernel 各級共用；`extdomlist.py`：`ExtBase`，清單的狀態與 add、rm；`extdomreg.py`：存進本體的那份（meta.json）；`extdomsrc.py`：從原始碼夾讀一級的清單 |
| `base/spec/` | `aos_spec.py`：照名字找節點介面的定義（`aos-mount --view` 用）；`aos_iface.py` 是舊名轉接（12-22 iface 改 spec），只給 aos 外的程式 |
| `proc/` | `proclib.py`：不是 agent 的 proc 共用的那半（llm kernel、webchat 用）；`procown.py`：proc 自己的清單（`OwnList`，llm kernel 用），`proclib.Proc` 的基底 |
| `proc/hook/` | `prochook.py`：proc 自己領域的 hook（llm kernel、webchat 用） |
| [proc/kernel/](proc/kernel/README.md) | kernel、`aos-boot`、`aos-shutdown` |
| `proc/top/`、`procview.py` | `aos-top`：一張表看 kernel 底下誰在跑、在等什麼、花了多少（`--watch` 加看門狗記的）；`procview` 是它跟 `aos-watch` 共用的讀法 |
| `proc/watch/` | `aos-watch`：看門狗，跑一次就結束，照政策檔重起當掉或沒回應的 proc、寄信（`watchact.py`） |
| [proc/ns/](proc/ns/README.md) | 關起來跑（`--ns`） |
| [llm/](llm/README.md) | 出廠的 llm |
| [llm/kernel/](llm/kernel/README.md) | llm kernel（自己一隻 proc，或帶在 agent 身上） |
| [webchat/](webchat/README.md) | webchat proc |
| [agent/](agent/README.md) | agent 本身；底下 `image/`（`agentmedia.py`，沒有入口）與各擴充的夾，見那份 |

`aos-mount` 與它包的 p9ft 不在這裡，在 [tool/p9ft/](../tool/p9ft/README.md)，裝好在 `lib/p9ft/`。
