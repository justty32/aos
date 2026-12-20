這份是 decl-require-1220 簡報的下半：他要的跟現在的差多遠、新格式碰到的邊界（只列事實）、照前例自己定掉的、留給 fable 與 astra 的未決題。

# decl-require-1220 / brief-2（下）

← [README](README.md)｜上半 [brief](brief.md)｜原話 [words](words.md)

## 4. 差多遠

- **誰描述誰反過來了。** v1：`X/.decl` 描述 X 自己的呼叫（calls），X 用 include 宣稱「我也是 Y」，名義式，宣稱了沒人驗。原話：spec 描述「某個物件」，`AOS_OBJ` 是被描述的那個，滿足了「就是這個」，不必宣稱，像 C++ concept 是結構式。規範樹那 4 份 decl.json 本來就是介面（Y）；proclib、agentdecl 寫進每個 X 的 `.decl` 是 X 自己的。
- **內容換了種類。** v1 是形狀（usage、args、stdin／stdout 型別、help、cost），靠問 X 的 `help` 比對。新的是可執行的檢查，跑了看結果；他明說不建議寫具體輸入輸出格式。
- **量。** v1：頂層 6 key、每條 12 欄、args 10 key、include 2 key、位址 4 種、發現 5 種，規範 6 頁 40 KB，程式 1313 行。新的：頂層 2 key＋兩個保留字。
- **沒地方放的。** v1 的 `calls` 現在有人讀：`aos call` 選側、`aos cost` 的 `cost`、`aos help` 的說明列、timer 的 usage／help（brief §2）。新格式沒有這些欄。
- **不衝突的。** 「不認得的 key 忽略」兩邊一樣；版號 `<名字>-x.y.z` 寫在夾名上，`AOS_SPEC` 指到夾，版號跟著走；「include 了沒做到自己承擔」在新格式裡變成「跑了就知道」。
- **他 12-19 的裁決裡跟新格式不再相干的**：鍵的第一個字限 plan9 操作、include 的 `at`、portable 標記（第 6 步）、從宣告產生 help（第 8 步）。是退場還是另找位置，他沒說。

## 5. 邊界（事實）

1. **在哪跑、什麼環境。** 現在跑元表：呼叫者全部環境＋`AOS_OBJ`、`AOS_OP`，cwd 不改，三個串流接呼叫者（`proto9/spec/base/main-detail.md:96-102`）。跑一般執行檔會拿掉繼承的 `AOS_OBJ`（同檔 104）。一條 require 多半是 `aos …` 或一般程式，照這條它拿不到 `AOS_OBJ`。kernel `--env` 也不准設 `AOS_OBJ`。
2. **副作用。** 現在 `aos decl` 不叫 X，`--check` 每級只問一次 `help`（`proto9/spec/base/cmd/decl-check.md:49`）。require 是任意指令，可能寫檔、起行程、花 token。C++ concept 不求值，沒有副作用。proto9 測試一律在 `~/aos/scratch/` 的暫存樹跑（`proto9/test/README.md:6-18`）。
3. **靜態與活的。** 4 份 decl.json 共 13 條（proc、timer、ext 各 4，req 1），全是 `req` 開頭，都要 X 在跑才答得了；X 沒跑 `--check` 退 126／127。現在規範說讀宣告不需要 X 在跑。`AOS_OBJ` 若是個 proc，「沒在跑」算不算「不是」，現在沒說法。
4. **會卡住。** 現在 `aos help` 等一側最多 2 秒、`aos cost` 最多 2 秒（`proto9/spec/base/impl.md:11,18`）。inst 有 `timeout_ms`。
5. **「X 也是 Y」。** v1 用 include；新格式沒有 include。Y 的檢查若要用到「是 Z」，現在沒有寫法；遞迴檢查會繞圈（v1 對 include 繞圈有規則，元表有 `AOS_MT_BUSY` 擋遞迴，`main-detail.md:111`）。`--claims` 現在列 include 鏈，新格式下要列什麼沒有對象。
6. **同一個物件多個視角。** layers-1219：同一個東西只挑某幾個介面看，像 Go struct 符合多個 interface，共通視角＝共識（`thinking/2026-12/19/layers-1219/README.md:13`）。結構式檢查天生合這個：一個 X 拿去跑幾份 spec 都行。但「X 是哪些東西」要一份份跑才知道，沒有清單。
7. **timer 的 70 條。** 形狀 8 條現在在 decl.json 的 calls；留規範的 49 條是散文（到點時間、名字不回收、失敗不重試、最多晚 1 秒…）。哪些能寫成 require、哪些只能留散文，沒人分過。「最多晚 1 秒」這類要時間、要跑著的才驗得了。
8. **檢查誰。** v1 `--check X` 只拿 X 自己的 .decl；新格式要兩樣（物件、spec）。`AOS_SPEC` 與 `AOS_OBJ` 都能被 `envs` 蓋，蓋掉之後檢查的是誰，要看誰設、誰蓋。
9. **directive 實作。** proto8 有 C++ 的 `aos-directive`；proto9 只有抄來的 `refpath.py`（位址解析，不換值）。proto9 自己的 `$AOS_xxx` 替換是另一套。
10. **inst 的 stdin／stdout 欄是檔路徑**，不是內容；他說的「不建議寫具體輸入輸出格式」是另一回事（不寫預期的內容）。

