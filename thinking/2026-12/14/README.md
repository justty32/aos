# proto8 討論紀錄：2026-12-14

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [公司WSL重裝只起root-1214](../../../wf/ws/cmain/03-1214實況.md) | 早（公司 WSL，aos 體系外的 Claude Code 對話）：~/aos9 整個刪掉重裝（12-11 那兩版與舊 run/main 一起刪），只起 root（conf/root.env），沒照 cmain、calt 的頁搭；~/aos9/mnt/agents 掛 root 的樹；原話第 623～629 段 |
| [aos9-up不起main-1214](../../../proto9/install/aos9-up) | 他選「改 aos9-up 直接不起 main」（第 629 段，沒照建議）：只照 conf/<名>.env 起，沒有就不起（7394b13）；家機換版前要補 conf/main.env |
| [AOS9_CWD預設-1214](../../../proto9/install/README.md) | AOS9_CWD 不給＝執行 aos9-up 時的夾，. 與 .. 開頭照那個夾轉成絕對路徑，不合就在起任何 kernel 前退 2（第 630 段，9016877）；foo/bar 照舊拒收是派工的對話定的 |
| [aos9-down整段路徑比對-1214](../../../proto9/install/aos9-down) | aos9-down 列留下的行程改成整段路徑比對，run/k1 不再比中 run/k10（第 633 段，a2bbcef） |
| [kernel-exec-name-1214](../../../proto9/spec/aos/kernel/03-exec-name.md) | kernel exec --name：給的名字就是 proc id，不合或撞名就失敗、什麼都不起；kernel 第35條、0.8.0（第 631、632 段，2324bf9）；字元規則與撞名不加編號是派工的對話定的，他沒逐條裁 |
| [wca真頁面三件-1214](../../../wf/ws/eca-aos/p9-wca-1210/05-實作.md) | wca 真頁面三件他做完（刪 12-11 測試對話、重貼 Tampermonkey 0.3.4、W 從新 ~/aos9 起、log 有 up in this tab）；用法他定：平常 Windows Chrome 的 #aos 分頁，WSL 無頭有需要時用；送了一句試過、結果沒細說；AxiosError 400 沒查（第 634～640 段，f5740b1） |
| [換版到f5740b1-1214](../../../wf/ws/cmain/03-1214實況.md#換版與退路) | 09:18 他用 aos9-switch all --go 換到 f5740b1（home-backup 是 7394b13），今天四個程式改動都進 ~/aos9，W 回來 idle；原話第 640、641 段 |
| [kernel-exec-env-mv-1214](../../../proto9/spec/aos/kernel/04-exec-env.md) | kernel exec --env（跟著 proc，start／wake／再起都帶，值不進 log、名冊 0600）與 kernel rename（只改停著、睡著的，add 進來的只改連結，做到一半 kernel 死了再起時補完或退回）；kernel 第36、37條、0.9.0（第 644～647 段）；--env 是他給的字，呼叫名 rename 是他 13:2x 定的（第 650 段，kernel 0.10.0），拒絕條件與邊緣處理是窗口擬、審查補的，他沒逐條裁 |
| [換版自己卸掛p9ft-1214](../../../proto9/install/aos9-switch-p9ft) | 他說「讓換版工具自己處理掛載」（第 651、652 段）：aos9-switch 的 restart／back／all 不再因 p9ft 掛載拒絕 --go，換版腳本在 aos9-down 前用同一夾的 p9ft.sh 卸、kernel 起回來後照原選項掛回；卸不掉什麼都不停、退 1，掛不回去印指令、退 1，沒起回來就印指令讓人貼；有殼站在掛載點裡照 p9ft 原本的 lazy 卸、不擋（跟窗口挖的「busy 就停」不同），這條與各邊緣處理是窗口與派出去的線擬的，他沒逐條裁 |
| [小而扁平的公司-發想-1214](小而扁平的公司-發想-1214.md) | 發想：公司小而扁平、員工萬能、一個 Claude Code session 就是好員工（第 668 段）；成本搬到任務書、session 一斷手上的一起沒、跟 12-12～13 的話相衝十條；要問他六題 |
| [claude原生skill與memory接手wf-發想-1214](claude原生skill與memory接手wf-發想-1214.md) | 發想：Claude Code 原生 skill／memory 怎麼用在 aos、wf/ 能縮多少（第 668 段）；原生接得住派發與載入，必讀的不能放 skill，非 Claude 的 agent 吃不到，自動記憶跟帳號走；最小試法是 CLAUDE.md import 加兩個薄殼 skill |
| [wf-tidy-1214](wf-tidy-1214/README.md) | wf/ 重構拆檔＋tidy 一輪（第 667 段）：活文件超過 8 KB 的 20→4、壞連結 12→0、刪 2 檔；拿不準與要使用者定的在 04 |
| [開場必讀瘦身-計畫-1214](開場必讀瘦身-計畫-1214.md) | 量開場必讀（頂層約 2.1 萬字元、壓縮後 hook 印約 2 萬超過上限）並擬瘦身：AGENTS.md 9,601→4,341、user.md 7,174→3,511；只擬、等他點頭 |
| [p9-sleep-1214](p9-sleep-1214/README.md) | 特殊 sleep（第 665、669 段）：30 秒內照睡、30～600 秒可被叫醒、超過不睡改用 timer；遮 PATH、hook、提示三層；計畫審過（十條必修），還沒施工 |
| [p9ft-1214](p9ft-1214/README.md) | p9ft 單一 --view 時不要頂層夾、途中加的 view 叫 @-名字（第 670、671 段；--notop 作廢）；第二輪計畫審過，補丁等換完版才套 |
| [aos9-hire-rm-1214](aos9-hire-rm-1214/README.md) | 刪 aos9-hire、aos9-space 不連進 bin（第 673、674 段）：補丁做好沒落地，還差 test-status.sh、test-switch.sh、一條連結；之後盤點 home/bin 14 支 |
| [原話瘦身-1214](原話瘦身-1214.md) | 原話兩輪瘦身（第 682、691 段）：第一輪 467 段刪 198 段，第二輪更嚴再刪 104 段，現在 174 段、段號不重編；兩輪的刪除清單、各段理由與準則；空掉的四份分件刪檔，quotes check 允許空號，最新那段不能刪（號碼會被重用） |
| [原話分兩種-計畫-1214](原話分兩種-計畫-1214/README.md) | 原話分兩種：逐字只收深聊（一題判準），決策／指令改成窗口收工時寫一則本階段總結（proto9/spec/aos-濃縮版原話/，一百字內，照時間排）；計畫、opus 審查後改、他改成「本階段總結」的原話；已施工：回填十則、85 段純決策從逐字檔拿掉（180→95 段、15→12 份，清單在 06）、今晚的句子歸位（第 698 段）；quotes-put 程式沒改 |
