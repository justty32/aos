線 p9-tools-1210 給協調者的回報：proto9 出廠工具補讀文字檔、列夾、寫檔三支（使用者原話第 359 段「1.補。2.不給。3.都不要步數上限。」）。

# p9-tools-1210 回報（2026-12-10，公司 WSL）

**結論：三支做好了，也測過。** 寫檔只准寫在 agent 的 cwd 底下，連結每一跳都驗；讀與列不限地方，但最多等 15 秒。用 luna、只靠出廠工具重做探路的「乙」，叫模型 4 次就做對了。沒做跑指令的工具，也沒加步數上限。

## 1. 交了什麼

分兩筆交，因為 `install/` 那幾個檔當時 wca 線（p9-wca-1210）還沒交，不能夾帶它的改動：

- `83220d97c`：工具包本體、測試、`tool/README.md`，以及 eca 的 system 那行和使用指南。
- 第二筆：`install/test.sh`、`install/README.md`、`install/install`（只改註解）、`proto9/README.md` 那一列，加上這份回報。在 wca 交了 `7fa234bad` 之後才交。

三支都在 `proto9/tool/base/`，共用的 Python 在 `proto9/tool/lib/aostool/`：`fsguard.py` 100 行、`readfile.py` 123 行、`listdir.py` 94 行、`writefile.py` 194 行。測試 `proto9/tool/test-files.sh` 108 行，是 `test.sh` 的第 4f 節。

| 工具 | 參數 | 上限 |
|---|---|---|
| `read_file` | `path`、`start`（從第幾行，1 起）、`lines`（最多幾行）、`max_bytes` | 一次預設 20000 bytes，最多 200000。印不完時最後一行是 `[more] lines 1 to 36 shown (99 of 13893 bytes); next: "start": 37` |
| `list_dir` | `path`（預設 `.`）、`depth`（往下幾層）、`offset`、`limit` | 一次 200 項；`depth` 最多 10；一次最多走 5000 項。超過時是 `[more] 0 to 199 of 850 shown; next: "offset": 200`（跟 json_ls 同一個樣子） |
| `write_file` | `path`、`content`、`mode`：`new`（預設）、`replace`、`append` | 沒有大小上限。缺的夾會自己建，回報裡寫出建了哪些 |

- **輸出**：`read_file` 原樣印出，不加行號；整份印得下時就是檔案本身。`list_dir` 一項一行，「名字 TAB 種類 TAB 細節」：檔帶大小，連結帶指到哪、那裡是什麼。第一行是 `[folder] ft (/abs/ft), N entries`，給相對路徑時會帶上絕對路徑，模型就知道 cwd 在哪。
- **錯誤**：一行 `<工具>: error: <代號> <原因>`，退 1，原因都寫了下一步該怎麼做：
  - 讀檔、列夾共有：`FileMissing`（叫模型去 list_dir 最近一個還在的上層夾）、`NoPermission`、`TimedOut`（等了 15 秒，檔案系統沒回）。
  - `read_file`：`IsFolder`（給的是夾，叫它改用 list_dir）、`NotText`（前 8192 bytes 裡有 NUL）、`NotAFile`（fifo、裝置一律不開）、`StartPastEnd`（告訴它檔案共幾行）。不是合法 UTF-8 的照印，壞的 byte 換成 U+FFFD，再多一行 `[note]`。空檔印 `[empty]`。
  - `list_dir`：`NotAFolder`（給的是檔，叫它改用 read_file）。
  - `write_file`：`OutsideCwd`（訊息裡寫出 cwd；是經過連結出去的，會寫出是哪個連結）、`LinkOutside`、`LinkLoop`、`OwnBody`、`Exists`（叫它改用 replace 或 append）、`IsFolder`、`NotAFolder`、`NotAFile`、`HardLinked`。
