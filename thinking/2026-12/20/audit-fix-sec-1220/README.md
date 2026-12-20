audit-fix-sec-1220：修 alt-audit-1220 的安全項；已做 24（eca 護欄 $TMPDIR 沒設、連結），其餘進行中，29 的預設模式與「unsure 照放」待他裁。

# audit-fix-sec-1220

窗口派的線：照 `thinking/2026-12/20/alt-audit-1220/top.md` 修安全項，順序 24、29、25、2、3、1、10、18、11。

## 做了

- **24 eca 護欄**（`lib/agent/eca/guard/ecaguard.py`）：`$TMPDIR` 沒設時照 bash 當空字串，其餘當一般路徑判（`rm -rf $TMPDIR/*` 就是 `rm -rf /*`，擋）；`..` 一律折；文字上在暫存夾底下、實際經連結落到暫存夾外的目標照實際位置判。測試 `proto9/test/eca/guard.sh`。

## 沒做、要他裁

- **29 預設模式**：照前例（57a443255 做護欄時「預設關」，規範「壞了的護欄不擋工作」）該給 eca-claude 出廠就帶只記不擋的 `log`。但來源夾帶不了 `X/eca/guard/mode`（`spec/agent/source.md` 只列幾個來源帶的檔，eca/ 由 ext 自己建），要嘛規範加一條「來源帶 `S/eca/guard/mode`」，要嘛安裝時寫：都是新名字或新步驟，沒做。
- **unsure 照放**：`guard.md`「Unsure passes」是 57a443255 時「暫定，等董事長定」的那條；audit 建議 block 時改回 `ask`，是方向題，沒動。
