這夾是 12-17 的小規劃：新信通知裡的長路徑能不能用 `~/aos/mnt` 那種掛載路徑換短；九題 12-17 已裁（全照建議）、待施工，程式、規範、活樹都還沒動。

# short-addr-1217：通知裡的長路徑換成掛載路徑

← [12-17](../README.md)

依據：使用者 12-17（公司）「這個路徑這麼長一串，是否可以用~/aos/mnt的方式簡化。」。他接著口頭補了方向（不逐字；他確認這些是他中途補的，是他的方向）：要可選的；環境變數有 `AOS_MNT_NORMAL` 就用它，沒有就照舊寫絕對路徑；aos-boot 每次都掛太死；現在是他 boot 完手動掛；想過 boot 給個 `--mnt` 順便掛。

**狀態：已裁、待施工。** 九題全照建議（依據：使用者 12-17（公司）「照推薦」；第 9 題更早已裁「不卸」）；共用模組的名字他改成 `aos_mnt.py`（依據：使用者 12-17（公司）「啊，應該是aos_mnt.py」）。每題定的見 [05](05-待裁.md)。施工順序（exec-real 第 12 題甲）：轉正第 12 批交完後，跟 exec-real 同一條線，先做 exec-real、再做這份。

## 結論

1. **長路徑出現兩次，來源不同。** 開頭的 `[from …]` 是 `agent say --from` 帶的，由 eca 把它印出來；`[mail] … from root/guanyu/ops (…)` 是 `mail_notify` 組的那一行。兩個都是信的 `from` 欄，也就是寄信那隻的完整位址（見 [01](01-通知怎麼組的.md)）。
2. **掛載路徑能當位址用，但只限一部分。** 今天實測：`aos req ~/aos/mnt/guanyu/ops state`、`src`、`agent status` 都答得出來，因為掛載裡每隻都有 `.sock` 連到真的那個。可是 `mail send --to <掛載路徑>` 會失敗（退 1、「has no mail door … does not look like an agent」），因為掛載裡沒有 `agent/`，信箱的門在那裡（見 [02](02-mnt是什麼.md)）。
3. **做法（已裁，照推薦）：存的不動，只換「給人和模型看的字」，`--to` 收到掛載路徑時換回真的。** 信的 `from`、history 的 `from` 照舊存真的路徑。有 `AOS_MNT_NORMAL`、掛載又真的掛著、這隻也在那棵樹裡，印的時候才換成 `$AOS_MNT_NORMAL/guanyu/ops`；不然照舊印絕對路徑。模型看到掛載路徑就會拿去寄（沒有殼的 wca、fsm 與用 MCP `mail_send` 的 eca 常這樣），所以 `mail send --to` 先用 [exec-real-1217](../exec-real-1217/README.md) 的 `real_of` 換回真路徑。兩個函式放同一個 `aos_mnt.py`（見 [03](03-方案.md)、[04](04-推薦與施工.md)）。
4. **aos-boot 加一個可選的 `--mnt <夾>`。** 給了就把 `AOS_MNT_NORMAL` 交給 kernel（底下每隻都看得到），kernel 答了再掛整棵樹（normal）；沒給就跟現在一樣。kernel 本來就在跑時照樣掛，另印一行說變數沒進去。理由：環境變數要在 kernel 起來時就在，現在「boot 完才手動掛」的話，得記得 boot 前先 export。
5. **要排在轉正之後。** 要改的程式（`mail_notify`、`mail_gate`、eca 兩支、wca 一支、aos-boot）第 5、7 批已搬到 `proto9/lib/`，但第 9、10 批還會動到它們的註解、import 與規範裡的路徑。等十二批交完再開工，免得兩邊撞；跟 exec-real 同一條線，先做它。

## 例子（施工做完後）

今天使用者貼的那則，掛著 `~/aos/mnt` 時會變成：

```
[from /home/guanyu/aos/mnt/guanyu/ops] [mail] 1 new: #21 DONE from /home/guanyu/aos/mnt/guanyu/ops [se-all-zero-hz]: … Read: mail show <n> …
```

沒掛、沒設、或在 `--ns` 籠子裡看不到掛載時，跟現在一字不差。

## 分檔

| 檔 | 內容 |
|---|---|
| [01-通知怎麼組的](01-通知怎麼組的.md) | 誰組出這一行、每段路徑從哪來、哪些只是看的、哪些拿來當位址 |
| [02-mnt是什麼](02-mnt是什麼.md) | aos-mount／p9ft、路徑對照、實測、沒掛時 |
| [03-方案](03-方案.md) | 五種做法比一比：回信、跨樹、`--ns`、wca |
| [04-推薦與施工](04-推薦與施工.md) | 推薦的做法、改哪些檔與規範、邊緣狀況、驗法、排在哪 |
| [05-待裁](05-待裁.md) | 九題，12-17 全照建議裁了；選項留著當紀錄 |
