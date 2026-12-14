這份查 wca 現在能不能用工具、怎麼用、卡在哪（蒐集，不含建議；12-14 丁）。

## 重點
1. 路是通的：webchat-llm 把 tools 寫成一段 `[tools]` 說明貼給頁面，約好頁面要叫工具就回一個 ` ```aos-calls ` 圍起來的 JSON 清單；轉接讀到就回 `{"text","calls"}`，之後 agent 驗 schema、before_tool、執行、tool 事件全照舊（wca.md 第3條 :19-23；wcllmtext.py:50-62、:121-136）。
2. 只在假頁面測過。真模型照不照約定回，從沒驗：R10 沒跑，R8～R11 都沒在真頁面跑（05-實作.md:266、287；03c「一定要他本人驗」第3項）。
3. 約定寫死不保證：頁面沒照格式回，整段當最後的回答、這一輪結束（wca.md:23；03c 第25項）。
4. 新起的 wca 只有 `echo` 一支（假的示範）；沒有 before_tool 等 hook。
5. 頁面自己的工具（聯網、深度研究、畫布…）不經 agent，規範明寫不管（wca.md 第13條）；公司頁面還把「技能／工具／連接器」擋掉。
6. aos-mcp 路對 wca 走不了（wca.md:8、第14條）。

## 一、規範
- wca.md 0.3.0 :8「頁面叫不到aos的工具，工具由轉接把頁面回的字讀成calls（第3條）」。
- 第3條（暫定，洞284）:19-23：tools 寫成說明、跟整段貼一起貼；讀得出來回 calls、id 由轉接編；讀不出來整段當最後回答；結果在下一次問模型時當新的一句送進同一段；「約定的格式是實作。頁面照不照約定回，這版不保證」。
- 第5條 :31-34：tools add／rm 算對不上，下一次問模型起換一段、整段重貼（洞275：`goal set` 會加 goal_done，每設一次重貼一次；map/wca.md:93）。
- 第6條 :42：整段貼放 system、工具的說明、整份 history。第11條 :59：system 與工具說明不截，光這兩樣超限回 5。
- 第13條 :76：站上自己的工具不驗參數、不發 before_tool／tool。第14條：aos-mcp 用不到。
- map/wca.md:29、:58（17～18、22～24 照字面）、:102（洞284：依據只有第228段第5題，其餘是推的）。
- llm.md 第3條 :19-20（stdin 帶 tools）、第4條 :23（回覆 `{"text","calls"}`；沒 calls 就是最後回答）。agent/02-llm-tools.md 第17條 :29-37（工具＝函數、叫前驗 inputSchema、驗不過把錯誤當結果回、env 加 AOS_AGENT_SELF）、第18條 :38。tooldef.md 第1條（工具描述）。tool-shell.md 沒有跟 calls 直接相關的條。

## 二、設計紀錄與原話
- 題1甲、題2乙（03-設計.md:42-51）**不是工具題**：題1＝wca 問頁面要不要經 llm kernel（選甲，不經）；題2＝一次性問答的對話答完留不留（選乙，預設刪、`--keep` 才留）。第350段「剩下都按推薦」。
- 工具的決定：03-設計.md:26「工具走文字約定，轉接回 calls」，:65「格式讀不出來就當最後的回答」。
- 03c「工具」:45-50：第25項沒照格式回就半個 JSON；第26項一次叫多支、參數不合，agent 把錯誤當結果回、可再叫；第27項 compact 寫摘要那次 tools 為空，不貼說明、不讀 calls；第28項工具清單一變就換一段，先照字面。
- 04b:215：圍欄約定、id 為 `w` 加流水號、JSON 壞或名字不在 tools 就整段當回答。05-實作.md:390-391：只認第一個圍欄、每一項都合格才算 calls；帶 calls 的 assistant 貼成後面加 `(called tools: 名字)`（只有名字、沒有 args）。
- 原話：第228段（12-08）第5題「看他的回覆中產出的json是否有符合要求」——他答「之後慢慢試試看」；第344段（要 wca）、第346～350段（對話續用、舊的不留、改名）都沒直接講工具。其他段沒找到 wca／MaiGPT 用工具的原話。

## 三、程式（agent-1207/）
- 說明字：wcllmtext.py:50-62（`[tools]`、圍欄範例、每支 `- 名字: 說明 args: inputSchema`；沒工具回空）。圍欄正規式 :9。
- 剖 calls：wcllmtext.py:121-136：找第一個 ` ```aos-calls `，JSON 壞、不是非空清單、名字不在 tools、args 不是物件，任一項不合就全部當 text、calls 空；沒工具時不剖。一次性（無 AOS_AGENT_SELF）走 webchat-llm:50，續同一段走 wcllmconv.py:121（id 流水號跨換段延續，:125）。
- tools 指紋：wcllmconv.py:31-32、:68。轉接不驗 inputSchema（agent 驗）。agentwca.py 沒有跟工具有關的邏輯。
- 測試（只在假頁面）：tests/fake-page:124-133（`calls` 模式回 ` ```aos-calls ` 加預設 echo；`calls1` 叫一次後回 echo；`.mode.calls` 檔可換內容）。38-webchat-llm-once.sh:27-37（說明有貼、單叫、兩叫得 w1 w2、壞 JSON、名字不在清單都整段當 text）；39:54-59、:65-66（工具結果續同一段、tools 變就換一段）；40-wca.sh:48-50（40.8：echo 跑完再問、第二次送 `[tool result w1 echo]`，同一段）。run-webchat.sh 沒另外的工具項。

## 四、真頁面
- 04c:378 R10（ask 丁、拿到結果只回一個字，驗真模型照不照約定、不照就記格式）**沒跑**；R8、R9、R11 也沒跑（01a 已列）。真頁面只驗到頁面層（V0～V4、R1、R2、送句、刪段，05-實作.md:79-88）。
- 反問面板（05-實作.md:357、:328）：頁面自己跳的「帶選項、有略過鍵」面板（`.ask-tray`），出現時取代輸入框；腳本現在把題目選項接在回答後面（`[MaiGPT asks back]`）再按略過，不替 agent 選。12-09 那次是一則只有「已使用工具」的回答後跳出，所以**頁面自己有工具步驟**；跟 aos 的工具約定無直接關係（有幾種讀法：頁面自己的工具／頁面的人機提問，文件沒定論）。
- 真頁面DOM-1209.md:104：「+」鈕有上傳檔案、技能、工具、連接器、深度研究；技能／工具／連接器公司擋掉，深度研究可用。:112-118 深度研究報告在畫布不在對話。

## 五、裝出來的（~/aos9/home/src/wca-fake）
- agent/tools/ 只有 `echo`（連到 home/tool/demo/echo）；沒有 agent/hooks。agent/meta.json 的 ext：compact、tools-call、llm-self。系統字一句「wca test agent」。同目錄 alice 有 add、echo 與 before_tool hook，作對照。
- 一新起的 wca 沒有 home/tool/base 的十支基本工具（read_file、write_file、mail_send…）；要用得自己 `X agent tools add`（有幾種讀法：照樣加得進去，只是沒人加；我沒查有沒有預設流程會加）。加了會換段（wca 第5條）。

## 六、先例
- eca：CLI 自己叫工具，回覆不帶 calls；CLI 經 aos-mcp 叫 `X agent tools call`（eca.md:42；eca-llm 檔頭；ext/aos-mcp.md 第2、3條）。CLI 自己的工具不經 agent（eca.md:56）。
- human：human-llm 只有 ack（固定一句）與 park（放桌上、回 3 等人答）；不剖 calls，也沒有被要求叫工具的處理，回覆只有 text。

## 七、清單
- 已有：tools 寫成說明、剖 calls、id 編號、agent 驗 schema／before_tool／tool 事件、工具結果送回同一段、tools 變換段、compact 時不貼說明、格式不合當最後回答。
- 有但只在假頁面測：以上全部的往返（40.8、38.3～4、39.3）。
- 沒有：真模型照約定的證據（R10）；格式不合時的補救（再問一次、提醒）；呼叫 args 貼回頁面（只貼名字）；真頁面上 tools 清單換段的實測；預設掛工具；aos-mcp；頁面自己工具的整合。

## 還查到但沒寫進來的
llm.md 第6、7條多帶鍵；03c 第20～21項（工具結果過長、說明過長）；04b 返回碼對應 :217。
