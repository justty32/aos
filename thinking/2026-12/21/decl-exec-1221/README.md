線 decl-exec-1221：decl 的位置可以放可執行檔——`Y/decl`（或 `Y/.decl`）是可執行檔就是一條必要的檢查；是資料夾就整棵往下走，`*.json` 照舊是 decl 檔、其他可執行檔各是一條檢查；`test/` 不變；要重裝才進活樹。

# decl-exec-1221

← [12-21](../README.md)｜上游 [decl-shell-1221](../decl-shell-1221/README.md)、[decl-loosen-1221](../decl-loosen-1221/README.md)

## 他的原話（12-21 晚）

「然後decl這塊我又有新想法了：先前是說decl.json > decl/ > .decl.json > .decl/，這次我要在最前面加上decl，也就是非資料夾，且可執行的檔案，那麼在給予了AOS_OBJ和AOS_SPEC的狀況下，其退出碼必須是0，若是資料夾，則資料夾中所有可執行檔案也必須如此。這可以和json規則共存。然後可以遞迴，也就是資料夾內可以有資料夾。」

緊接著補的一句（沒另外要做事，只是方向）：

「這種情況下，proto9/spec/底下的各部分，他們的decl至少比較好懂。等我把成本這塊想好後，decl作爲可以exec的目標，也可以設定這個。」

## 怎麼讀（窗口照慣例定，不再問他）

- `Y/decl` 是一般可執行檔（連結跟到底）：一條必要的「executable check」。不給參數跑；環境＝呼叫者的環境、`AOS_OBJ`、`AOS_SPEC`、兩個保留名（`AOS_DECL_CHECKER`、`AOS_DECL_BUSY`），沒有 envs 那層；stdin `/dev/null`、自己的行程群組、跟 shell require 一樣 2000 ms 與 TERM／0.5 s／KILL；退 0 就過，別的都不看。永遠是必要的。
- `Y/decl` 是資料夾：裡面每個可執行的一般檔各是一條檢查，`*.json` 照舊是 decl 檔（共存）；`.json` 不管有沒有 x 位元一律當 decl 檔讀、不執行；其他不可執行的檔不理（資料、小工具）；`.` 開頭的檔與夾跳過。
- 遞迴：子資料夾也進去（以前跳過）。順序：整棵的檔按「相對那個資料夾的路徑」逐位元組排（`a.json`、`b`、`sub/c.json`、`sub/d`、`z`）。
- 連結：`Y/decl`、`Y/.decl` 本身跟到底（連到夾＝資料夾位置，連到可執行檔＝一條檢查）；夾裡連到一般檔的照那個檔算（用連結的名字），連到夾的與斷的跳過，所以只進真的子夾、不會繞圈。照 decl-detail 原本「連到夾的跳過」與 main-detail「可執行檔」的定義延伸，不另起慣例。`Y/decl` 是沒有 x 位元的一般檔＝不理。
- `.decl` 檔或 `.decl/` 夾同樣。
- 位置順序：他說的是 decl.json > decl/ > …；但每個位置都讀、全部必要的都要過，順序只影響輸出，所以照規範原本的順序，`decl`（檔或夾）放第一格：`Y/decl  Y/decl.json  Y/.decl  Y/.decl.json`，仍是「四個位置」。
- `Y/test/` 不變：只讀最上層的 `test/*.json`，子夾與其他檔（就算可執行）不讀不跑——那些是 json require 叫的小腳本（例如 proto9/spec/base/test）。
- 符合：每個位置的每條必要 require 與每條 executable check 都過、沒有壞的檔或項；沒有 decl 檔也沒有 executable check 的夾不是規範。
- 他補的那句：executable check 就是一個單純的 exec 目標（不給參數、看退出碼），規範沒有寫任何會擋住日後給它設定（例如成本）的東西；成本現在不設計。

## 做了什麼

- 規範（英文）：base/decl.md 的「A spec folder」「Places of decl files」改寫、新增「Executable checks」、「Required and optional」與「Time limit」各補一句；為了留在 8 KB 內，把「Stdin way」本文與「aos-inst」整節照字搬到新頁 base/decl-stdin.md（照 structure.md 依概念拆 `<name>-<word>.md`），decl.md 留一句與連結，細節照規矩留在 decl-detail.md。decl-detail.md 的「Places of decl files」換成連結與排序的細節，新增「Executable checks」細節。base/index.md 改 decl.md 那列、加 decl-stdin.md 一列。spec/writing-decl.md「Where」補兩句：`decl/` 裡的可執行檔自己就是一條檢查，所以 require 叫的小腳本不放 `decl/`、放 `test/` 或四個位置外。spec/structure.md 的 `decl/` 那列補一句（檔在 8 KB 邊上，同列別處縮短）。手冊 install/handbook/decl.md「decl files」那段改寫，stdin way 的 Spec 連到 decl-stdin.md。
- 檢查器 proto9/test/decl/checker/decl-check：`decl`／`.decl` 是可執行檔就跑；是夾就整棵走（json 與可執行檔混排，逐位元組）；可執行檔照上面的環境跑 2000 ms，輸出 `ok <位置> exit 0`、`fail <位置> exit N`、`timeout 2000ms`、起不來 `fail <位置> not run 0ms could not start`，位置是相對 Y 的路徑、不帶 `#`；summary 的 files 算進可執行檔；`--test` 與 json 的行為不變。
- 測試：新檔 proto9/test/decl/check-exec.sh（12 格：單檔過／不過、夾裡混放＋巢狀＋不可執行的不理＋帶 x 的 .json 當 json＋點開頭跳過＋一條不過不擋別條、單一不可執行的 `decl`、逾時、起不來、四個位置一起、`.decl` 單檔、連結三種、`decl` 本身連到夾、`--test` 不跑 test/ 的可執行檔與子夾、`-v` 不印 sent）；check-build.sh 加夾具。既有夾具兩處跟著改：y-use 的 myuse、myuse2 原本放在 decl/ 裡且可執行，新規則下會被當檢查跑，搬到 y-use/bin/；y-order 的 `decl/dir.json/in.json` 原本示範「子夾跳過」，改成示範「進子夾」，另加 `.hdir/` 示範點開頭的夾跳過。test/README.md check 那列跟上（檔在 12 KB 上限，同列縮字，大小沒變大）。
- 查過：proto9 底下現有的 `decl/`、`.decl/` 夾裡沒有可執行檔、沒有子夾，也沒有叫 `decl` 的一般檔，所以既有的規範夾意思不變。

## 怎麼驗

見交件訊息（scratch 上 `proto9/test/run` 的結果）。end-check 對本線的檔 ok。

## 誰做的

檢查器與測試：sonnet（他「讓sol做吧」那句傳到之前已派出，做完才收）。規範與手冊：sol（家機活樹的 fsm sol，用 agent goal＋ask 派）；opus 帶隊、審 diff，退回 sol 順手改的 structure.md 三處無關字（巢狀夾命名表一列、兩句措辭），並把 decl.md 兩句命令句改回陳述句。
