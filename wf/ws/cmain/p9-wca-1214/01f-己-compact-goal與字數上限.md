這份是蒐集員己查的事實：compact、goal 在 wca 上現在怎麼做，以及「30 萬字」現在寫在哪（只蒐集，不建議）。

## 重點
1. compact 一次在頁面上：開 2 段（寫摘要的臨時段、壓完重送的新段），刪 2 段（臨時段、舊段），淨留 1 段；同時最多 2 段（程式推得，無實測）。
2. compact 寫摘要那趟不帶 round，走 webchat-llm 一次性路（webchat-llm:86），不碰 conv.json；壓完 history 變了，下一輪必換段整段貼（wcllmconv.py:62-74）。
3. 看用量的自動壓 hook（builtin/compact_auto）對 wca 不會動：頁面不回 usage（wca.md:79）。wca 只靠返回碼 6 強制壓。
4. goal 不問模型：done 事件 hook 叫 goal remind，只 say 一句；但 goal set 加 goal_done 工具、clear 拿掉，各讓 wca 換一段（洞 275）。
5. wca-fake 不帶 goal（meta：compact、tools-call、llm-self）；alice、eca 的 agent 級帶 goal；human 不帶；iface-check 種類檔沒有 goal。
6. 30 萬現況：W 的 limit 300000（conf.json、W/webchat/limit），單位 UTF-16 字元，算「每次送出的那一包」；沒人算一段對話累計。
7. 一般 agent 的 context 門檻是 compact_at 檔，預設 100000，看 usage 的 ctx（token）；沒有隨模型變的設定。

## A. compact
條文（ext/compact.md 0.2.3）：呼叫 `X agent compact [-k K] [指示]`（第1～7條）。第1條 pause；第2條留最後 K=6、不拆 call 與結果、未答到的不換、少於 2 則回 0；第3條問一次自己的 llm，stdin 無 round、tools 空；第4條 history summarize 成一則「(summary of N earlier entries…)」；第6條失敗 history 不動、回 1；第8條規範不自動壓，出廠附 hook、看 ctx 否則看 in；第11條壓完 last 用量變不知道；第12條摘要那次也發 llm 事件帶 compact:true。
wca.md（原文行號）：
- 第9條(46)：不算一輪的問模型「另開一段新的對話、整段貼，不動這隻wca對著的那一段（暫定，洞286）；答完就把那一段刪掉，轉接帶 --keep 的才留（洞286）」。
- 第10條(50-54)：超過 W 上限回 6，先 compact（沒帶的直接）再 ctl retry；agent 第16條唯一例外（洞278）；ask 先拿 3（洞277）；一輪只壓一次，重跑還超就截（洞278）。
- 第11條(55-61)：截最舊的；三處用法（洞279）；system 與工具說明不截，光它們超過回 5（洞279）；截斷與強制壓各印 stderr 一行加 status 警告。
- 第5條(30-41)：compact 換過對話列在換段清單（行 34）；截過的算照整份送（行 32，洞275）。第8條(44)：新段答到才刪舊的（洞276）。
- 第14條(79)：用量沒有，看用量的自動壓不觸發。第17條(100)：沒帶 compact 照第10條不壓直接重跑、截，起來警告（洞278）。行 101：compact 被拿掉照沒帶走。
- 其餘暫定：洞 283、284、285、287、288（見 map/wca.md:93-104）。
程式：
- 第10條：wcllmconv.py:147-151 回 6；agentwca.py:72-92 開執行緒 compact（keep=6）再 retry；沒帶 compact:agentwca.py:85-86、54-58。
- 第9條：webchat-llm:31-54 開新段、貼、答完 rm（--keep 留）。第11條：wcllmtext.py:92-118。第3、4條：agentcompact.py:51-130。
- 落差：agentwca.py:84 不論 compact 成不成都警告「compacted (forced)」；摘要那趟被截的警告不進 status（05-實作.md:351）；agentcompact.py 檔頭寫 0.1.0，規範 0.2.3。
測試：tests/40-wca.sh:80-98（40.9 強制壓、壓出的摘要那趟有自己的頁、40.10 沒帶 compact）；39:105-111（回 6）；38:44-62；全是 tests/fake-page。真頁面：R9（wca new）、R11（強制壓）沒跑過（04c:377-379；05:266、287 說 R2～R12 沒做、R11 要重起 W）；05 的真頁面只到 V0～V4。
一次 compact 數頁面對話（wca 路，照程式）：
1. 回 6 時還沒送，頁面不動。2. 摘要臨時段：開 1（無 tools 說明），答完 rm；摘要超限先截（wcllmtext:92）。3. 壓完 history 變 → fits 失敗 → 重送開新段 1，新段答到後 rm 舊段（wcllmconv:127-133）。4. 結果：留 1。
刪不掉：W 沒 rm 功能、rm 逾時 15 秒（wcllmcall:7）、頁面還在出字、`aos-no-id`（05:57）；刪失敗只出警告，那段留在頁面。摘要失敗（空、帶 calls、被擋）：臨時段仍刪，history 不變，重送會續舊段，仍超則截、開新段（舊段事後刪）。送出沒拿到答案的半段：臨時路 rm_half 會刪（wcllmcall:62-66），wca 路留到下一次答到才刪。
eca 先例：CLI 自己的 /compact 不改 history（eca.md:57）；aos 這邊壓＝問 CLI 轉接一次（stdin 無 round，kind=compact，eca.md:25、92-93）；--fresh 的不壓（eca.md:107）。

