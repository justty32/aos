這夾是他 12-20 要「把目前的 spec 通通轉成新 decl 形式」的正規調查收料：盤點 proto9/spec 每頁的規則、哪些能只看退出碼從外面驗、擋路的問題、留給他與 fable 的題；不提設計。

# decl-all-1220：spec 通通轉成 decl，會不會有問題

← [12-20](../README.md)｜簡報 [brief](brief.md)（英文，給 fable）｜盤點 [inventory/](inventory/README.md)｜格式與裁決 [decl-require-1220](../decl-require-1220/README.md)

## 他的原話（12-20）

「decl那塊可以直接開始走正規方法，去調查規劃目前的spec通通轉成這種decl形式，是否會有問題了。沒問題的話直接開始做吧」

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
