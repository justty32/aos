audit-fix-misc-1220：修 alt-audit 的小項 8、9、13、30、17、31、32、16、28、4、12；還開著的：pycache 剩 aospath 自己那個 .pyc、timer 輸出不設上限、json_get 讀檔不設大小上限（要數字）、compact 與回合同時叫兩個 CLI（要方向）。

# audit-fix-misc-1220

依據：窗口派工（alt-audit-1220 的 top.md 第 8、9、13、30、17、31、32、16、28、4、12 項）。opus 帶隊，sonnet 寫，一區一個 commit。17:00 前後窗口的程序記憶體不夠整個停掉，之後一次只開一個 sonnet。

測試：每區一個 `proto9/test/misc/p-<區>.sh`，由 harness `audit-misc`（`proto9/test/misc/misc.sh`）一起跑。

| 項 | 區 | 做了什麼 | 還留著 |
|---|---|---|---|
| 9 | decl-check | 守時限、只看結束碼、timeout_ms 0＝1000 ms、$ref 先解完、no use 行補時間 | — |
| 13 | llm | 壞的 200 回覆照上游失敗報、記帳本 | kernel 對壞 tools 是略過，不是拒絕 |
| 30、17 | webchat | -t 只收有限正數；送了沒等到答案 3→7 | W 內部仍記 3（別線的檔），出口換 7 |
| 31 | timer | DST、鐘的執行緒不死、rm -- help | 目標輸出整份放記憶體（在 aoscaller.py） |
| 32 | attention | proxied 算開著；壞 standard.json 照出廠標準排 | L4 |
| 28 | pycache | aospath 設 dont_write_bytecode；install-end 用 -I | aospath 自己那一個 .pyc |
| 8 | 文件 | eca kernel 那行補 --dangerously-skip-permissions | — |
| 4 | mail 規範 | 投遞寫成程式做的：放進 door（.sock 或 spool） | decl/main.json 仍查 .exec（decl-agent 的檔，.exec 仍在所以照過） |
| 12 | tooldef、json_get | 規範對齊程式（資料夾讀 tooldef.json、檔案問 tooldef）；json_get／index_view 只讀一般檔 | 讀檔大小上限沒有前例數字 |
| 16 | eca | 停機中不發名額；cli 名字不收結尾換行；eca open 看得到回合與 compact 兩個呼叫 | compact 與回合同時叫兩個 CLI 本身沒擋（方向題） |

Commit：7fd95c5b2（9）、38169a1d2（13）、2c83f3183（30、17）、b7730119b（31）、658bf9af6（32）、ab31066f4（28）、8cc7a0b1b（8）、e19504f13（4）、b5f0cf57d（12），eca（16）是最後一個。proto9/test/run 兩批各全跑一次：2170、2189 過，0 不過。
