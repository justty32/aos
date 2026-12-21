線 decl-shell-1221：decl 改成預設 bash——一份 decl 可以是字串、陣列或物件；物件的 use／use-way／envs 都可不寫（預設 /usr/bin/bash、shell、不加），use-way 另收 stdin（原 inst 法）。

# decl-shell-1221

← [12-21](../README.md)｜上游 [decl-loosen-1221](../decl-loosen-1221/README.md)、[decl-require-1220](../../20/decl-require-1220/README.md)

## 他的原話（12-21 下午）

「decl那塊，感覺應該要改成默認用bash。然後decl.json的格式不限，可以是字串、陣列、物件。字串的話就是bash執行，陣列的話元素可以是字串或陣列或物件，物件的話就是之前說的那樣。然後仍建議是{"use":"/usr/bin/bash", "use-way":"shell"(或stdin), envs:{...}, requires:[...]}」

補：「use-way也默認用shell」「use/use-way/envs都可以不寫，默認就是這些」

## 「之前說的那樣」

12-20 decl-require-1220 第 8 條（他的話）：「decl那邊幫我加個use_way，可以是"use_way":"shell"，這樣use可以寫成"use":"./bin/bash"，這樣requires的元素就可以是字串或字串陣列，他就是用/bin/bash "..."的方式去跑。」

現行物件（proto9/spec/base/decl.md「One decl file」）：`{"requires": [...], "use": ..., "use_way": "shell" 或不寫, "envs": {...}}`。不寫 `use_way` 是 inst 法（每條 require 當一行 JSON 從 stdin 給 `use`，預設 `aos-inst`）；shell 法 `use` 預設 `/bin/sh`。

## 定了什麼

- 一份 decl（decl 檔的內容，或陣列裡的一項）是三種之一：
  - 字串：一條 bash 指令，照 `/usr/bin/bash -c <字串>` 跑，算必要。
  - 陣列：每個元素又是一份 decl（字串、陣列、物件）。照順序全部跑；一項不過就記這項不過，後面的照跑，不像 `set -e` 停下。理由：規範本來就是「每條 require 各跑各的、必要的全過才算符合」（多份 decl 檔也是一份壞了其他照跑），讀的人要看到全部結果；照現有規範走，不另起慣例。
  - 物件：就是現行的那種，`requires` 必有（可空）；`use`、`use-way`、`envs` 都可不寫。
- 預設：`use` = `/usr/bin/bash`、`use-way` = `shell`、`envs` = 不加東西。
- `use-way` 收 `"shell"` 與 `"stdin"`。`stdin` 就是原來的 inst 法；這時沒寫 `use` 用檢查器附的 `aos-inst`（餵 JSON 給 bash 沒有意義，照原行為）。
- 鍵名：他建議 `use-way`；現有檔都寫 `use_way`。兩個都收、意思一樣；兩個同時出現而值不同＝壞的那一項。規範寫 `use-way` 為建議寫法。現有檔不改拼法。
- 原來不寫 `use_way` 的 41 份 inst 法檔（全在各 spec 夾的 `test/`）：預設改成 shell 後它們會被誤讀，所以補上 `"use_way": "stdin"`。這是唯一要改的既有檔。
- 選用不變：只有 stdin 法的 inst 物件能帶 `"optional": true`；字串一律必要。
- 回報的位置照 JSON Pointer：物件 `檔#/requires/i`（跟現在一樣），陣列裡的 `檔#/2/requires/0`、字串 `檔#/1`。
- 壞的一項（不是三種之一、物件的鍵不對）只算那一項壞，同一份檔其他項照跑。

## 他補的兩句（12-21 下午，經 alt 轉）

「use-way也默認用shell」「use/use-way/envs都可以不寫，默認就是這些」

## 做了什麼

- 規範：base/decl.md（一份 decl＝字串、陣列、物件；預設 bash、shell、不加 envs；建議的物件；`use-way` 與舊拼法 `use_way` 都收；「Inst way」改名「Stdin way」）、decl-detail.md（壞的是那一項、不是整份；位置用 JSON Pointer）、spec/writing-decl.md（選用寫在 stdin 法）、handbook/decl.md。
- 41 份原本沒寫 `use_way` 的 inst 法檔（全在各 spec 夾的 `test/`）補 `"use_way": "stdin"`，只多這一個鍵。
- 檢查器 proto9/test/decl/checker/decl-check：遞迴讀字串、陣列、物件；壞的一項印 `fail <檔>#<pointer> bad file: …`、其他照跑；shell 法預設 `/usr/bin/bash`。check-build.sh、check.sh 加五格（字串、陣列中間不過、物件不寫 use 用 `[[ ]]`、`use-way: stdin`、兩種拼法打架）並把舊的 inst 夾具補 stdin；p-decl.sh f1、f3 補 stdin。test/README 那列 inst way 改 stdin way（檔已在 12 KB 上限，沒再加字）。

## 怎麼驗

暫存複本（--overlay-changed）跑 `test/run --only check fit-test audit-misc`：check 43、fit-test 294、audit-misc 262 全過（p-decl 在 audit-misc 裡，f1、f3、f12 都過）；新五格都過。end-check 對本線的檔沒有問題。scratch 已收、沒留行程。

## 誰做的

sol3 寫規範（退回一次改兩處：detail「report 是 runner 自己的事」照原樣放回、位置那句改講位置；`$ref` 也可代一整項）；sol4 寫檢查器與測試（opus 逐行審，沒多改）；sonnet 插 41 份的鍵、在 scratch 跑測試；opus 帶隊、審。
