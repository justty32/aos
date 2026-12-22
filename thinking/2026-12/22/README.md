# proto8 討論紀錄：2026-12-22

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [newcomer-s1-1222](newcomer-s1-1222/README.md) | 新人第 1 站重跑新根 README（釘 `5770aa8e0`、一隻 haiku）：半過——講出規範與一套基礎實作，沒把「概念」當一樣組成講出來；看到中文連結但沒點。 |
| [user-md-trim-1222](user-md-trim-1222/README.md) | user-md-trim-1222：把 wf/workflows/common/user.md 從 8181 位元組精簡到 7757（人看的文件上限 8192），規矩與帶規矩的原話一條不少，並照他 12-22「拿掉吧」改寫回報標題那條。 |
| [readme-fix-1222](readme-fix-1222/README.md) | 根 README 依新人第 1 站的發現改兩處（開頭直說三樣、概念先給英文連結），新人重跑全過。 |
| [eca-sleep-1222](eca-sleep-1222/README.md) | 線 eca-sleep-1222 的入口：查了 eca-sleep 剩下的事，結論是補連結不是小修、要使用者先選，這裡列選項，程式沒改。 |
| [spec-zh-fill-1222](spec-zh-fill-1222/README.md) | 補齊中文規範頁：spec-zh 的行內程式碼檢查改用 CommonMark 反引號配對，26 頁全產好、頂層 readme 手寫補上，210 頁全部現行；還沒做的工具問題三件列在裡面。 |
| [reinstall-tidy-1222](reinstall-tidy-1222/README.md) | 線 reinstall-tidy-1222：對過兩台安裝與公司活樹（唯讀），「等換版」的程式兩台都裝了、公司該看的都過；進度刪五條（含 audit-tails：他 12-22 裁 abstract socket 選 A）、縮六條，剩的只有窗口的幾個活樹動作。 |
| [install-en-1222](install-en-1222/README.md) | 安裝說明（proto9/install 的入口與 docs/01～03）改成英文首頁、中文移到 `*.zh-TW.md`，英文新人照著 README 點得到完整安裝步驟。 |
| [spec-zh-tool-1222](spec-zh-tool-1222/README.md) | 線 spec-zh-tool-1222 的入口：修了 spec-zh 與規範檢查器的三個工具問題，check 與 gen 一致、sol 的用量照實記、行內程式碼的判斷只剩一份。 |
| [pointer-sock-1222](pointer-sock-1222/README.md) | pointer-sock-1222：mail 認得 pointer file 的 `.sock`（Windows agent 用的）——mailput 與 mail-exec 直接經 TCP 把信交給對方，不再當「沒在跑」放進 spool；新測試 mail-pointer。 |
| [title-word-rm-1222](title-word-rm-1222/README.md) | 信的標題不再靠開頭詞（DONE:、BLOCKED:、NEEDS-USER:、REQUEST、PROGRESS、FAILED:），程式不讀、文件不要求，attention 改用 `re` 與寄件人分收據。 |
| [newcomer-r5-1222](newcomer-r5-1222/README.md) | 新人測試第五輪（釘 `7fb851902`、全程 haiku）：1～9 站與題甲～戊全過，第 1 站頭一次過；新加的第 10 站「自己寫 src」兩隻都說合，實際一隻不合，兩隻都沒找到 `iface` 的 decl（K23、K24）。 |
| [resource-framework-1222](resource-framework-1222/README.md) | resource-framework-1222：把 12-21 的資源框架接上他 12-21 晚的話，三方收斂成一份設計（成本型別寫成 spec、帶六種運算、錢和時間當匯合點）與五步實作計畫，留三題給他裁，裁前不實作。 |
| [install-en2-1222](install-en2-1222/README.md) | 安裝說明剩的兩頁（proto9/install/docs/04、05）改成英文首頁、中文移到 `*.zh-TW.md`，入口與 01 拿掉「(in Chinese)」。 |
| [fulltest-1222](fulltest-1222/README.md) | 換版前全套測試（B＝5770aa8e0、H＝2c9303dfd）：H 沒有 B 沒有的失敗，剩下的全是 fit 的 2000 ms 逾時雜訊，可以換版。 |
| [user-to-win-1222](user-to-win-1222/README.md) | user-to-win-1222：調查 user 這條線（user、執事、翻譯員、注意力、aos-me）搬到 Windows 要多少事。結論：同一台電腦上搬過去不會更穩，反而多一層依賴；建議只把「他看的那一面」做成 Windows 瀏覽器開的網頁，user 線留在 WSL。留三題給他裁，沒有實作，兩邊活樹都沒動。 |
| [ns-env-1222](ns-env-1222/README.md) | 沙盒清單沒寫 `env` 時，不再把 kernel 整份環境（含金鑰）帶進箱子，只給一小份預設：登入常見的幾個加 aos 自己的 `AOS_*`。 |
| [cost-step1-1222](cost-step1-1222/README.md) | cost-step1-1222：資源框架第 1 步做完：新規範 proto9/spec/cost/（成本型別約定、評估與宣稱、錢、時間、每小時費率）、小 lib proto9/lib/base/aos_stat.py、測試 test/misc/p-cost.sh；現有行為一行沒動。 |
| [resource-futures-1222](resource-futures-1222/README.md) | resource-futures-1222：資源框架暢想未來，四題各一輪（你的注意力與理解、agent 會不會失敗與評分、多帳號多供應商本地模型的成本、agent 寫 C 的影響），fable、astra 各寫各回、argon 短審；八題他 12-22 全選推薦，不做計畫。 |
| [agent-ops-1222](agent-ops-1222/README.md) | agent-ops-1222：agent 總覽（top）、看門狗、agent 複製（fork）三件一起調查，三方收斂成一份設計（三個各自獨立的一次性指令，kernel 只多幾個事實與旗標）與八步實作計畫，他 12-22 裁了三題（先寄窗口、只顧服務、名字照推薦）；當天交了 top、看門狗、fork 的 fsm 部分（eca 的 7b 在做），上線步驟在 work/live-steps.md。 |
| [user-web-1222](user-web-1222/README.md) | user-web-1222：做好 meweb：在 user 底下跑的小網頁 proc，aos-me 能做的事（看待答的題、回答、晚點、不問了、離開、回來、離開時間）在 Windows 瀏覽器開 http://127.0.0.1:7311/ 就能做，寫的是同一份狀態；attention 加 answer --once，舊頁面不會悄悄蓋掉已答的題。scratch 驗過，活樹沒動，上線步驟留給窗口。 |
| [peer-wake-1222](peer-wake-1222/README.md) | 港口的模型在暫存樹真的醒了四次、都做對了；活樹沒醒過是因為 12-17 後沒有定時的船載過信（手動 sync 不叫模型），不是額度或殼擋住。peer-setup 加 --eca-kernel、重跑沿用，活樹一趟的步驟留給窗口。 |
| [cost-step2-1222](cost-step2-1222/README.md) | cost-step2-1222：資源框架第 2 步：LLM token 的成本型別 `llm.tokens/v1`、價格輸入格式 `llm.price/v1`、llm kernel 的新字 `llm readings <format>` 與帳列投影 llmkstat；現有回覆、帳、退出碼不變。 |
| [newcomer-r6-1222](newcomer-r6-1222/README.md) | 新人第 10 站複查（釘活樹裝的 `6a1836288`、haiku 兩隻）：兩隻都從手冊找到 `spec/agent/decl/source.json`、都寫了 `agent/meta.json`，decl 8／8 合，跟新人自己的判斷一致；K23、K24 消了，沒有新卡點。 |
| [rf-talk-1222](rf-talk-1222/README.md) | rf-talk-1222：和他聊資源框架往上的一層：概念與型別、比不了往上交、風險、函數、變數、引用，下午談完同時、收拾、出錯、流程、新定義；只記裁定與提案，沒有改程式或規範。 |
| [rf-plan-1222](rf-plan-1222/README.md) | rf-plan-1222：把他 12-22 跟 rf-talk 談的（概念與型別、可附帶與可展開、比不了往上交、ask_agent、風險、函數、變數、引用）對照 proto9 現況，三方收斂成十步計畫；只調查與規劃，沒改程式與規範，他當天裁了三題。 |
| [readme-k2-1222](readme-k2-1222/README.md) | 新人 K2：寫了公開 repo 用的英文 README 草稿與中文摘要，根 README 沒換，何時採用等他定。 |
| [win-eca-1222](win-eca-1222/README.md) | win-eca-1222：調查怎麼在 Windows 的 aos 上原生做出 eca，結論是做得到，先做沒有畫面的版本，再用我們自己的 ConPTY 小程式代替 tmux 做畫面；只調查與規劃，沒改程式、沒裝東西。 |
| [watch-live-prep-1222](watch-live-prep-1222/README.md) | watch-live-prep-1222：準備把看門狗 aos-watch 放上公司活樹：現在裝的 6a1836288 還沒有它，要下次換版；寫好窗口照做的步驟（主機 crontab 每分鐘跑兩輪、政策檔、先試跑報告模式、怎麼停）、要顧的六個服務與不能自動重起的、風險與五題待他裁；沒裝、沒動活樹。 |
| [spec-words-1222](spec-words-1222/README.md) | spec-words-1222：decl-base-1220 留下的「散文沒說清楚」五處對過程式與安裝，四處改字（home 的 tool 可以是檔、ext ls 的「本來就有」rm 會被拒、instance 的 .aosm 只是不拿來找 meta、aspect 提示是 stderr 的最後一行、未知字可另寫 stderr 但說明在 stdout），req/main.md:29 本來就對不改；aos-private 的 tg fake 測試拿掉沒用的開頭詞參數。 |
| [cost-step3-1222](cost-step3-1222/README.md) | cost-step3-1222：資源框架第 3 步：eca-kernel 的兩個成本型別 `eca.scope/v1`、`eca.load/v1` 與新字 `eca-kernel readings <format>`；順手補時間型別的洞（`sec` 是用掉的工時，不是牆上時間）；現有回覆、帳、退出碼不變。 |
| [test-reg-1222](test-reg-1222/README.md) | test-reg-1222：fit 認得 decl/ 裡的可執行檢查：fitlib.sh 照 base/decl 的四個位置找規範夾（多了 cost 三個、llm/costs/tokens、eca 的 scope、load），新 tree-cost.sh 把裝好的五個型別夾登記成物件、kinds-cost.tsv 列誰該合；藍圖兩支測試 blueprint-cli、blueprint-tree 登記進 test/run。 |
| [eca-seam-1222](eca-seam-1222/README.md) | eca-seam-1222：win-eca 第 1 步的縫（1a）：eca 畫面上的 tmux 動作全收進 `ecascreen.py` 一檔，別處不再叫 tmux，Linux 行為不變（分兩個 commit：先五個呼叫端，agent-ops 放掉 `agentecaopen.py` 後補上開畫面那三處），並記下他裁的 win-eca 四題 |
| [rf-s123-1222](rf-s123-1222/README.md) | rf-s123-1222：rf-plan-1222 的前三步：base 加 form.md（可附帶、短寫長寫、嚴格的表）與 ref.md（變數、路徑、引用），cost 加六個小概念 `cost/concept/` 與「值合不合型別」的 `cost/type/value/`；只加新頁、新檢查、新模組，現有行為不動。 |
| [rf-s4-1222](rf-s4-1222/README.md) | rf-s4-1222：資源框架 rf-plan-1222 第 4 步。先把宣稱的規範從 cost/claim/ 整夾搬成頂層 spec/claim/（排在 cost 後），再加函數、關係、風險三頁與變數怎麼寫的一頁；只加新頁，現有行為不動。 |
| [tails2-1222](tails2-1222/README.md) | tails2-1222：四個小尾巴一起收：中文規範樹同步（含等 agent-ops 的三頁 proc/kernel）、登記「eca 夾裡只有 ecascreen 叫 tmux」的測試、compact-hold 的 c4a-status 照 round: 行改期待、base/main-detail 寫明 AOS_MTPP 被拒退 2 寫 stderr |
| [orphan-1222](orphan-1222/README.md) | orphan-1222：kernel 被 kill -9 後還活著的 proc 正式調查與規劃；scratch 證實缺口比規範寫的大（名冊開著也收不到，還會在同一個根上起第二支），三方收斂成「留著、由重起的 kernel 認回當 running」與五步計畫，四題待他裁；沒有改程式或規範。 |
| [agy-interject-1222](agy-interject-1222/README.md) | agy-interject-1222：agy（Antigravity CLI，經 ACP）畫面外一輪中途說的話併進同一輪；調查結論：agy 1.6.0 在一輪跑著時收第二個 session/prompt 會併進去，照 Claude Code 那套 X/eca/interject/ 做，agent 那邊不改。 |
| [tails3-1222](tails3-1222/README.md) | tails3-1222：三件收尾：中文規範樹跟上（sync 12 頁、刪 1 孤兒頁）、引用頁加「新定義」前兩條、孤兒 proc 的邊緣測試。 |
| [test-flake-1222](test-flake-1222/README.md) | test-flake-1222：fit 在機器忙時誤報 2000 ms 逾時，改成逾時的格在整批跑完後單獨重跑一次，單跑合了就算過、另列 SLOW，單跑還是不合才報 FAIL；規範的 2000 ms 不動 |
| [rf-page-1222](rf-page-1222/README.md) | rf-page-1222：資源框架與未來想像做成一份給他看的桌面網頁（resource-framework.html，圖多、只講結論、細節摺疊）；這個 README 是補日索引的首行。 |
| [fit-cost-1222](fit-cost-1222/README.md) | fit-cost-1222：fit 裡 cost 規範的 29 個不過，是表沒寫 cost/concept/* 與 cost/type/value 該合的物件，補表（kinds-cost.tsv）與一個 money 的 stat 檔物件（tree-cost.sh），規範的檢查沒動 |