- **寫檔怎麼擋**：不比字串前綴。從 cwd 開一個夾的 fd，路徑一段一段往下走，每段都用 `O_NOFOLLOW` 開；遇到連結就自己讀出它指到哪，接回去再走，所以每一跳都會驗。`..` 退到 cwd 上面、絕對路徑不在 cwd 底下、連結指出去，都會擋；連結可以是相對的、絕對的、連結套連結，或最後一段本身就是連結。每次寫之前先空走一遍，全部過了才真的建夾、寫檔，所以被擋的那次不會留下半個夾。做法參考了 p9ft `disk.py`，但是另外寫的，沒有 import 它。
- **安裝那邊跟上**：`install/test.sh` 從七支改成十支（2.17、2.20、2.24、6.3、6.7）。`install/README.md`、`install/install` 的註解、`proto9/README.md` 那一列也跟著改。eca 的 system 那行多列了三支（加上「writes only under your cwd」），system 加 `doc/agent.md` 共 2932 bytes，仍在 3 KB 以內。使用指南裡的「七支工具」改成十支，表上加了三列。安裝程式本身不用改，它本來就把 `tool/base/` 整夾裝進去，eca 也是整夾連過去。

## 2. 測試

- 乾淨複本（第一筆前用 `6b709ddc9`，第二筆前用 `7fa234bad`；都是 `git archive` 出 `proto9` 再蓋上還沒交的改動，不含 `__pycache__`）：
  - `proto9/tool/test.sh`：兩次都是 189／0（原本 113，加上三支在第 2 節的 9 項和第 4f 節的 67 項）。第 4f 節 67 項：
    - 每種讀法和每種錯。
    - 寫檔被擋的 14 種逃法，事後確認外面的夾什麼都沒多、什麼都沒改。
    - 硬連結。
    - `OwnBody`。
    - 限時（把 LIMIT 改成 1 秒，讓它跑一個永遠不回的工作）。
    - 經 alice（`--cwd`）、bob（沒給 `--cwd`）、假模型叫。
  - p9ft 那段另外算：107／0。
- `proto9/experiments/agent-1207/run.sh`：在 `6b709ddc9` 的複本上 1847／0、在 `7fa234bad` 的複本上也是 1847／0（原型沒改，照任務書跑一遍）。
- `proto9/install/test.sh`：在 `7fa234bad` 的複本加上第二筆的改動：141／0。第一筆交出去到第二筆交之前，HEAD 的 `install/test.sh` 會有 5 項還寫著七支（2.17、2.20、2.24、6.3、6.7），第二筆交了就對上。
- **真模型**：做了，`chatgpt-gpt-6-luna`。worker 只掛 `tool/base` 十支，cwd 是一個只放 `fruits.txt` 的夾，交代的就是探路「乙」那句話。它依序叫了 `list_dir .` → `read_file fruits.txt` → `write_file fruits-sorted.txt`，最後回答「8 lines」。寫出來的檔跟 `sort -u` 的結果一字不差。叫模型 4 次（另外打了 1 次 `/health/liveliness` 確認 proxy 在），約 16 秒，輸入 11165 token、輸出 145 token。沒碰到 401 或 429。用的樹在 `$HOME/.aos/scratch/tools1210/real/`，行程都已收掉。

## 3. 替使用者定的事

1. **「agent 自己的工作夾」就是 agent 這個 proc 的 cwd。** 規範寫得很明確：agent・執行中的本體第28條「proto8的工作夾（ws、AOS_WS）不搬，用proc的cwd就好」，工具也在 proc 的 cwd 跑。所以 write_file 寫的是叫工具時那一刻的 cwd 底下；`X cwd set` 換過，就跟著換。
2. **不寫進 agent 自己的本體夾（`AOS_AGENT_SELF`）。** 沒給 `--cwd` 起的 agent，cwd 就是本體夾（kernel 第5條），那裡放著它的狀態（history、`.sock`、`agent/tools`…），寫壞了它自己就壞了。這種 agent 叫 write_file 一律回 `OwnBody`，並告訴它去要一個工作夾。這條是使用者沒說的限制，列成第 4 節第 1 題。
3. **預設不覆蓋已經有的檔**（`mode` 預設 `new`），要覆蓋就給 `replace`，要接在後面就給 `append`。理由：打雜工沒人盯著，蓋錯檔比多叫一次工具傷得重；錯誤訊息裡直接告訴它怎麼改。
4. **缺的夾自己建**：寫 `out/report.md` 時 `out/` 不在很常見；建了哪些夾會寫在回報裡。
5. **讀與列不限地方**（使用者只限了寫），只防卡住：碰檔案系統的動作最多等 15 秒。`read_file` 只開一般檔，所以不會因為 fifo 等著有人來寫，也不會遇上 `/dev/zero` 這種讀不完的檔。探路時從 p9ft 掛載點讀是通的，這裡沒有另外擋掛載點。
6. **上限的數字**：讀檔一次 20000 bytes（探路用的也是這個數，luna 做得順），模型可以自己調高到 200000；列夾一次 200 項，跟 json_ls 一樣。
7. **`read_file` 不加行號**：打雜工常會把讀到的內容改一改再寫回去，加了行號容易混進檔裡。分頁靠 `[more]` 那行給的 `start` 接著讀。
8. **`list_dir` 也列點開頭的檔**：aos 的 `.exec`、`.aosm`、`.sock` 都有意義。`depth` 往下走時不進連結指的夾，免得繞圈。
9. **絕對路徑要「字面上」就在 cwd 底下才收。** 繞到 cwd 外面的連結、再從那裡指回 cwd 的路徑，一律擋。這是保守的做法，誤擋的時候模型改用相對路徑就好。
10. **硬連結**：`replace` 是先寫一個新檔，再改名蓋過去，別處硬連結著的那份不會被改到，檔案權限照舊。`append` 遇到有別的硬連結的檔會擋（`HardLinked`）。
11. **eca 照舊拿到全部出廠工具**，三支新的也有：安裝程式本來就把 `tool/base` 整夾連進 `src/eca-claude*` 的 `agent/tools`。這代表 eca 的 cwd（`aos9-up` 預設是 `$HOME`）底下它都寫得到；不過 eca 的畫面本來就是 Claude Code，它自己就寫得了檔，所以沒有多給它權限。列成第 4 節第 2 題。

