# proto8 討論紀錄：2026-12-24

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [relay-patches-1224](relay-patches-1224/README.md) | relay-patches-1224：Duet 冷審 `eca open -a` 轉接的四份補丁都收進 main 了；按 Ctrl-] 平常不會變慢；打 `/exit` 離開，關進盒子和沒關的 eca 都乾淨。 |
| [req-tty-filter-1224](req-tty-filter-1224/README.md) | req-tty-filter-1224：關進盒子的 agent 回覆請求，印到終端機時控制字元換成 `?`，不能再動到人的終端機；接管道照舊原樣。經上層 kernel 轉（`kernel procs <id>`，幾層都算）的也擋了。 |
| [open-yield-1224](open-yield-1224/README.md) | open-yield-1224：正規調查「人一開畫面 agent 就讓位」：做得到，試做過，約 1 秒讓出畫面、沒做完的事不丟；三方一致，沒有設計上的題要他裁，只等他說可以開工。 |
| [open-yield-build-1224](open-yield-build-1224/README.md) | open-yield-build-1224：人在終端機開畫面（`aos call X eca open -a`）時，忙著的 Claude agent 約 1 秒讓位、那一輪留著、離開畫面後自己接著做；蓋好、真的 haiku 試過，還沒裝進活樹。 |
| [ns-updoor-1224](ns-updoor-1224/README.md) | ns-updoor-1224：關進盒子的 agent 碰不碰得到起它的 kernel，現在只看 ns 清單，沒有另外的規矩；清單寫上那個 agent 的收件口，它就能寄信上去。 |
| [hardrules-1224](hardrules-1224/README.md) | hardrules-1224：正規調查「還有沒有這種寫死的規矩」：有，74 條：15 條該拿掉、24 條改成能換的預設、20 條留著、2 條要他裁、13 條跟成本上限有關先放著；程式還沒動。 |
| [hr5-self-fork-1224](hr5-self-fork-1224/README.md) | hr5-self-fork-1224：agent 工作到一半可以自己複製自己了（`aos-fork … --finished`），孩子的對話停在最後一輪做完的地方；帶著 kernel 的 agent 也能把孩子放在自己底下。 |
| [policy-eio-1224](policy-eio-1224/README.md) | policy-eio-1224：今天 WSL 掛三次是兩種故障：12:05 是 Windows 桌面掛掉、讀不到 C 槽；13:43 和 14:05 是 WSL 自己的 Linux 硬碟檔案系統出錯，當時我們的測試正在大量建檔。硬碟還帶著錯誤記錄在用，建議先停測試、備份、修復。 |
| [hr-srv-names-1224](hr-srv-names-1224/README.md) | hr-srv-names-1224：服務叫什麼名字都收；子樹可以有自己的同名服務，底下的人先找到最近的那個；現在樹上的三個服務與寫著它們的 llm 行都不變。 |
| [fixes-1224b](fixes-1224b/README.md) | fixes-1224b：四個小毛病修好：從外面複製關進盒子的 agent 不再跟著連結讀到盒子外；暫存樹不再帶到 Claude 的變數；`eca watch` 能用了；放在自己底下的孩子跟著本尊有 log。 |
| [hr6-blueprint-ns-1224](hr6-blueprint-ns-1224/README.md) | hr6-blueprint-ns-1224：藍圖寫得出「關進盒子」和「留 log」的 proc 了，建、重跑、拿掉都認得；停著的可以選擇叫起來或跳過，`llm-setup` 可以故意起第二隻、也可以換來源；`args` 還沒做，等第 4 條線。 |
| [hr1-ns-list-1224](hr1-ns-list-1224/README.md) | hr1-ns-list-1224：盒子給什麼、不給什麼，現在照清單：只限記憶體、CPU 的清單不關任何東西；藏一個夾可以露裡面一個；裝置、`/tmp` 底下、唯讀的工作夾照寫的給；eca 的 CLI 也真的在上限裡。 |
| [hr7-eca-line-1224](hr7-eca-line-1224/README.md) | hr7（B5 B6 B7 B15）：eca 的 llm 行可以帶 env 與你自己的設定檔，guard 的 block 裝不上就不起，單條規則可關，安靜多久與離開鍵可改。 |
| [srv-simple-1224](srv-simple-1224/README.md) | srv-simple-1224：固定位置改成一個設定檔 `kernel/links.json` 配一支小腳本 `aos-link`；kernel 裡管門牌的那一整套拿掉。 |
| [hr3-user-door-1224](hr3-user-door-1224/README.md) | hr3-user-door-1224：問使用者的 agent 只拿到一扇「只能問」的門，不能替他回答；哪個 proc 是使用者節點、那裡誰在回話，由 kernel 的設定檔說。 |
| [hr8-small-agent-1224](hr8-small-agent-1224/README.md) | hr8-small-agent-1224：關進盒子的 eca 開機後會自己醒了；看門狗、排隊的訊息、log、信箱、目標檢查等幾條寫死的規矩改成可以設。 |
| [hr9-mail-lang-1224](hr9-mail-lang-1224/README.md) | hr9-mail-lang-1224：已經結束的幫手寄的信，執事也會請翻譯員翻了；標準檔要一個不認得的語言會被擋下並說認得哪些，語言可以自己加；測試寫好了，還沒跑。 |
| [hr10-llm-peer-1224](hr10-llm-peer-1224/README.md) | hr10-llm-peer-1224：港口只公布登記在它設定檔 `expose` 裡的 agent，不再檢索整棵樹，llm kernel 可以不重起就重讀模型名單；第 10 列其他幾條今天沒人撞到，照任務書只記不做；測試寫好、還沒跑。 |
| [hr4-proc-set-1224](hr4-proc-set-1224/README.md) | hr4-proc-set-1224：停著的 proc 可以改設定再起（`kernel set`），歷史照舊；proc 可以帶參數、選開機時起不起、停的時候等多久，拿下清單時夾子可以留著；測試寫好、還沒跑。 |
| [hr12-small-holes-1224](hr12-small-holes-1224/README.md) | 關在盒子裡的程式不能再冒名擋住別隻 proc 改名，一個寄件人也塞不滿別人的信箱；只寫沒跑，測試交給 Duet。 |
| [hr2-box-tools-1224](hr2-box-tools-1224/README.md) | hr2-box-tools-1224：關進盒子的 agent，它的 shell 和 write_file 現在照清單做：清單給的夾讀得到、寫得到；sock 和網路清單點名才給；測試寫好了，還沒跑。 |
| [hr11-cwd-leak-1224](hr11-cwd-leak-1224/README.md) | 工作夾是起它的 kernel 或包著它時，關起來的 proc 碰不到 kernel 本身；不擋起動、不警告；信的寄件人不能帶換行和控制字元；共享記憶體預設不通（都還沒跑過測試）。 |
| [watch-simple-1224](watch-simple-1224/README.md) | watch-simple-1224：看門狗簡化的三個方案，等他選；推薦乙：「掛了再起」改成 kernel 裡每隻 proc 自己的一個設定，外面只剩一支小腳本問一聲、寄信（只讀程式寫的，沒跑、沒建任何東西）。 |
| [lua-base-1224](lua-base-1224/README.md) | lua-base-1224：把 aos 最底層從「路徑加檔案操作」換成 Lua 或 Python 的調查；結論是先做「一份介面描述、兩種後台」，不必先換語言。 |
| [watch-simple-build-1224](watch-simple-build-1224/README.md) | watch-simple-build-1224：「掛了再起」變成 kernel 裡每隻 proc 自己的設定 `--end-behavior`，外面只剩 `aos-ping` 問一聲、寄信；舊看門狗還在，換版時照這份搬；只寫沒跑，測試交給 Duet。 |
| [pathlen-1224](pathlen-1224/README.md) | pathlen-1224：路徑太長會怎樣、怎麼避開；結論是要做的很少：位址照用完整路徑，先把 aos 自己訂的 256 字上限放寬到 4096，再把會讓人認錯人的縮寫改好（只讀程式，沒跑、沒改任何程式）。 |
| [journeys-1224](journeys-1224/README.md) | journeys-1224：開發 Go 程式的四種歷程、信任、先糊泥再雕、臨時發明的資源、把使用者也看成大樓；結論照他 16:10 的規矩重新回爐：資源就是「一個名字，加上底下放什麼都行」，其餘都只是可以換掉的預設（只有文件，什麼都沒跑）。 |
| [resource-plan-1224](resource-plan-1224/README.md) | resource-plan-1224：成本、資源、影響的調查（只有文件，沒跑過任何東西）；結論是四欄分開記、不合成一個分數，他的注意力只約束 agent、不換成錢，先做「只顯示的對帳單」。 |
