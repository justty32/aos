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

（進行中）