## B. goal
條文（ext/goal.md 0.2.0）：第1條 `X agent goal`、`goal set [-n N] [-m M]`、done、clear、remind [--tools K]；hook＋tool＋emit 語法糖，無額外機制。done 事件 hook 叫 remind，沒排隊的話且 goal 進行中就 say「goal：內容（第N次提醒）」；N 次沒進展或滿 M 次就暫停；goal_done 工具自己說完成。第2條 N 是總提醒數；第3條 goal 也在停了再起的設定裡。不問模型、不改 system 或 history（只 say 一則 user）。
程式：agentgoal.py:26-39（set 掛 hook 與工具）、61-90（remind）；builtin/goal_remind、goal_done；tests/12-goal.sh（108 行，agent 級）。
誰帶：src/alice/agent、src/eca/agent 都帶 goal；human、wca-fake 不帶；py/kinds/*.json 沒有 goal；eca.md 檔頭列 goal，沒查到 CLI 自己的 /goal，goal 在 aos 側做。
wca 相關：wca.md 沒提 goal；map/wca.md:69 寫 `goal set` 改工具清單→換一段（洞275）；03b:131、04b:149、164 提到（04b 範本 ext 有 goal，wca-fake 沒有）。工具變動：tools_fp 比對（wcllmconv:31-34）→ set 與 clear 各換一次段、整段重貼。remind 的 say 是新 user 則，增量送，不換段。goal 的檢查不額外問模型，故無新增段。goal_done 是工具，要靠 wca 第3條的假圍欄格式叫，頁面照不照約定不保證（wca.md:22）。

## C. 30 萬字
出處：
- 規範：webchat.md:69（第9條）只說「一句話最多幾個字元」，數字是 W 的設定；wca.md 條文不寫數字，只說「W的上限」（第10條）。
- 程式預設：wcbase.py:13 limit 300000；wcconf.py:43 可設或 null；wcconv.py:114-117 超過 send 回 2；`webchat limit` 印數字（無上限印 -，webchat:63）。W 設定：src/webchat-maigpt/webchat/conf.json 與跑著的 W/webchat/limit 都是 300000。頁面腳本 maigpt.user.js:32、640 maxChars 300000，超過不送。
- 單位：UTF-16 單位（wcbase.py:25 chars），中文與英文都算 1（DOM-1209:35）。範圍：每次送出的那一包（wcllmconv:145 比 lim；整段貼或只送新的那幾句），不是累計。
原話：第 258 段（12-09）「上限還是要設置的。就先以30萬字為限吧。」；第 655 段（12-14）「compact,goal也順便弄一弄吧。context這塊就一律用30萬字。」（原話檔註：每包還是累計他沒說，一律的範圍也沒說）。
一般 agent：問模型時限是 `agent llm timeout`（秒，agent 規範第67條；〔第二站更正：原寫 llm limit〕，webchat-llm 的 -t 預設 240），不是 context。compact_auto 看 usage 的 ctx（無則 in）比 X/agent/compact_at，預設 100000（token）。wca 無 usage，改用 W 的 limit（字元）代替。沒查到隨模型不同的上限設定。
累計：真頁面實測 30 萬字元單句成功 4 次，頁面卡一陣子（DOM-1209:36-38）；上限沒量到（:37、:125）；程式沒有人記一段對話累計送過幾字，conv.json 只記指紋與 n（工具 id 計數），convs.json 沒看到字數欄。

## 還查到沒寫進來的
wca.md 其他暫定洞的全文；03b 對 compact 的草案；eca 的 usage kind 欄位細節；compact_auto 對 wca 的實測。
