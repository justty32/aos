這夾是他 12-20 要「把目前的 spec 通通轉成新 decl 形式」的正規調查收料：盤點 proto9/spec 每頁的規則、哪些能只看退出碼從外面驗、擋路的問題、留給他與 fable 的題；不提設計。

# decl-all-1220：spec 通通轉成 decl，會不會有問題

← [12-20](../README.md)｜簡報 [brief](brief.md)（英文，給 fable）｜盤點 [inventory/](inventory/README.md)｜規劃 [fable](fable.md)｜審 [review](review.md)｜格式與裁決 [decl-require-1220](../decl-require-1220/README.md)

## 他的原話（12-20）

「decl那塊可以直接開始走正規方法，去調查規劃目前的spec通通轉成這種decl形式，是否會有問題了。沒問題的話直接開始做吧」

## 他的裁決（12-20 約 13:45）

「說明文字和檢查可以共存。查不了的就看說明。」

- 散文與 decl 檢查並存：decl 放在散文旁邊，散文不刪；驗不了的規則就讀散文。
- 所以 fable 規劃（`fable.md`）的要他裁 1「requires 蓋到的規則，散文要不要拿掉」＝a，全部留著；要他裁 2「webchat、wca 送出那一側」＝a，只留散文。
- 下面「留給他的題」第 1 題（decl 放散文旁邊）與第 4 題（跑不起來的看散文）也由這句答了；第 2、3 題照 fable 規劃的建議，他沒另外裁。

他 12-20 又說（size-rule-1220 代記）：「14條傳輸格式的規則這塊難以測試的那就在說明中寫就好，傳輸格式這塊我說了，decl不管，要的話自己另外找地方處理或宣告。」

- 傳輸格式那 14 條規則只留散文；decl 不管傳輸格式，要驗另外找地方處理或宣告。

## 收到的

1. proto9/spec 217 檔 856 KB，約 4460 條規則（手數，±10%）：只讀能驗 R 17%、要動東西或等時間（放 `test/`）T 39%、從外面驗不了 N 31%、檔案格式 F 13%。
2. 所以散文拿不掉：「轉成」最多是 decl 檔放在散文旁邊驗得到的部分；N 那三成寫不成 require。
3. 擋路但能解的：同一個字很多種東西都答（unknown 退 2、`help`、`status`），檢查會在錯的物件上過；`at` 退場後通用規格（req、ext、hook）只驗得到 X 的頂層；timer 的 usage 只剩 require 字串裡有。
4. 這裡驗不了的：真模型（花錢）、瀏覽器登入（webchat、wca）、第二台機器（peer）、等很久（分鐘到小時）。
5. decl-v2-1220 工作樹已在改：格式頁、檢查器搬進 proto9、timer 轉好、spec 檢查器認得 `decl/`、`test/`；proc、ext、req 的 v1 decl.json 還沒轉。

## 留給他的題（brief §5）

1. 「轉成」是 decl 放散文旁邊，還是 require 本身就是規則（像 timer 的 usage 行）？
2. `test/` 要做多少？可不可以叫真模型（最便宜的）？
3. 誰跑、什麼時候跑：只有人下指令，還是 harness 每次改都跑只讀那部分？
4. 這裡跑不起來的（webchat、wca、peer、真 eca）也寫 decl 嗎？

## 檔

| 檔 | 是什麼 |
|---|---|
| [brief.md](brief.md) | 給 fable 的簡報：盤點、各類物件能驗多少、P1–P11 問題、v1 與 decl-v2 的現況、題目 |
| [inventory/](inventory/README.md) | 七份分樹盤點（每頁規則數與 R/T/N/F、例子、問題） |
| [fable.md](fable.md) | fable 的規劃（英文）：decl 放散文旁、先探正與交叉表、層級把字寫進 argv、test/ 預設假模型、0～3 波七條線 |
| [review.md](review.md) | opus 的審（英文）：可行、修六處、AOS_DECL_AT 拿掉、沒有新名字要批、第 0 波任務書 |
