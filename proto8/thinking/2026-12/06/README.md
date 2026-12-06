# proto8 討論紀錄：2026-12-06

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [照v0.1重想-1206](照v0.1重想-1206.md) | 早（家機）：使用者親手寫「aos介面通用規範 v0.1」，說「舊的這些如果有必要，那就都可以打掉重來」；fable 照它重想 proto9。**裁定**：規則 3 的 result 是回覆路徑；有入口的資料夾只跑入口、.iface/.exec 必須可執行；入口整個換成 .aos/.exec。五刀做完（spec/iface.md、iface-check、入口改名、示範組 iface-dir-1206、規則 3）。未決：.aos／.meta／.aosmeta 的規範他之後要定 |
| [aosmi-metai-可行性-1206](aosmi-metai-可行性-1206.md) | 傍晚（家機）：使用者的「餿主意」——介面夾自己的 .aosm、.aos/.meta 不算介面、check 程式先照它們做元行爲；要描述 target 的這兩個用 .aosmi、.aos/.metai。fable 評估：有條件可行（名字那一半今天就做得了、比 .aosme 能說的多；元行爲那一半跟基礎規範第 1 條一致但現在是空的）。**未決五題**：.aosmi 是普通節點還是有格式、.aosme 去留、.metai 還是疊兩次、加 i 要不要也給 .iface／.exec、遞迴（.aosmii） |
| [只留aosm-1206](只留aosm-1206.md) | 晚（家機）：使用者「保留字只需要一個aosm、放棄.aos/.meta和.aosi；加i的細節放aosm設定，比如替換、忽略」「還有mapping」。fable 的讀法：.aosm 是唯一寫死的名字，.aos／.iface／.exec 降成預設擺法、以後可被 .aosm 設定搬走；馬上的後果只有介面夾的 .aos 變普通節點、疊兩次退場，入口與 daemon 佈局不動；設定那一半現在沒東西可做。**未決**：現在要裁兩題（介面夾的 .aos 怎麼算、.execi／.ifacei 內不內建），設計設定時三題（管多遠、mapping 管不管被執行、寫錯怎麼辦） |
| [agent-tool基於介面-1206](agent-tool基於介面-1206.md) | 晚（家機）：使用者「讓fable去設計關於讓agent tool基於我們這套介面的方法」。fable 的讀法：寫一份「tool 介面」（叫得動、說得出自己是什麼、名字能給模型用），合它的才是 tool，tools/ 裡每個成員都要合；說明用資料夾的 .aosm description 或單檔第二行註解，給模型的清單跟介面量的同一個來源；參數先照舊一個字串。介面只管長相，卡住、跑掉、權限另外處理。最小一刀三步（tool 介面＋夾具、tool-ls、agent-running/tools 放入口）等他點頭。**未決四題**：讀法、說明放哪、參數、不合的工具怎麼辦 |
