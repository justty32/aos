pointer-sock-1222：mail 認得 pointer file 的 `.sock`（Windows agent 用的）——mailput 與 mail-exec 直接經 TCP 把信交給對方，不再當「沒在跑」放進 spool；新測試 mail-pointer。

# pointer-sock-1222

← [日索引](../README.md)

依據：他 12-21「要改」；alt 派工，規格在 `~/repo/aos-comp-wsl/plan/aos-pointer-sock-mailput.md`。opus 帶隊審收，sonnet 寫碼與測試。

## 改了什麼

- `proto9/lib/agent/mail/mailput.py`：`_hand_sock` 遇到一般檔，用同一個 fd（`/proc/self/fd/<kfd>`）交給 `aossock.pointer` 認；認得就走新的 `hand_tcp`：連 TCP、`aossock._hello` 送 token 等 `ok`，再走跟 unix 同一段的 `_talk`（從 `hand()` 拆出來，unix 那條字句與返回碼不變）。連不上、逾時、token 沒回 `ok`（`NotOk`）都回 None＝放進 spool：這時信一個字都還沒送，放 spool 不會重複。
- `proto9/lib/agent/mail/mail-exec`：`running()` 改用 `aossock.connect(ASOCK)`，兩種 sock 都認；後面的 `L.req_stream` 本來就認 pointer file。
- `proto9/spec/agent/mail/main/main.md`：「Delivery」兩條改寫，寫明 door/.sock 可以是 pointer file、什麼情況走 spool。
- `proto9/test/mail/pointer.sh`、`pointer-fake.py`、`README.md`（mail 兩組測試的說明從 test/README.md 搬來，那頁已逼近 12 KB）：新測試 `mail-pointer`，不起 kernel，用假的 pointer-file 聽者：put_to 直送、死埠、token 不回 ok、一般檔各一組；mail-exec 直送、死埠各一組。

## 沒做的、要他決定的

- token 被拒（125）在 mailput 當成「連不上」走 spool，照對方的建議；若要改回報 125，要他說。
- Windows 寄件人顯示全路徑 `C:\…`（mail_notify 只縮 `/` 開頭的根）：規格說可一起改，這條沒做。
- 要等換版（窗口重裝 home）後，aos-comp-wsl 的 `win-fsm/test.py` `mail_wsl` 那組才驗得到真的 Windows agent；這條沒碰 luna。