## 4. 要使用者決定的事

**已裁**（原話第 360、361 段）：第 1 題甲、第 2 題甲（「都按推薦。」）、第 3 題甲（「算了，還是不擋好了。甲」），三題都照現在的做法，不用改程式。小毛病修第二件，見第 7 節。

1. **沒給工作夾的 agent，寫檔要不要一律擋？** 例子：`kernel exec` 沒帶 `--cwd` 起的 agent，cwd 就是它自己的本體夾，現在 write_file 一律回「OwnBody… Ask for a work folder」。選項：
   - 甲、照現在擋（**推薦**：本體夾裡是它自己的狀態，蓋掉 `.sock` 或 history，它自己就壞了）。
   - 乙、只擋本體夾裡已經有的檔，新檔可以寫。
   - 丙、不擋。
2. **eca（cwd 預設是 `$HOME`）也拿 write_file 嗎？** 例子：eca 叫 write_file 寫 `~/.zshrc`，現在用 `replace` 寫得進去。選項：
   - 甲、照舊給（**推薦**：eca 的畫面是 Claude Code，本來就寫得了檔，多這支沒有多給權限）。
   - 乙、eca 的 `agent/tools` 不連 write_file。
3. **讀要不要擋一小串祕密檔？** 例子：模型叫 read_file 讀 `~/.ssh/id_ed25519` 或某個 `.env`，內容會整份送到模型那邊。選項：
   - 甲、不擋（**推薦**，先跑一陣子看：全部 agent 跟使用者是同一個帳號，列一張擋名單也擋不乾淨）。
   - 乙、擋一小串明顯的（`~/.ssh`、`*.env`、`*key*`）。
   - 丙、讀也只准在 cwd 加幾個指定的夾。

## 5. 規範

- **規範不用改**：`proto9/spec/aos/` 裡沒有出廠工具的清單（安裝佈局第5條只說 `tool/<包>/<工具>/`，每支合 tooldef 就好），這三支也沒碰到任何一條。如果要把「工具寫檔只寫在 cwd 底下」定成通則，就是新的條文，要使用者先說。
- **探路報告的三個小毛病，對照規範的結果**：
  1. **mail_show 讀完就刪**：**規範就是這樣寫**。mail 第8條「預設讀完就沒；要留，帶--keep」，new_mail 通知那行也寫了「gone after reading; add --keep to keep it」。工具有 `keep` 參數，是模型沒用它。
  2. **mail_send 不能同時帶 to 和 re**：**規範有退路，工具沒接上**。mail 第7條寫：那封已經讀完不在了，`--re` 就找不到，「要回就用--to，"re"自己放進-j的JSON」。mail_send 這支工具的 `re` 只會轉成 `--re`，沒有辦法把 `"re"` 放進 JSON（就算同時給 `to` 和 `re`，也一樣走 `--re` 而失敗）。工具本身不在規範裡，所以算程式的缺。
  3. **做不到時 `agent ask` 也回 0**：**規範就是這樣寫**。agent 第2、5條：ask 的返回碼只看有沒有答到（0 是答到了，3 是收下了但還沒答完），不看事情做成沒有。做不到要寫在回答裡；信那一層有 FAILED 狀態和建議的 `not_done` 鍵（mail 第1條），但 ask 沒有對應的東西。

