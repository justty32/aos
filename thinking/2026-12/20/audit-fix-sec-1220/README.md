audit-fix-sec-1220：修 alt-audit-1220 的安全項；已做 24（eca 護欄 $TMPDIR 沒設、連結）、25（usage.jsonl 遮被拒呼叫）、2（ns 箱子不能靠連結或改清單放寬自己）、3 與 1（hidden 自帶 pid namespace、setsid 殺得掉、規範直說只有 hidden＋net off 才算關住、ro 蓋 session bus）、18（blueprint 不經連結寫到 --src 外）、10（peer 不跟 hub 來的連結）、11 的 HTTP 半（webchat 查 Host、連線上限與逾時）；29 的預設模式與「unsure 照放」待他裁。

# audit-fix-sec-1220

窗口派的線：照 `thinking/2026-12/20/alt-audit-1220/top.md` 修安全項，順序 24、29、25、2、3、1、10、18、11。

## 做了

- **24 eca 護欄**（`lib/agent/eca/guard/ecaguard.py`）：`$TMPDIR` 沒設時照 bash 當空字串，其餘當一般路徑判（`rm -rf $TMPDIR/*` 就是 `rm -rf /*`，擋）；`..` 一律折；文字上在暫存夾底下、實際經連結落到暫存夾外的目標照實際位置判。測試 `proto9/test/eca/guard.sh`。

- **25 eca 帳本**（`lib/agent/eca/ecallmusage.py`、`spec/agent/eca/ledger.md:17`）：被拒呼叫的 `tool_input` 走 steps 記錄同一套 `ecastepsmask.bound`＋`mask`，檔新建 0600；規範「原樣」是漏的來源，規範跟著改。測試 `proto9/test/eca/usage-mask.sh`。整份 4096 的上限（在 hook 程式裡）沒搬。

- **2 ns 自己放寬**（`lib/proc/kernel/kernfd.py`、`lib/proc/ns/kernns.py`、`kernnsplace.py`、`spec/proc/ns/kernel.md`）：列的路徑或 cwd 經過它可寫處底下的連結、或 --ns 清單檔在它可寫處底下，就拒絕 start。測試 `proto9/test/ns/widen.sh`（修前 3 不過）。N4（hide 的上一層被改名）沒做：分「被搬走」與「本來就沒有」要存 dev/inode。

- **3、1 ns 的 /proc、殺不乾淨、界線**（`lib/proc/ns/nsbwrap.py`、`ns-run`、`spec/proc/ns/main-detail.md`、`impl.md`）：hidden 一律 pid namespace；沒 pid namespace 時按箱子的 mount namespace 收掉 setsid 的子行程；規範直說只有 `rest:"hidden"`＋`net:"off"` 算關住；`ro` 蓋掉 session bus 與 systemd 的 sock。測試 `proto9/test/ns/proc.sh`（修前 7 全不過）。abstract socket 只在規範寫明。

- **18 blueprint**（`tool/blueprint/aos_blueprint_src.py`）：底稿裡指到外面的資料夾連結複製成真夾，build 只改暫存複本。測試 `proto9/test/base/blueprint-link.sh`（修前 2 不過）。

- **10 peer**（`tool/peer/peergit.py`、`peerfile.py`、`peerunload.py`）：git 一律 `core.symlinks=false`、同步前刪掉副本裡的連結、暫存檔 `O_EXCL|O_NOFOLLOW`、mail 夾路上有連結就不讀。測試 `proto9/test/base/peer-link.sh`（修前 5 全不過）。

- **11 webchat HTTP**（`lib/webchat/wcpage.py`）：Host 不是 `127.0.0.1:<port>`／`localhost:<port>` 就 403、同時 32 條、卡 60 秒斷、負長度 400。測試 `proto9/test/base/webchat-http.sh`（修前 5 不過）。

## 沒做、要他裁

- **29 預設模式**：照前例（57a443255 做護欄時「預設關」，規範「壞了的護欄不擋工作」）該給 eca-claude 出廠就帶只記不擋的 `log`。但來源夾帶不了 `X/eca/guard/mode`（`spec/agent/source.md` 只列幾個來源帶的檔，eca/ 由 ext 自己建），規範加「來源帶 `S/eca/guard/mode`」或安裝時寫，都是新名字或新步驟，沒做；要開就手寫 `X/eca/guard/mode`。
- **unsure 照放**：`guard.md`「Unsure passes」是 57a443255 時「暫定，等董事長定」的那條；audit 建議 block 時改回 `ask`，是方向題，沒動。

## 沒做、留給別線或之後

- **11 其餘**：token 預設沒有（產一個 0600 檔要新檔名，方向題）；開機環境（金鑰）傳給每個 proc，沒有小而有規範依據的改法。
- **N4**（hide 的上一層被改名就失效）、abstract socket 只在規範寫明 `net:"off"`。
- 新測試六支（eca-guard、eca-usage-mask、ns-widen、ns-proc、blueprint-link、peer-link）已登記進 `proto9/test/run`。
