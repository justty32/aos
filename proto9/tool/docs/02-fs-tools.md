read_file、list_dir、write_file 三支的範圍、防卡住與錯誤代號；從 tool/README 拆出來，內容逐字。

# proto9/tool：讀檔、列夾、寫檔三支

← [proto9/tool](../README.md)

## 讀檔、列夾、寫檔三支（12-10，線 p9-tools-1210）

使用者 12-10 第 359 段答打雜工探路的三題：「1.補。2.不給。3.都不要步數上限。」——補這三支；**不給跑指令的工具、一輪不設步數上限**。

- **寫的範圍**：只准寫在 cwd 底下，和另外給的夾底下（12-24：agent 自己被關起來的，是它清單的 `rw` 裡的夾；掛工具時也可以寫，`agent tools add -- $AOS_HOME/tool/base/write_file /a /b`；單個檔不算）。下面說 cwd 的，別的夾也一樣；走出一個夾、落在另一個可以寫的夾，算數。agent 的工作夾就是它這個 proc 的 cwd（agent・執行中的本體第28條：proto8 的工作夾不搬，用 proc 的 cwd；工具在 proc 的 cwd 跑）。不比字串前綴：從 cwd 開夾的 fd 一段段往下走，每段 `O_NOFOLLOW`，遇到連結自己讀出指向、接回去再走，每一跳都檢查；`..` 退到 cwd 上面、絕對路徑不在 cwd 底下、連結指出去（相對、絕對、連結套連結、最後一段本身是連結）都擋。先空走一遍全過了才真的建夾寫檔，被擋的那次什麼都不留。另外**不寫進 agent 自己的本體夾**（`AOS_AGENT_SELF`）：沒給 `--cwd` 起的 agent，cwd 就是本體夾（kernel 第5條），那裡是它的狀態——這時寫檔一律回 `OwnBody`，叫它要一個工作夾。
- **讀與列的範圍不限**（使用者只限了寫）；只防卡住：碰檔案系統的事最多等 15 秒（FUSE 掛載不回、特殊檔），超過回 `TimedOut`；`read_file` 只開一般檔（fifo、裝置不開，所以不會等寫的人、不會讀 `/dev/zero` 讀不完）。
- **錯誤**（一行 `<工具>: error: <代號> <原因>`、退 1；原因都說下一步怎麼做）：`FileMissing`（指最近一個在的夾叫它 list_dir）、`IsFolder`（讀檔給了夾 → 叫它用 list_dir）、`NotAFolder`（列夾給了檔 → 叫它用 read_file）、`NotText`（前 8192 bytes 有 NUL）、`NotAFile`（fifo 等）、`StartPastEnd`（說檔有幾行）、`NoPermission`、`TimedOut`；寫檔另有 `OutsideCwd`、`LinkOutside`、`LinkLoop`、`OwnBody`、`Exists`（叫它改 `replace` 或 `append`）、`HardLinked`（append 到有別的硬連結的檔；`replace` 是寫新檔再 rename，不改到別處那份）。不是合法 UTF-8 的照印、壞 byte 換 U+FFFD、多一行 `[note]`。
