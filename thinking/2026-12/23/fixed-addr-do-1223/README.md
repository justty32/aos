fixed-addr-do-1223：固定位址裁定的兩題做完了——兩棵暫存樹同名門牌各叫到自己的、拿掉一塊不會跑去另一棵（題 4 甲），`~/aos/mnt` 多一個 `@srv` 小夾（題 5 甲）；換版重掛後才看得到。

# fixed-addr-do-1223：兩棵樹的試驗與掛載裡的 srv

← [12-23](../README.md)｜上一步：[fixed-addr-1223](../fixed-addr-1223/給他看.md)、[srv-self-1223](../srv-self-1223/README.md)

依據：他 12-23 晚選項框「甲 兩棵暫存樹」「甲 要，多一個小夾」。opus 帶隊、審；sonnet 寫與跑測試。

## 題 4：兩棵暫存樹

已有的測試蓋到的：`p-srv-self` 的 `inside-instance-own-top`（樹裡的樹，門牌掛在自己那棵的頂上，不掛到外面那棵）；`aos-srv` 的 `miss-check`（沒有的門牌 `check` 說缺了）。沒蓋到的：兩棵分開的樹、同一個角色、同一份步驟各得各的答案；拿掉一棵的門牌之後，那棵失敗、另一棵一次都沒被叫到。補成 `proto9/test/misc/p-srv-two.sh`（`audit-misc` 會跑到）。

結果（暫存安裝，假模型）：

- 兩棵樹 a、b 各跑同一段步驟：起一個 llm proc、給角色 `api-local`、經門牌叫一次、再讓一隻 agent 經門牌問一次。a 答 `answer from a`，b 答 `answer from b`；兩塊門牌都是相對連結，各指自己那棵。
- 拿掉 b 的門牌，兩種拿法（`kernel srv --rm`；給回角色後 `kernel kill` 服務）結果一樣：b 的呼叫退 127，說 `…/b/r/kernel/srv/api-local takes no requests now (no .sock, no .in/.out there)…`；b 的 agent 也說同一句；a 的假模型每被叫一次記一行，前後行數不變；之後再叫 a，答 a、多一行。
- 17 項全過；把「a 還答 a」改成要它答 b，那兩項就不過（試過再改回）。

## 題 5：計畫（動手前寫的）

1. 放哪：根那一層的節點夾（`--view normal` 時就是掛載點本身；多個頂層夾時是每個夾的第一層）多一個列得出來的 `@srv`，真的 `<根>/kernel/srv` 是夾時才有；名字是 `@` 加上 `AOS_SRV` 的最後一段，夾的位置從 `aos_srv.place()` 拿，不另寫一份。
2. 放什麼：連結，不放節點。`@srv/<角色> -> <根>/kernel/srv/<角色>`（照拼出來的路徑、不解開，跟 `@real` 一樣），另有 `@srv/@real -> <根>/kernel/srv`，讓它也是一個替身夾：`aos req ~/aos/mnt/@srv/api-proxy …`、`mail send --to` 換成真路徑時得到的是門牌本身。
3. 程式：`proto9/tool/p9ft/tree.py` 在根節點的 `entries`、`lookup`、`folder` 多這一種小夾（跟面向夾同一種：名字對連結），清單跟著節點快取；`p9ft` 啟動時拿位置交給 `Tree`；`--help` 加一句。
4. 規範與文件：`proto9/spec/base/real.md` 那句 p9ft 改成連 `@srv` 也是替身夾；p9ft 的 README「看到的是什麼」加一條；09「`~/aos/mnt` 看不到這個夾」改掉。
5. 測試：`aos-srv` 的 `mount-no-links` 改成 `@srv` 列得出來、連結指的跟 `kernel/srv` 一樣、經它 `state` 答得出來、子節點夾裡沒有；`ns-box`、`stub-view`、`p-p9ft-sock` 照跑看沒被帶壞。

## 題 5：做了什麼

- `@srv` 在最上層節點夾（`--view normal` 就是掛載點本身），真的 `<根>/kernel/srv` 是夾時才有；裡面只有連結，加 `@real`。子節點夾裡沒有，跟篩法無關。清單跟著 `--cache` 更新。
- 計畫外多改一處：`aos-mount` 起 p9ft 時清掉所有 `AOS_*`，`AOS_SRV` 到不了；現在只放行這一個（相對路徑，不會讓 `aos-shutdown` 把 p9ft 當成留下來的 proc）。
- 規範：`proto9/spec/base/real.md` 那句改成 `@srv` 也是替身夾。文件：p9ft 的「看到的是什麼」一條、09 那句。
- 測試：`aos-srv` 的 `mount-no-links` 換成六項 `mount-srv-*`；拿沒改的安裝跑，五項不過（只有「子節點夾沒有」那項本來就過）。

## 沒做的與要注意的

- 活樹的 `~/aos/mnt` 要等窗口換版、重掛才有 `@srv`；這條線沒碰活樹。
- `AOS_SRV` 最後一段若叫 `real`、`state`，會跟 `@real`、`@state` 撞名；沒加防，現在沒人這樣設。
- p9ft README 本來就超過人讀 README 的 4 KB，這次多一條後拆成 README 加 `docs/` 三份，段落原文照搬。
- 全套測試沒跑，只跑了 `aos-srv`、`ns-box`、`stub-view`、`p-p9ft-sock`、`p-empty-words`、`p-srv-two`。
