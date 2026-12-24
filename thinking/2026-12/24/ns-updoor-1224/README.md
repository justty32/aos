ns-updoor-1224：關進盒子的 agent 碰不碰得到起它的 kernel，現在只看 ns 清單，沒有另外的規矩；清單寫上那個 agent 的收件口，它就能寄信上去。

## 他的話

- 「gocg必須能聯絡到你」「你的信箱就是掛載到他的namespace中的某個地方」
- 11:41 關於「碰不到起它的那個 kernel 的任何東西」：「爛死了，拿掉。要擋就用namespace。」

## 做成什麼

- 拿掉寫死的規矩：以前起它的 kernel（X）整個夾自動蓋掉，清單寫到 X 底下的路徑、cwd 在 X 底下，一律不起。現在 X 跟別的路徑一樣。
- 寄信給起它的 agent：`"ro": ["X/agent/mail/door"], "hide": ["X/agent/mail/door/spool"]`。只要這個夾；`.exec`、`meta.json` 不用列（寄的人不跑對方的程式）。`hide` 那行讓它看不到別人寄來還沒收的信。
- 掛在原路徑：信的 `from`、`to`、`--re` 裡外一樣。另一種（掛在盒子裡固定的地方）會讓 `to` 變成盒子裡才有的路徑，回信還是要真路徑，所以沒做；以後可以當多一個名字加。

## 現有清單會怎樣

| 清單 | 以前 | 現在 |
|---|---|---|
| `rest: hidden`，沒寫 X 的路徑 | 看不到 X | 一樣 |
| `rest: hidden`，寫了 X 的路徑或 X 上層的夾 | X 的路徑：不起；上層：X 那塊蓋掉 | 照給 |
| `rest: ro`、`open`，或沒有 `fs`（只寫 `mem` 等） | X 自動蓋掉 | 看得到，連得到 X 的 sock；要擋寫 `"hide": ["X"]` |

12-24 看活樹：只有 navbot 的 `kernel/ns.json`（關 main）與 gocg 的清單，都是 `rest: hidden`、沒寫自己 kernel 的路徑，不受影響。

## 留著的規矩（管的是別的事）

- 自己改得動的連結不跟、清單檔不能放在它可寫的地方：不然它能自己把盒子改大。
- `P/ns`、`P/agent/mail/.exec` 裡面改不了：外面的人會讀、會跑。
- 收信那邊的檢查（aos_box）：管外面的人讀盒子裡的東西，跟這條無關。

## 冷審後補的

- `hide` 改成比真路徑：以前經連結列進來的夾、經連結的 cwd，會讓 `hide` 擋不到；現在擋 kernel 全靠它，所以補。
- `rw` 寫了 X 時，盒子裡不能把 P 上面的夾改名、換一個假的本體（外面的人會跑假的程式）；`rest: open` 不管這個。
- 沒補：`rest: open` 加 `hide: ["X"]` 擋得住平常，擋不住存心的（它改得到自己的清單檔，也連得到使用者的 session bus）。規範本來就說只有 `hidden` 才關得住。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪 |
|---|---|---|---|
| 等著的信看不看得到 | 看得到，跟別的路徑一樣 | 寫清單的人 | 清單的 `hide` |
| 清單把 `X/kernel/ns.json` 寫成 `rw` | 照給，它能改下次的共用清單 | 寫清單的人 | 清單 |
| 起的時候要不要警告「給了 kernel 的 sock」 | 不警告，寫在規範 | 還不能設 | `spec/proc/ns/kernel.md` |

## 怎麼驗的

- 新測試 ns-updoor（201 項）；ns-sock 改一項（`instance-refused` 變 `instance-given`）、ns-hide 加五類。舊碼上：ns-updoor 49 項不過，ns-sock 1、ns-hide 5。
- 真的 haiku eca 關在真的盒子裡（bwrap、systemd scope，自己也帶 kernel，照 gocg 的清單）：用寄信工具寄上去、收回信、再回，重起後再寄，都到。盒子裡讀不到 X 的 `ns.json`、`save.json`、等著的信，刪不掉 `door/.sock`。
- 冷審兩輪（opus 當壞人）。
- 已知的小地方：清單只給 `X/kernel/.sock` 時要打 `aos req X/kernel ls`，`aos req X kernel ls` 要 `X/.sock`；`rest` 是 ro／open 時，`ro` 列一個絕對路徑的連結可能起不來，印的是 bwrap 的原話（以前就這樣，沒改）。Windows 那邊的程式（在 aos-comp-wsl）還留著舊規矩，沒動。
