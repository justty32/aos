hr3-user-door-1224：問使用者的 agent 只拿到一扇「只能問」的門，不能替他回答；哪個 proc 是使用者節點、那裡誰在回話，由 kernel 的設定檔說。

依據：[hardrules-1224](../hardrules-1224/README.md) 的 B1、B2、B11；他 12-24「乙 十條照順序全做」、12-23「以後都不要寫死，就用預設」。

## 以前

- 問和答走同一個 sock：能問他的，也能替他回答。
- 問的時候報別人的名字也收，也看得到別人問題的答案。
- 使用者節點一定要叫 `user`，不然找到外層的使用者。
- 誰在節點上回答，信都寫「[from the user]」。

## 設計（fable 一輪，主持人改了三處）

- **門**：`aos req U attention door add --from <問的人的根>` 印出門的路徑 `U/attention/door/<名>`。門只收 `ask notify check listen status rm help`；身分由門定（根或它底下的），`listen`、`rm` 只碰自己的題目。清單把這個夾寫進 `ro`，`AOS_USER_KERNEL` 直接填門的路徑，原本的寫法和 `user_ask` 都不用改。
- **kernel 的設定** `K/kernel/user.json`：`{"node": …, "answers": …, "procs": {"<proc id>": {"node": …, "answers": …}}}`，每次起 proc 時讀，寫錯就不起。`procs` 那格贏過 `--env`，因為 `--env` 起了就不能改；這樣活著的 agent 改檔、停、起就好。
- **誰回話**：`answers` 寫 `user` 才是他本人；寫別的名字，信就說是那個名字、不是授權；沒寫時，最上層照舊是他，底下層的說「它的 kernel 沒說誰在這裡回話」。
- 主持人改的：`procs` 那格；`AOS_USER_ANSWERS` 不准從 `--env` 給；門先收完整份輸入才拿鎖（不然慢的人會卡住整個節點）。

## 做不到的：使用者節點放在 agent 自己的盒子裡

agent 帶 kernel、使用者節點在它底下時，節點跟 agent 在同一個盒子：它的程式改得到節點的檔、重起得了節點、寫得出假信。在節點裡加檢查沒有用，所以沒加，規範寫明不保證。要「只能問」，節點要由上一層的 kernel 起（放在盒子外），agent 只拿門。真的 haiku 試過兩種：放外面，答、看、動門都不行；放裡面，自己答得了自己。

信的 `from` 是寄的人自己說的；要確定是他答的，從門 `listen`。

## 既有的會怎樣

| 誰 | 差別 |
|---|---|
| 最上層的 `user`、執事、網頁、`aos-me` | 沒有；多了 `attention door`、`attention confirm` |
| 底下層的使用者節點 | 答案信不再寫「[from the user]」，改說它的 kernel 沒說誰回話；要照舊，上一層 kernel 的 `user.json` 寫 `"answers": "user"` |
| 有使用者節點可找的 agent | `agent status` 多一行 `user-node …` |
| `kernel exec --env AOS_USER_ANSWERS=…` | 不收 |
| 寄信到關著的 proc 底下的路徑 | 路徑靠連結跑到它的根外面時，不寄，並說原因（`mailput.py`） |

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪看、在哪改 |
|---|---|---|---|
| 使用者節點是哪個 | 沒設定檔就照舊 | 設樹的人 | `K/kernel/user.json`；`agent status` |
| 誰回話 | 最上層是他，底下層「沒說」 | 設樹的人 | 同上；`attention status`、`attention confirm` |
| 門的名字 | 根的最後一段加 8 碼 | 開門的人 | `door add --name`；`door ls` |
| 門收不收 `rm` | 收，只能收回自己的 | 還不能設 | |
| 一扇門的上限（輸入 256 KiB、10 秒、同時 32 通） | 固定的數 | 還不能設 | `attention_door.py` |

## 怎麼驗的

- 新測試 `proto9/test/misc/p-user-door.sh`（117 項）、`p-user-node.sh`（42 項）；舊程式上，`p-user-node` 只過 5 項。`p-attention` 79、`p-me` 117、`p-human` 22、`p-kernel-args` 18、`mail` 22、`pointer` 24、`ns/updoor` 201、`env-default` 4 都過。`p-meweb` 的 `view-outside-round` 偶爾不過（約十次三次；舊程式四次都過；最後兩次都過），看起來是測試自己搶時間，沒證實。
- 真的 haiku eca 關在真的盒子裡，擺法同他那條私人線：從門問得到；他在外面用 `aos-me -x` 答，信與 `listen` 都到；從門答被拒，節點的 sock 連不到，門的夾改不了；節點停了再起，agent 不用重起就能再問。
- 沒試：codex、pi、agy；真的執事與翻譯；全套測試；活樹。真的 haiku 那次在第二輪補洞之前。

## 冷審抓到、補了的

- 不收回覆的人、信箱故意卡住的人，會讓整個節點停住：回覆改成放開鎖才送，過期的信每扇門自己一條線寄。
- 把 `--from` 指到自己底下的連結，答案會寄到別人那裡：連出去的改寄給門的主人。
- 選項的字可以假裝成固定那段話：現在一律再包一層。
- 半個字元的標題會讓 `next` 壞掉；`detail` 可以拿來探外面有沒有某個檔；掛著不走的 `listen` 會塞滿門：都擋了。

第二輪冷審（只看補的地方）再補：

- `-t nan`、`-t inf` 不收；從門問的選項代號要是一行、200 字以內。
- 過期的信還沒寄節點就停了：記在題目上，起來再寄。
- 檢查完才換連結，答案仍會寄到別人那裡（300 次中 70 次）：改成看真正打開的那個夾。
- 門正在拆時進來的呼叫，不會再寫進去；節點存檔失敗，問的人仍收到回覆。

第三輪冷審（`review3.patch`，已套進程式、跑過；各有一支測試在 `p-user-door.sh`）：

- 只限 mem、cpu 的 proc 不算關起來，寄到它底下、靠連結通到外面的信不再被拒。
- 門拿掉時還在路上的那一題不再收。
- 節點剛起來就有呼叫進來時，到期的信只寄一封。

## 還開著

- 他自己按答時，對方的信箱若故意卡住，那次最多等約 20 秒，隊伍也跟著等。
- 複製（`aos-fork`）使用者節點或拿門的 agent 時，新的沒有 `procs` 那格，也用不了本尊的門；寫在規範，沒有自動做。
- 注意力上限照舊只警告不擋（HELD），所以關著的 agent 仍可以一直問。
