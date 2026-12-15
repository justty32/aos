# proto8 討論紀錄：2026-12-15

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [界面結構施工-1215](界面結構施工-1215/README.md) | 照 12-14 界面結構六題的推薦整理 base、iface 兩夾：三份出處表進各夾、tooldef 做成第一個三位一體的夾（自己量自己答 ok）；已施工交件（412da06ca、a1b9ee4ff、529fc47b0、0b9e68399） |
| [aos指令施工-1215](aos指令施工-1215/README.md) | aos 指令先讀 `.aosm` 指路（meta 的 `"mapping"` 管 `.exec`／`.ls`／`.sock`）、req 回覆改成分框 o／e／x；分三段，審過、已交（3c3039a25、53950a36f、d3cc94356、條文 24db2e3e8）；整棵樹要一起換 |
| [換版施工-1215](換版施工-1215/README.md) | 換版改成同路徑重裝、aos9-up／down／switch 整套刪掉，改 aos-boot、aos-shutdown（安裝佈局 0.4.0）；公司這台已照操作單換完（9e3bd7c1d）；家機還沒換 |
| [aos-mount施工-1215](aos-mount施工-1215/README.md) | aos-mount 包 p9ft、install 只多裝 bin/aos-mount 與 lib/p9ft/；已交（e84b0cc44、b36c955b1），在活樹試過可用 |
| [spec-aos合併整理-1215](spec-aos合併整理-1215/README.md) | proto9/spec/aos 合併整理並改名 proto9/iface，裝成 `$AOS_HOME/iface/`（第一層只留節點會符合的介面與 other/）；三筆已交（28a2eb863、e2474358e、cc1b3fe92）；未決：公司這台要再重裝一次，照 08 短單 |
| [介面定義來源-1215](介面定義來源-1215/README.md) | `aos-mount --view` 的名字從 `$AOS_HOME/iface/` 與 `AOS_IFACE_DEFS` 找；計畫審過，使用者選「多裝一個小模組」，已照審查改完施工（07）；公司這台要等下一次換版才進活樹 |
| [maigpt搬私有repo-1215](maigpt搬私有repo-1215/README.md) | wca 裡 MaiGPT 頁面那半搬進公司本機的私有 repo aos-maigpt（WSL 一份、Windows clone、GitHub 私有）、從 aos 刪掉留一行的計畫；審過（09）、照改完，等 wca 線收工再動手 |
| [aos9-hire-rm-1215](aos9-hire-rm-1215/README.md) | 去刪 aos9-hire，發現 12-14 晚已經刪完（含測試腳本），舊補丁一行不用套；只補改一處過時的說明文件，已驗 |
| [fsm-try-1215](fsm-try-1215/README.md) | 在暫存區起 fsm agent 逐項試，重點是給圖：小圖、多張、四種格式都對；音訊、PDF、影片沒有路；模型不收的圖會卡住整隻 agent（毛病 1）。只試只記，程式沒動 |
| [fsm-fix-1215](fsm-fix-1215/01-圖與llm.md) | 修 fsm 試用的毛病 1、2、3、7（圖與 llm 那一帶）都修了，毛病 4 只寫計畫；壓縮與計時器那幾條在 02。夾裡沒有 README，入口是 01 |
| [exec-req-1215](exec-req-1215/README.md) | 釐清 exec、對 kernel req exec、req：動作只有跑與請求，「起」是請 kernel 代跑並留著。晚上家機：fable 擬「登記的一行」小規範 08（變數收成一條，他選的），opus 審 09、複審 10 過；先不立進 iface |
| [gpt-image-1215](gpt-image-1215/README.md) | 現有訂閱能不能生圖、怎麼接進 aos：定接在 llm 那層、走 llm kernel，分純文字、看圖、生圖三種；重排成介面三版，已收三棒審查，等使用者確認 `$AOS_HOME` 清單，還沒施工 |
| [home-ref-1215](home-ref-1215/README.md) | 讓活樹的夾可以搬、改名：`run` 裡指進 home 的路徑改存成 `$AOS_HOME/…`；計畫審過，第 1 步在副本做完、暫存區驗過，但補丁留在 repo 外，等換版後再套 |
| [reswitch-1215](reswitch-1215/README.md) | 下班前再換一次版的準備：4 步單（使用者本人只貼一段）、刪 home 的防護、暫存區整段演練與退回都跑過；只準備，活樹沒動 |
| [experiments-audit-1215](experiments-audit-1215/README.md) | 唯讀盤點 experiments/agent-1207：亂在「長太快沒收」不是結構壞；離轉正約 7～10 隻 opus 的工。使用者定「照建議分兩段做」、六題都按推薦 |
| [eca-agy-1215](eca-agy-1215/README.md) | 把 agy（Antigravity CLI）做成一隻 eca，走它自己的 ACP；問答、記上一句、寄收信、被打斷都驗過，不支援畫面。程式已進 main（0eb4ba8c3），換版後要在活樹起一隻 |
| [experiments-tidy-1215](experiments-tidy-1215/README.md) | experiments 六題裡三題的刪除，在暫存區做成補丁、待審、沒進 main：只刪了三組測試樣本（8 檔）；那支假 llm 查到另一個工具的功能與範例在用它、沒刪，要問他；舊送信端相容分支要連另一個檔一起改，明天做 |
| [persist-move-1215](persist-move-1215/README.md) | 網頁聊天那隻 proc 的原始碼夾從 ~/ 搬進 ~/aos9/persist/src/ 的步驟單（他：「不要在~/底下亂放東西」「也搬進persist，換版後一起做」）：5 步、不停樹；全是讀程式推的，沒實跑過 |
| [iface-8kb-1215](iface-8kb-1215/README.md) | proto9/iface 超過 8 KB 的檔的審查（sonnet，唯讀）：105 檔裡 33 個超過、共超出約 140 KB；一半是出處表塞了改版經過；58 個斷連結；條號沒問題。他同時說之後要找時間把 iface 整個重寫 |
| [iface夾結構-1215](iface夾結構-1215/README.md) | 晚上家機：iface 新資料夾結構——一份規範四塊 簡介→主線→支線→細項、照 wf/STRUCTURE 長；支線只算擴充、map.md 拿掉、舊「主線」換成「系列」；fable 擬、opus 審 05、複審 06 可過；重寫 iface 的骨架 |
| [spec-new-base-1215](spec-new-base-1215/README.md) | 晚上家機：開 proto9/spec-new（readme、structure、writing 寫法）；map.md 退場；base（aoslua、aosm、plan9）與 base/iface 照新寫法重寫搬進 spec-new，opus 審 12、15 過；舊夾凍結 |
| [spec-new-req-1215](spec-new-req-1215/README.md) | 晚上家機：請求規範搬進 spec-new/base/req（收請求從 iface 移來、支線 callable、top），opus 審 03 必修 2 條已改；同輪的 domain.md 領域與 "meta" 兩題他裁 |
| [spec-new-ext-home-hook-1215](spec-new-ext-home-hook-1215/README.md) | 晚上家機：ext（舊 ext-common）、hook、home 搬進 spec-new/base；順序 base → iface → req → ext → hook → home |
| [spec-new-proc-kernel-1215](spec-new-proc-kernel-1215/README.md) | 晚上家機：proc 與 kernel 搬進 spec-new/proc、proc/kernel，把互相需要的共通部分抽到 proc |
| [spec-new-argon-1215](spec-new-argon-1215/01-前半.md) | 晚上家機：Argon 審 spec-new，前半 39 條分揀（改 12、不採 6、併成四題他裁）；後半分揀做到一半收工 |
