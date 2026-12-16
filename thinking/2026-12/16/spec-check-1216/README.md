這份是 12-16 規範檢查器的筆記：檢查器放規範夾的哪裡（提案與使用者裁定）、第一批做了什麼、在兩棵樹跑的結果、我自己選的地方。

# spec-check-1216：規範的檢查器放哪、怎麼跑

← [12-16](../README.md)

依據：使用者 12-16（公司）問「檔名、大小、readme 的表、連結這些能用腳本查，檢查器怎麼放進規範夾？bin/、lib/？還是 .exec？」（轉述）。

## 使用者裁定（12-16 公司，窗口轉達）

- 方案一：檢查器就是那個夾的 `.exec`，單檔。
- 超過大小只印 `note:`，返回碼照樣 0。
- 新名字 `--same-as`、`note:` 可以。
- 中文樹不放 `.exec`。
- 現在做 `spec/.exec` 第一批；`impl/.exec` 是下一步。

## 當時的三個方案

1. 各夾的 `.exec`，單檔（選這個）：不加新名字，structure.md「會跑的」已經有這個位子；整夾抄走檢查器跟著走。一個檔只有 300 行，長大了照現成那句「大的留在夾外，`.exec` 用符號連結指過去」搬。
2. 放夾外，改寫 `proto9/tool/speccheck`：多大都行，但規範自己不會跑，規範與檢查器分兩處。
3. 規範夾裡開 bin/、lib/：多兩個保留名；`aos exec` 還是只認 `.exec`，同一個入口變兩個。

各領域怎麼分工：`spec/.exec <target>` 查「target 這個夾是不是照 spec/ 擺的」，base、proc、agent 都由它查。別的領域自己的 `.exec` 留給「target 是不是我的實作」；`impl/.exec` 之後查程式碼（300 行、200 字元、第一行一句話），`impl/py/.exec` 先叫上層再補 Python 的。

## 做了什麼

| 檔 | 改了什麼 |
|---|---|
| `proto9/spec-new/spec/.exec` | 新增。Python 單檔，292 行，最長一行 136 字元，只用標準庫，只讀 |
| `proto9/spec-new/spec/readme.md`、`spec-zh/spec/readme.md` | 表後面加「會跑的」一行（中文樹寫：這棵樹沒有，檢查器在英文樹） |
| `proto9/spec-new/spec/structure.md`、`spec-zh/spec/structure.md` | 「會跑的」加一句：檢查器的答法照 aos規範/base/iface 的「可執行檔」；spec/ 的檢查器，target 是一個規範夾 |

英文 structure.md 現在 8125 byte（上限 8192），沒有搬東西去細項檔；下次再加字就得拆。標題都沒動。還沒交 commit，日索引沒動。

## 怎麼跑

```
aos exec proto9/spec-new/spec proto9/spec-new                              整棵英文樹
aos exec proto9/spec-new/spec proto9/spec-new/base                         一個領域
aos exec proto9/spec-new/spec proto9/spec-zh --same-as proto9/spec-new     中文樹，順便跟英文樹比
proto9/spec-new/spec/.exec <target>                                        不經 aos，同一個檔
```

| 情況 | stdout | 返回碼 |
|---|---|---|
| 合 | 第一行 `ok`；後面可以有 `note:` 行 | 0 |
| 不合 | 一行一個原因：`<路徑>[:<行>]: <英文原因> (see "<標題>" in aos-spec/spec)`，路徑從 target 算 | 1 |
| 判不了（參數錯、target 不是夾） | `error: <原因>` | 2 |

stderr 不印。用法、答法、查哪些寫在 `.exec` 開頭的說明裡。

## 查什麼（第一批）