## 6. 照前例自己定的（不問他）

- **過不過**：退出碼 0 是過，其他都不過（Unix、`test`、`make check`）。全部都過才算是（concept 的 `&&`）。照寫的順序跑；跑到第一條不過就停還是全跑完報全部，是檢查程式自己的選擇。
- **字串陣列怎麼接**：直接接、中間不加東西，像 C 相鄰字串常值 `"a" "b"`、shell 的 `a"b"`。要空格、換行自己寫進去。
- **巢狀**：一條 require 是陣列時，那個陣列是 argv；argv 裡某一項是陣列時，那項是一個字、串起來。
- **cwd 沒寫**：照元表規則，用呼叫者的（`main-detail.md:100`）。
- **stdin 沒寫**：接空（`/dev/null`），像 cron、batch 這種無人的工作；檢查不該等人打字。
- **`AOS_SPEC` 指什麼**：指放 `decl.json` 的那個夾（介面＝規範樹裡一個夾，12-19 fable-3），不是指 decl.json 檔本身；夾名帶版號。
- **不認得的 key**：忽略，跟 v1 與 proto8 inst 一樣。`"decl": 1` 留著不違反他的格式。

## 7. 未決（前例給不出明顯答案的）

1. **require 能不能有副作用、在哪跑？** C++ concept 不求值；shell 指令一定會跑。只准讀的？在暫存樹跑？還是像 include 一樣「寫的人自己承擔」？
2. **要活行程才驗得了的怎麼算？** X 是 proc 但沒在跑：「不是」、「不知道」、還是先起它？
3. **v1 的 `calls` 去哪？** `aos call`、`aos cost`、`aos help`、timer 都在讀 usage／help／cost。換掉、另放一檔，還是兩份並存？跟第 8 步「從宣告產生 help」直接相關。
4. **`X/.decl` 還要不要？** 結構式下 X 不必宣稱；但 `--claims`、「X 是哪些東西」要不要有一份 X 自己寫的清單？若要，是不是就是 v1 的 include？
5. **「是 Z」怎麼寫進 Y？** 一條 require 去跑另一份 spec 的檢查算不算 include 的新樣子；繞圈怎麼擋。
6. **保留字被 `envs` 蓋掉的意義**：蓋 `AOS_OBJ` 是「檢查別的物件」，蓋 `AOS_SPEC` 是「借別份 spec 的檔」？以及跟「跑一般執行檔時拿掉 `AOS_OBJ`」的舊規則怎麼並存。
7. **directive 用哪一套？** proto8 的 `$env`／`$ref`／`$path`，proto9 的 `$AOS_xxx` 整字替換，還是兩者都要。