## 6. 沒做到、沒驗到的

- **真的會卡住的 FUSE 掛載沒測**：限時是用「把 LIMIT 改成 1 秒、跑一個永遠不回的工作」測的。真的卡在核心裡的那條執行緒收不回來，程式是直接 `os._exit`，不等它。
- 寫檔沒有對付「別的行程在同一時間把夾換成連結」的完整測試；每一段都用 `O_NOFOLLOW` 開在上一段的 fd 底下，照理已經擋住，但沒寫專門的競爭測試。
- cwd 本身是 `/` 的 agent，write_file 等於哪裡都寫得進去，沒有另外擋。

## 7. 追加：mail_send 補上「帶收件人，同時帶回哪一封」（原話第 360 段）

**做好了，也測過。** 探路時 luna 遇到的情況（mail_show 讀完信、信被刪，再用 `re` 回就失敗），現在有路可走，模型也會被告訴該怎麼走。

- **為什麼不是直接 `to`＋`re`**：信裡的 `"re"` 填的是原信的 `"id"`，也就是那封在寄件人信箱裡的號碼，跟它在自己信箱裡的號碼 `n` 不一樣（mail 第6條）。信不在了，工具就查不到它的 id。如果讓 `re` 跟著有沒有給 `to` 換意思，模型給錯數字時不會報錯，只會把錯的 id 默默寄出去。所以我另開一個參數（替使用者定的）：
  - `re`：意思不變，是信箱裡**還在**的那封的號碼，轉成 `--re`；可以再加 `to` 改寄到別處。
  - `re_id`（新參數）：那封**讀完不在了**的時候用，填它的 id（mail_show 印出的 `id:` 那行），而且一定要同時給 `to`（mail_show 印出的 `from:` 那行）。這就是 mail 第7條的退路：用 `--to` 寄，`"re"` 放進 `-j` 的 JSON。
  - 錯誤：`re` 和 `re_id` 同時給，或給了 `re_id` 沒給 `to`，都回 `ArgumentsBad`，並說明該怎麼給。
- **模型怎麼知道要改用 re_id**：用 `re` 回信、信卻已經不在時，工具會在 agent 的英文錯誤後面多印一行：`mail_send: a letter read without keep is gone: to answer it, give "to" (its "from:" line) and "re_id" (its "id:" line), as mail_show printed them, instead of "re"`。
- **說明也改了**：
  - mail_send 的說明改成：`Send a letter, or reply: re = a letter still in your mailbox; one already gone: to = its from, re_id = its id.`
  - mail_show 的說明多一句：要晚點回信，先記下 `from:` 和 `id:` 那兩行。
  - eca 的 `doc/agent.md` 信件那段改寫得更短。它跟 system 合計有 3 KB 上限（install/test.sh 2.22），現在是 816＋2242＝3058 bytes。
  - 使用指南、`tool/README.md` 也跟上。
- **順手修了**：write_file 回報的「1 bytes」改成「1 byte」。
- **測試**：`tool/test.sh` 加了 12 項，都用假模型。
  - 照手打：3.26b、3.26c，兩種參數錯。
  - 在跑著的 agent 上：4.38～4.47，依序是——
    - alice 寄一封 REQUEST，bob 用 mail_show 讀完它（沒 keep，信就沒了）。
    - bob 用 `re` 回，得到返回碼 4，外加那行提示。
    - bob 改用 `to`＋`re_id` 回，成功；alice 收到的信 `re` 指回她自己寄的那封，`re letter:` 那行也對得上。
    - `to`＋一個不存在的號碼，一樣得到那行提示。
    - 假模型自己叫 `to`＋`re_id` 回信，alice 收得到。
- **乾淨複本**（`aa3c8e3b2` 加上這次的改動）：`tool/test.sh` 201／0（p9ft 107／0）、`install/test.sh` 141／0、`agent-1207/run.sh` 1847／0。
- **沒動的**：mail_show 讀完就刪、`agent ask` 做不到也回 0，這兩件規範就是這樣寫，照使用者說的不動。

