# proto8 討論紀錄：2026-12-06

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [照v0.1重想-1206](照v0.1重想-1206.md) | 早（家機）：使用者親手寫「aos介面通用規範 v0.1」，說「舊的這些如果有必要，那就都可以打掉重來」；fable 照它重想 proto9。**裁定**：規則 3 的 result 是回覆路徑；有入口的資料夾只跑入口、.iface/.exec 必須可執行；入口整個換成 .aos/.exec。五刀做完（spec/iface.md、iface-check、入口改名、示範組 iface-dir-1206、規則 3）。未決：.aos／.meta／.aosmeta 的規範他之後要定 |
| [aosmi-metai-可行性-1206](aosmi-metai-可行性-1206.md) | 傍晚（家機）：使用者的「餿主意」——介面夾自己的 .aosm、.aos/.meta 不算介面、check 程式先照它們做元行爲；要描述 target 的這兩個用 .aosmi、.aos/.metai。fable 評估：有條件可行（名字那一半今天就做得了、比 .aosme 能說的多；元行爲那一半跟基礎規範第 1 條一致但現在是空的）。**未決五題**：.aosmi 是普通節點還是有格式、.aosme 去留、.metai 還是疊兩次、加 i 要不要也給 .iface／.exec、遞迴（.aosmii） |
| [只留aosm-1206](只留aosm-1206.md) | 晚（家機）：使用者「保留字只需要一個aosm、放棄.aos/.meta和.aosi；加i的細節放aosm設定，比如替換、忽略」「還有mapping」。fable 的讀法：.aosm 是唯一寫死的名字，.aos／.iface／.exec 降成預設擺法、以後可被 .aosm 設定搬走；馬上的後果只有介面夾的 .aos 變普通節點、疊兩次退場，入口與 daemon 佈局不動；設定那一半現在沒東西可做。**未決**：現在要裁兩題（介面夾的 .aos 怎麼算、.execi／.ifacei 內不內建），設計設定時三題（管多遠、mapping 管不管被執行、寫錯怎麼辦） |
| [agent-tool基於介面-1206](agent-tool基於介面-1206.md) | 晚（家機）：使用者「讓fable去設計關於讓agent tool基於我們這套介面的方法」。fable 的讀法：寫一份「tool 介面」（叫得動、說得出自己是什麼、名字能給模型用），合它的才是 tool，tools/ 裡每個成員都要合；說明用資料夾的 .aosm description 或單檔第二行註解，給模型的清單跟介面量的同一個來源；參數先照舊一個字串。介面只管長相，卡住、跑掉、權限另外處理。最小一刀三步（tool 介面＋夾具、tool-ls、agent-running/tools 放入口）等他點頭。**未決四題**：讀法、說明放哪、參數、不合的工具怎麼辦 |
| [四合一agent-1206](四合一agent-1206.md) | 晚（家機）：使用者「一個同時實作了agent,proc,tool,kernel等介面的agent，包括原始碼和執行時都實作了這四種。然後以此做搭配組合」「可以嘗試更多組合」。fable 的施工書：跑起來的 agent 格與 aos-kernel 擺的名字不相撞，同一夾可合 agent、proc、kernel，tool 面加一格 funcs/；相撞的是「執行這個夾」的三種意思與 aos-daemon 的 ctl；三種主劇本加九種追加組合（巢狀、收養、扇出、tool 鏈…）、卡死與遞迴要逾時與深度上限；五刀施工，第 1 刀不用等 tool-iface-1206。**未決三題**：原始碼夾的 proc／kernel 面怎麼讀、定義當工具是短命還是常駐、跑著的 agent 提供哪些功能 |
| [aos樹即lua-1206](aos樹即lua-1206.md) | 晚（家機）：使用者的靈感「把整棵 aos 檔案樹視為 lua，read／write／exec＝get／set／call（exec 當 call、固定用 coroutine）；介面＝golang interface，強制實作時就是 class define，也能當 function define；lua、typescript、javascript 的設計原則能不能當介面設計的依據」。fable 的讀法：比喻站得住（資料夾執行＝__call、規則 4＝Symbol.hasInstance、跑著的 proc 格＝coroutine 物件、NAME.json＝.d.ts），最準的說法是「三個操作各自可有可無的代理物件」；對不上三處（write 比 set 寬、exec 回傳只有退出碼、真的同時跑）；跟已定的規則沒有直接衝突，列十條可採可不採的修正。**未決五題**：stdout 算不算回傳值、「否」與「壞了」分不分、被執行的東西怎麼知道自己是誰、「要能被執行」講能力還是講路徑、佈局缺的三個詞要不要沿用 JSON Schema 的意思（方向） |
| [aos樹即lua-argon-1206](aos樹即lua-argon-1206.md) | 晚（家機）：agy Orchestrator (Argon) 對 aos樹即lua 的第二意見。審：write 不給位址是因為收訊息的端點而非字串不可變、忙就回錯混淆防循環與並行、漏了量介面的副作用與規則 3、AI 是第一級讀者；提：Plan 9、Erlang/Actor、Clojure Spec＋Smalltalk 更貼切；三原則（只看不動與行為測試分開、介面講能力、宣告式為主腳本為逃生門）；三題（量介面只看不動？介面重驗證或也當藍圖？呼叫偏函式還是 Actor 信箱） |
| [aos樹即lua-neon-1206](aos樹即lua-neon-1206.md) | 晚（家機）：agy Gemini 4 Neon (XHigh) 的第三意見。兩邊都漏：介面節點自己的 rwx 已被規則 1～3 徵用（跟 .aosmi 同病根）、規則 5 先比 d/- 會讓「用腳本檔驗資料夾」跑不到、規則 2 的程式由誰派發沒定、函式介面看一眼驗不出來（靜態／呼叫邊界／試跑三種時機）、多 agent 互管的權限邊界；校準 Argon：Erlang 同步互叫照樣死鎖，要靠呼叫鏈 ID；參照 Racket 契約＋blame、Self mirrors、Lisp quote、E 語言 OCap；三題（腳本檔驗夾、純文字葉子怎麼驗、函式介面把關放哪） |
