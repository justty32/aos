hr9-mail-lang-1224：已經結束的幫手寄的信，執事也會請翻譯員翻了；標準檔要一個不認得的語言會被擋下並說認得哪些，語言可以自己加；測試寫好了，還沒跑。

← [2026-12-24](../README.md)｜從 [hardrules-1224](../hardrules-1224/README.md) 施工計畫第 9 條（B13 B22）來

## 他的話

「乙 十條照順序全做」；「四條線現在派，測試交給 Duet」；「以後都不要寫死，就用預設」。這台機器今天不跑測試，所以下面全部只靠讀。

## 改了什麼

| 以前 | 現在 |
|---|---|
| 寄信的人現在沒在跑，`mail_translate` 就不翻，還說可疑 | 只看它的根在不在這棵樹裡；結束了、夾刪了都翻。`translate.json` 的 `from` 寫 `any`，樹外的也翻 |
| 執事一定要直接在使用者節點底下 | `translate.json` 的 `user` 可以指別的節點 |
| 標準檔 `lang.need` 寫 `zh` 以外的，收下但沒作用 | 不認得就整份檔算壞的，訊息列出認得的 |
| 只認得中文 | `standard.json` 的 `langs`，出廠只有 `zh`，自己的檔可以加；翻譯員跟著翻成那個語言（`translate.json` 的 `lang` 可另外指定） |
| 執事那幾句給人看的中文只能改安裝 | 執事夾裡的 `butler-words.json` 一鍵一鍵蓋過 |
| wca 的 `--keep` 只對壓縮那一趟有效 | 換新對話時，舊的那段也留在頁面上 |

規範：`attention/standard.md`「The language rule」、`attention/butler.md`「Whose letters are translated」、`attention/impl.md`「The butler's own files」、`wca/main-session.md`「Old conversations are not kept」。

## 既有的會怎樣

- 沒寫自己的標準檔、`translate.json` 的：只多翻了結束的幫手與樹根自己的信。活樹上（唯讀找過）沒找到這兩種檔。
- **已經在跑的執事**：它自己那份 `agent/system.md` 還寫「不是跑著的 agent 就可疑」，會照舊把結束的幫手的信當可疑、不叫翻譯。裝好後要 `src merge` 或手改那一格。
- 標準檔的 `lang` 寫錯（不認得的語言、`share` 不是 0 到 1、不認得的鍵）：以前沒事，現在 `ask`、`notify`、`next` 都退 1，直到改好；寄來的信仍收進隊伍。
- 標準檔壞掉時不翻譯，以前照翻成中文。
- 原本就寫了 `--keep` 的 wca：舊對話開始留在頁面上，算進 W 的上限（預設 8 段）；滿了 W 就不開新的（退 5），要人手動清。

## 自己選了什麼（沒問他，都能改）

- 新鍵的名字：`langs`（`name`、`letters`、`write`）、`translate.json` 的 `user`、`from`、`lang`。
- 認語言只看字母，不看意思：英文和法文分不出來。
- `any` 要配沒有工具的翻譯員：只寫明，程式不檢查。
- 不認得的語言放在讀標準檔時擋，跟不認得的鍵一樣，不是等到收題才擋。

## 沒做

- B13 的最後一段：沒有信箱的腳本問了，`listen` 斷掉以後答的，仍然寄不到、題留著。要改「答案怎麼送」（`attention_user.py`），不在這列的檔裡。
- 出廠的執事提示仍是寫給讀中文的人；讀別的語言的要自己改提示與那幾句字。
- `terms`（外語字數）照舊把中文以外都算外語；跟算花費有關，沒動。注意力上限沒動。
- 換語言前翻好存著的不重翻。

## For Duet

跑 `proto9/test/run <home>` 的 `audit-misc`；單獨跑：`bash proto9/test/misc/p-mail-lang.sh <home> ~/aos/scratch/<夾>/mail-lang`，`p-wca-keep.sh` 同樣（第二個參數最後一段分別是 `mail-lang`、`wca-keep`）。兩支都不起 aos。

| 測試 | 要看到 | 不過最可能是 |
|---|---|---|
| `p-mail-lang` 前半（標準） | 0 fail；不認得的語言退 1、印 `known: zh`；中文照舊過、英文照舊退 | `attention_std.langs_why` 或 `attention_lang.count_units` |
| `p-mail-lang` 後半（翻譯） | 結束的、夾不在的、樹根的都翻；樹外的不翻、沒問翻譯員 | `butlerio.in_tree`、`mailtranslate.language`；若差在 `tree/worker`，是工作夾路徑裡有 `kernel/procs` |
| `p-wca-keep` | `--new` 那次帶 `--keep`，接著送的不帶 | `wcllmsession.send`，或假的回覆形狀不對 |
| 任一支印 `the script ran to its end` 失敗 | 不該出現 | 測試自己中途壞了，看它下面的 traceback |

舊程式上，`p-mail-lang` 會中途停（沒有 `lang_entry`），`p-wca-keep` 的「with keep the --new send has --keep」不過。

最可能被碰壞的舊測試：`p-attention`（用到 `other_units`、壞掉的標準檔）、`p-me`、`p-meweb`、`p-user-door`、`p-user-node`、`llm-help`（`--keep` 那行說明改了字）、`compact-hold`（wca 那幾項）、`fit`，與 `spec/agent/attention/test/standard.sh`。

## 怎麼驗的

只有語法檢查、`end-check`、讀。冷審一輪（沒看過過程的 agent）：中文的算法新舊逐種輸入對過，結果一樣，只有訊息裡的百分比可能差 1。它抓到的補了：空的 `need` 與拼錯的鍵不再默默放過、執事自己的字填不進去時退回出廠那句、規範與說明缺的幾句。補過的地方沒有再審一輪。