1. 大小（只提醒）：`readme.md` 4096 byte、其他 `.md` 8192 byte。
2. 檔名：`.md` 與夾的名字是小寫英文字、數字，用 `-` 接，字母開頭（`eca-a2a` 過，`01-foo` 不過）；夾不叫 `readme`、`index`、`usage`；沒有 `x.md` 與 `x/` 並存；每個夾有 `readme.md`，`main/` 相反、不能有。
3. readme 的表：夾裡每一樣（含 `.exec` 這種）都在 `## 夾裡有什麼` 或 index.md 裡點到；`main/` 裡每個檔在上一層的表有連結；有 index.md 時 readme 要連過去；`## 夾裡有什麼` 是 readme 最後一節。只有 readme.md 一個檔的夾沒有這一節不算錯。
4. 連結：指到的檔在；只連同夾、上一層、下一層。程式碼區塊與 `` ` `` 裡的不看，網址與 `#錨點` 不看。
5. 骨架：第一行是一句話；`#` 只有一個、而且是第一個標題；有 `←` 那行，只有一個連結、指對地方；沒有 `#####`；沒有 `1.` 清單；是 UTF-8。
6. `--same-as`：兩邊的檔與夾一樣（`.` 開頭的不比），每個 `.md` 的標題層級順序一樣。

## 跑的結果

- `spec-new`：`ok`，返回碼 0，沒有 `note:`。
- `spec-zh --same-as spec-new`：`ok`，返回碼 0。兩邊對調也是 `ok`。
- 子夾 `spec`、`base`、`proc/kernel`、`agent/mail`、`agent/main`、`impl`：都 `ok`。
- 經 repo 的 `proto9/aos/aos exec`（先 unset 全部 `AOS_*`）跑，結果一樣；不存在的 target 回 `error:`、返回碼 2。
- 加 readme 那一行之前只有一筆：`spec/readme.md: the contents do not list .exec`，是該報的。
- 規範的文字沒有查出毛病，所以除了上表四個檔沒有改別的。
- 反過來試：在暫存夾抄一份、故意弄壞十幾處（編號檔名、`usage/` 夾、沒 readme 的夾、`main/readme.md`、`hook.md` 與 `hook/` 並存、斷連結、跳兩層的連結、`#####`、`1.` 清單、少一個檔、標題層級改掉、超大檔、非 UTF-8），每一處都報了；超大那個只出 `note:`。

## 我自己選的

1. readme 的「會跑的」寫成表後面一行，不是表裡一列：別的 readme 都是這樣寫（「會跑的：沒有。」）。
2. 4 KB、8 KB 算成 4096、8192 byte。
3. 比提案多查的幾樣小的：每個夾要有 readme.md、`main/` 不能有、`main/` 的檔要在上一層的表裡、`## 夾裡有什麼` 是最後一節、有 index.md 就要連過去、`←` 那行指對地方、UTF-8。條文都有寫，現在兩棵樹全過。
4. 不是 `.md` 的檔（住在夾裡的小程式）不查檔名，只要求表裡列到。`.` 開頭的夾不進去看。
5. target 只收資料夾，不收單一檔。
6. 訊息裡引規範的寫法：`(see "Sizes" in aos-spec/spec)`，照 impl「註解講為什麼」提條文的寫法。
7. 英文 structure.md 那句引的標題是 "Executable file"（英文樹 base/iface 那條的標題，去掉 `(1)`）。

## 還沒做的

- `impl/.exec`、`impl/py/.exec`（下一步）。舊程式有 8 個檔超過 300 行、71 個檔有超長行，所以要能只查點名的檔。
- 第二批：條的標題一份規範內不重名、細項的鍵對得到一條（要先定「一、二、」怎麼去掉、鍵底下的子標題算不算鍵）；`aos規範/<路徑>` 與引的標題在不在；writing.md「不要這些寫法」的詞（只當提醒）。
- 留給人判的：哪段算主線、支線、細項；是不是照概念拆；是不是大白話；有沒有用到後面那份的概念；翻譯對不對。
- 沒有接進 `commit-request`；改規範的人交件前自己跑一次。
- 舊的 `proto9/tool/speccheck`（查版號、條號，只對凍結的 `proto9/iface` 有用）沒動。
