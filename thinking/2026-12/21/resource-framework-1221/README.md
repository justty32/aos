resource-framework-1221：kernel 管資源的通用框架（cost 介面、stat 介面、stat 怎麼 add／sub），sol 收料、fable／astra／argon 一起設計、審過，停在給他裁。

# resource-framework-1221

← [12-21](../README.md)｜進度條目 `resource-framework`｜前情 [資源框架](../../20/decl-trust-view-1220/資源框架.md)、[res-kernel-1220](../../20/res-kernel-1220/README.md)（他丟掉的那套）

## 他的話

- 12-20 深夜（第 749 段）：「kernel管資源這塊的好用lib，也就是一個通用的資源管理框架，由多個界面組成，比如某個可exec物件自己另外宣稱cost界面，然後kernel就看這個cost去做，還有stat界面的add/sub等界面，也就是界面的界面，講述這個stat格式如何支援add/sub操作，讓kernel可以測量某個proc在兩個時間點之間的diff。」「cost太粗糙了，之後得重新設計。」
- 12-21：「然後我記得昨天原話中有說到，那個kernel介面的add/sub啥的。走正規流程，opus帶隊，但這次sonnet的地位被sol替代掉，然後最重要的策畫設計階段，改成fable/astra/argon一起，他們之間可以互相討論。」

## 流程

1. 收料：sol3～sol9 各收一塊，寫在 [survey/](survey/)。舊 cost 體系（db355c0fa 刪掉的）原文抽在 [old-cost/](old-cost/)，只給設計參考。
2. 設計：fable、astra、argon 各寫一份草稿，再互讀、逐點回，兩三輪，收斂成一份或幾個真分岔。
3. 審：沒參與設計的人審，opus 做採納表。
4. 停：分岔做成選項框與桌面網頁，等他裁；裁前不實作。

## 紀錄

- 14:10 收料派出：sol3 llm kernel、sol4 eca-kernel、sol5 attention、sol7 共用 limit 與舊 cost、sol9 proc 與 agent 的用量；都用 goal set＋say。14:23 五份齊（各約 6 KB）。sol5 把路徑寫成 `thinking/2026/12/…`，opus 搬回 survey/。
- 給設計的簡報 [brief](brief.md)：他的原話、上次那套被他丟掉的教訓（只定格式與小 lib，不定政策、找法、強制）、草稿要答的九節。
- 14:24 第一輪：三位各自寫草稿，[drafts/](drafts/)。fable、argon 自己寫檔；astra 沒有寫檔工具，回覆由 opus 原樣存成 astra.md。三份都在 8 KB 上下。
- 他中途交代（alt 轉）：報告好了先不交、不做桌面網頁、只回 alt；討論輪等他補的話轉來、先發給三位再開。
- 他的補充（alt 原樣存成 [user-1221-addendum](user-1221-addendum.md)）：自己宣稱（前置、按時機分的消耗、特性參考函數六軸）、別人評估（看 src、實跑量測、人打分）、測量本身是函數、介面不是繼承（物件說有、kernel 說能管，兩邊對上）、資源可以是 json 或帶 .add/.sub 的 aos 物件。函數六軸出處：他 10-11 口述的六例（見 aos的目標-1124/蒐集/03）。
- 第二輪：[round2-brief](round2-brief.md) 給三位原話、alt 的讀法、六軸；各自對照補充改稿並回另兩份初稿，寫 drafts/<名>-r2.md。
- 第二輪交齊（argon 9.7 KB、astra 13 KB、fable 10 KB）。fable 兩次單次模型呼叫超過上游 590 秒逾時，什麼都沒寫；改成分四次 write_file 寫才成。三份都接了他的補充：一份宣稱改成多來源的「評估」、加時機分段與特性、量測者是函數、資源可帶自己的 .add/.sub。
- 第三輪：[round3-brief](round3-brief.md) 列 13 個還分開的點，各自標 agree／hold／user，寫 drafts/<名>-r3.md。
- 第三輪交齊（各 4～5 KB）。13 點裡大多兩票以上收斂；astra 在「重設時要不要給下限」「對上的是格式還是介面」兩點 hold，argon 把 .add/.sub 放哪、對上的名字標成要他裁，三位都把自宣檔名標成要他裁。fable 說 exit 3 不能用，查 base call.md：3 本來就是「收下了、還沒做完」，argon 對。
- 第四輪：[round4-brief](round4-brief.md) 是 opus 的計票（多數或前例定的 14 條、留給他的 A～C），fable 寫合稿 design.md，astra、argon 只簽或挑錯。

- 15:44 合稿 design.md 第一版（11.6 KB）。opus 第二棒接手。
- 第四輪檢查：astra 挑 2 處（回覆原樣存 [astra-r4](drafts/astra-r4.md)；它另把同兩點寄給 alt，alt 不處理）、argon 挑 6 處（[argon-r4](drafts/argon-r4.md)），都沒簽。審查：sol7（只做過收料）用預設 high，[review-sol7](drafts/review-sol7.md)，8 處加一題新岔路 D。
- opus 收成 18 條（[round4-fixes](round4-fixes.md)），全收；fable 分四段改好 design.md（14.0 KB），只在第 9 條（measurer 的詞序）留異議，查 base call.md 它對、不影響設計。改後沒再複簽。
- 採納表與 A～D 選項框：[adoption](adoption.md)。

## 現況（12-21 約 16:20，opus 第二棒）

- **停在給他裁**：A 自宣檔名、B .add/.sub 放哪、C 要讀數的詞、D 宣稱能不能裝物件值，見 [adoption](adoption.md)。裁前不實作。
- **暫停規則（他說「報告弄好後先不要交出去」，alt 轉）**：不 commit、不做桌面網頁、不寄給別處，只回報 alt。本夾除 README 首版（0d0a36d71）外都還沒 commit；old-cost/ 只供參考，交件時不必交。
- **檔**：[brief](brief.md)、round2～4-brief、[design](design.md)、[round4-fixes](round4-fixes.md)、[adoption](adoption.md)、survey/ 五份、drafts/ 三人 r1～r4 與 review-sol7。
- **各位表現**：fable 設計最俐落、肯改立場，高 effort 單次會超過 590 秒，分段寫就成；astra 最嚴謹（連續性、重設），沒有寫檔工具，回覆要原樣存；argon 最多具體鍵名與前例，對照既有 spec 挑錯準；sol7 審查抓到合稿對現有帳列的事實錯與他「物件資源」那句的漏。
