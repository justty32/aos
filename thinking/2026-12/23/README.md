# proto8 討論紀錄：2026-12-23

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [aos-direction-1223](aos-direction-1223.md) | aos 的方向（他通話口述，Duet 整理）：agent 和使用者包成普通函數、成本能管也能量，再往上是「從一個萬能 agent 長成一棵樹」的開發方式和 aos-C；先做一整套樣板；標「？」的字還沒跟他對。 |
| [direction-1223](direction-1223/README.md) | direction-1223：正規調查他 12-23 通話講的 aos 方向（agent 當函數、成本能管能量、從一個節點長成一棵樹）；fable、astra、argon 三方想完：先做 CSV 小試驗，再整理出樣板，最後做吃文字生程式的 agent 網路；七題等他裁，看「給他看」。 |
| [tree-tidy-1223](tree-tidy-1223/README.md) | tree-tidy-1223：規劃好了怎麼讓整理活樹變簡單：兩支小程式（查誰寫著舊路徑、一行把 proc 真搬到別的 kernel），加樹裡三條固定連結；還沒施工，等他定要不要開工、連結放哪、何時換。 |
| [leftovers-1223](leftovers-1223/README.md) | leftovers-1223：昨天（12-22）留下的：成本兩個小錯修好（錢的 basis 只收 api、型別檢查照規範給每支程式 5 秒），其餘整理成六題，他裁「六題都甲」。 |
| [rulings-1223](rulings-1223/README.md) | rulings-1223：把他 12-23「六題都甲」落實到規範、程式與測試（第 2 題看門狗歸 code-tails-1223）。 |
| [code-tails-1223](code-tails-1223/README.md) | code-tails-1223：程式尾巴收完：看門狗把不知道怎麼結束的 proc 當成掛了重起（他 12-23 裁），aos-top 的 WATCH 欄看得到每個 kernel 的；用 ctl stop 停的不動；cgroup 建議先不做。 |
| [me-hu-1223](me-hu-1223/README.md) | me-hu-1223：正規調查 me 和 hu 能不能合併；fable、astra、argon 三方一致：可以合一半，給人打的只留 me，底下兩套機制留著，先修讀程式找到的錯；五題等他裁，看「給他看」。 |
| [eca-bg-1223](eca-bg-1223/README.md) | ops 今天早上兩段時間叫不到（約 68 分鐘與 6 分鐘），是因為它在「沒有畫面」的那種一輪裡開了背景工作：Claude Code 要等背景工作結束才退出，而 aos 要等它退出才算這一輪結束；10:05 的第二次失敗是誤報，信其實都讀到了。 |
| [review-1223](review-1223/README.md) | review-1223：把 12-23 交的程式重新審一遍（沒看過的人來看）：找到 30 個問題，全修完（三個由別的線修）；最重的是忘了給名字的 `aos-kernel --log`、`aos-boot --log --help` 仍會起 kernel（後者起的是活樹的根），和看門狗寫不了狀態檔時會無限重起。 |
| [tree-tools-1223](tree-tools-1223/README.md) | tree-tools-1223：整理活樹的兩支工具做好了：`aos-refs` 查誰寫著一個 proc 的舊路徑並改掉 llm 行與連結，`aos-mv` 一行把 proc 搬到別的 kernel 或改名；計畫裡沒跑過的 `--staging` 順序跑過了，成立。 |
| [csv-trial-1223](csv-trial-1223/README.md) | CSV 小試驗：把「叫 agent 做事」包成一個普通 Python 函數，用最便宜的模型（luna）跑四份小 CSV，看得到成功率、錯在哪幾列、花多少，改一處再跑就有前後對照；已經能自己跑。 |
| [blueprint-trial-1223](blueprint-trial-1223/README.md) | blueprint-trial-1223：用藍圖在暫存樹建一隊臨時節點、讓最便宜的真模型（luna）做一件真的小任務、再拆掉，整條走得通：7 次呼叫、23 秒做完，四句引文都是原文，拆得乾淨。 |
| [eca-bg-fix-1223](eca-bg-fix-1223/README.md) | 把他對 eca-bg-1223 的「三題都甲」做進程式與規範：先墊一層（看得到只剩背景工作、提醒、系統提示）、畫面忙時不算那 30 秒，再做「講完就交答案、插話留著、背景照跑」。 |
| [fixed-addr-1223](fixed-addr-1223/README.md) | fixed-addr-1223：正規調查「用固定的掛載或軟連結給東西一個固定位址」有沒有搞頭；三方一致：有，但只到很多人都要找的那幾樣服務，用連結就夠，不用掛載；五題等他裁，看「給他看」。 |
| [tree-links-1223](tree-links-1223/README.md) | tree-links-1223：樹裡三條固定連結（`kernel/srv/{eca-kernel,api-proxy,api-local}`）的工具、測試、規範與照做清單都做好了，以後搬這幾個服務只改連結；活樹還沒動，由窗口照清單做。 |
| [watch-agents-1223](watch-agents-1223/README.md) | watch-agents-1223：看門狗可以只寄信、不重起了（政策檔寫 `"restart": "never"`），給 ops、comp-wsl、alt 這種幹活的 agent 用；政策檔草稿好了，等下次換版後由 alt 放上去。 |
| [srv-self-1223](srv-self-1223/README.md) | srv-self-1223：服務起來時自己掛門牌（`kernel/srv/<角色>`）、停了收走，由它的 kernel 代辦，kill -9 也收得掉；做完了，活樹等換版後照 runbook 給三個角色。 |
| [me-fix-1223](me-fix-1223/README.md) | me-fix-1223：me 和 hu 查出來的七個錯都重現過、都修好了；最要緊的是 me answer、me drop 沒送到卻說成功。合不合併沒動，等他裁。 |
| [me-merge-1223](me-merge-1223/README.md) | me-merge-1223：hu 併進 me 做完了，只打 me 一個指令，hu 已拿掉；加了 me mode，擱在佇列外的當面問會補進來並報數。換版後生效。 |
| [unfix-1223](unfix-1223/README.md) | unfix-1223：正規調查「為什麼每次都訂死」：三方一致，aos 給機制和一個能用的預設，怎麼選留給用的人；問他之前先分四類，能不訂死的不問；沒有非他裁不可的題，一題可勾可不勾，看「給他看」。 |
| [alt-backup-1223](alt-backup-1223/README.md) | alt-backup-1223：alt 的備援 `alt-backup` 準備好了：平時睡著幾乎不用 CPU，看門狗講 alt 的信改寄給它；它先看、告訴他、請 ops 與 comp-wsl 先等，alt 當掉才起一次。活樹還沒動，照 runbook 做。 |
| [unfix-do-1223](unfix-do-1223/README.md) | unfix-do-1223：「不要訂死」的前兩步做完：問他之前先分四類寫進做事的規矩，上限規範改成「現在的做法是預設，kernel 可以另選」；只改字，程式沒動。 |
| [aos-c-1223](aos-c-1223/README.md) | aos-c-1223：正規規劃 aos-C（文字經轉換器變成 aos 能跑的東西）：固定五個介面，從一隻 agent 做本 repo 的一件真事開始，第二步就做「文字變 aos 樹、樹變回文字」，量得出需要才長成多 agent；三方一致，沒有要他裁的設計題，開工等他點頭。 |
| [unfix-tail-1223](unfix-tail-1223/README.md) | unfix-tail-1223：「不要訂死」留下的四處字收掉了：新名字他看得到的才問、llm kernel 的先來先送改稱預設、成本型別不用說好壞方向、attention 的順序改稱預設；只改字，程式沒動。 |
| [aos-mv-flaky-1223](aos-mv-flaky-1223/README.md) | aos-mv-flaky-1223：aos-mv 的測試不再搶快，修好後連跑 8 次全過；一直有信、等不到空檔的 agent 不用新功能，先 `agent ctl pause` 再搬就行，aos-mv 被拒絕時會這樣說。 |
| [aos-c1-1223](aos-c1-1223/README.md) | aos-C 第 1 步：讓一隻便宜的 agent 在暫存夾裡做本 repo 的一件真事，旁邊放「小程式加人選切點」當對照；施工中，先交兩條線共用的紀錄格式。 |
| [compare-noq-1223](compare-noq-1223/README.md) | compare-noq-1223：不先變成數字也能比；一不一樣、合不合規範、型別自己的先後現在就行，「哪個比較好」只差多一種問法（五個字，含「各有輸贏」「看不出來」），上限表還只吃數字；三方一致，沒有要他裁的，做不做第一步等他點頭。 |
| [csv-decider-1223](csv-decider-1223/README.md) | CSV 小試驗第二版：「哪一版算贏、還能不能跑、結果能不能用」交給一支可以換掉的判斷程式，採用改動要花「信任額度」，不夠就用勾選問你；換一支判斷程式，同樣的紀錄就有不同結果。 |
| [tree-text-1223](tree-text-1223/README.md) | tree-text-1223：正規調查怎麼把活樹變成文字、連每個節點是做什麼的都寫出來：先做一頁不用模型的，看不出用途的節點才花錢往下看；這個過程自己也是一段文字，算得出成本，被擋下來也有寫好的下一步；三方一致，沒有要他裁的設計題，做不做第一步等他點頭。 |
| [aos-c2-1223](aos-c2-1223/README.md) | aos-c2-1223：aos-C 第 2 步「文字變成 aos 樹、樹再變回文字」；程式做好了，luna 第一次真跑就把四行白話變成對的樹、讀回來重建也同一個樣子；多跑幾次的數字還在收。 |
| [navbot-wf-1223](navbot-wf-1223/README.md) | navbot-wf-1223：`~/repo/navbot` 有了自己的工作規矩（AGENTS.md 加 wf/ 七頁和一個 compact 後重讀的 hook），兩個 clone 裡沒放任何東西。 |
| [ns-eca-1223](ns-eca-1223/README.md) | eca 關進 namespace 跑得起來，不用改程式：navbot 用的清單、六項逐一試過的結果、還開著的洞、套用與退回步驟、三處建議的小改。 |
| [eca-attach-ns-1223](eca-attach-ns-1223/README.md) | 關進盒子的 eca 怎麼用 `aos call … eca open -a` 接上：對到一個固定檔 `P/.sock`，畫面從它轉過來；三方一致，有施工計畫，一題要他裁（做好之前今天先不先直接接）。 |
| [me-tail-1223](me-tail-1223/README.md) | me-tail-1223：冷讀 B 留下的四個 me／attention 小錯修好了：號碼重來時舊答案不再送給新問題、網頁說出沒排進隊伍的當面問、對方不在或搬走時說得出還能怎麼辦。 |
| [srv-tail-1223](srv-tail-1223/README.md) | srv-tail-1223：門牌與搬家那批小修（冷讀 C 的 F2、F3、F4、F6、F7、F8）都收完了：六條修了程式或規範，沒動成本與上限；換版後生效，全套還沒跑。 |
| [small-model-merge-1223](small-model-merge-1223/README.md) | small-model-merge-1223：Duet 的八份小模型補丁全併進 main 了，一份一個 commit；沒有一份動到現有的成本、上限、帳本；真的 1.5B 小模型這邊沒試。 |
| [eca-attach-build-1223](eca-attach-build-1223/README.md) | `aos call P eca open -a` 對每隻 eca 都接得上，關進盒子的也行：畫面經那隻自己的 `.sock` 轉接（甲段 7c68e7615，乙段同本檔一起交）。 |
| [fixed-addr-do-1223](fixed-addr-do-1223/README.md) | fixed-addr-do-1223：固定位址裁定的兩題做完了——兩棵暫存樹同名門牌各叫到自己的、拿掉一塊不會跑去另一棵（題 4 甲），`~/aos/mnt` 多一個 `@srv` 小夾（題 5 甲）；換版重掛後才看得到。 |
| [eca-spawn-expand-1223](eca-spawn-expand-1223/README.md) | eca-spawn-expand-1223：systemd-run 起 eca CLI 和 mem/cpu 限制的 scope 時，systemd 254 起加 --expand-environment=no，參數裡的 $ 原樣傳；eca-stat 在家機不再不過。 |
| [grow-prog-1223](grow-prog-1223/README.md) | grow-prog-1223：try.txt 編出來是一個現成格式的 agent source 夾，main() 沒變成程式，變成程式的是 let_user_decise_name 和 any_agent（他裁：挑一隻合適的）；附第一版 compiler.txt；compiler 還有四題要問他、另兩題等他定，都不擋第一步。 |
