tree-tools-1223：整理活樹的兩支工具做好了：`aos-refs` 查誰寫著一個 proc 的舊路徑並改掉 llm 行與連結，`aos-mv` 一行把 proc 搬到別的 kernel 或改名；計畫裡沒跑過的 `--staging` 順序跑過了，成立。

# tree-tools-1223：aos-refs 與 aos-mv

← [12-23](../README.md)｜計畫：[tree-tidy-1223](../tree-tidy-1223/README.md) 的第 1、2 步

依據：他 12-23「都照順序來，能多派就多派」「以後都不要寫死，就用預設」。opus 帶隊審，兩隻 sonnet 寫。

## 怎麼用

```sh
wf/tools/aos-refs OLD                       # 只看：誰寫著 OLD；加 --to NEW 看會改成什麼，再加 --do 才改
wf/tools/aos-mv --dry --stop OLD NEW        # 只看：檢查、印出整個搬移的 sh 腳本（可寄給另一台照做）
wf/tools/aos-mv --stop OLD NEW              # 真搬；搬回來是 aos-mv --stop NEW OLD
```

手工清單在 [dev-env/09](../../../../AGENTS/skills/reorganize-live-tree/SKILL.md)（計畫寫 07，那個號碼已被換版用掉）。根、樹外要看的地方、暫時的名字都是可以蓋掉的預設值。

## `--staging` 的順序

成立，照計畫的順序做，沒有改。先手跑兩次，再寫成測試：

- 停 `a`、在新 kernel 占一個 staging 空位、把夾改名過去、拿掉舊的那筆、改成正式名字、啟動。夾是同一個（inode 相同），歷史、鐘、env、log 都在。
- 搬的同時一直寄信：手跑 159 封被收下、159 封都在；測試 135 封收下、135 封都在、每封一次。夾改名到正式名字之間寄的信，寄的人會看到「not sent」，不會以為寄到了。
- 占位的那筆不能被啟動，也不收信。
- 中途斷：占位後、改名後（整棵樹關掉再開）、拿掉舊的後、改成正式名字後各斷一次，同一行再跑就接完。接完不自動啟動，只印啟動那行，因為它不知道原本是不是在跑。

## 測試

`proto9/test/run <home> --only aos-refs aos-mv`。活樹只用 `aos-refs` 讀過兩次，不到一秒；沒有在活樹搬過、改過。

## 審查後的修正

review-1223 的 R30：`aos-refs --root ""`（變數沒設好就會這樣）被當成沒給，退回預設的活樹，加了 `--do` 會真的改。現在兩支工具的選項，值是空的或以 `-` 開頭一律拒絕（結束碼 2，什麼都不動），`AOS_HOME`、`AOS_REFS*` 設了卻是空的也一樣；`--outside` 要表示「都不看」改寫 `none`。`aos-mv` 另外拒絕不是正常秒數的 `--wait`、`--timer-margin`（`nan` 原本會讓鐘的檢查失效），並在動手前先試跑一次 `aos-refs`，選項有錯不會等到搬完才發現。

## 剩下

- 沒測到：真的 CLI 與開著的畫面被 `--close-screen` 關掉、`--wait` 等到、有人在排隊的 eca-kernel、兩個 kernel 的 `ns.json` 不同、改名失敗、改名後發現有東西活著、Windows。
- 舊夾已不在、新名字已在時，`aos-mv` 當成「搬好了、只差改指向」；OLD 打錯字也會走到這裡，但只會去改寫著那個錯字路徑的地方。
- 樹外 repo 的文件只列不改，常見的名字（如 `eca-kernel`）會多列一些範例路徑，所以 `aos-mv` 搬成功也常以 1 結束，最後一行說剩什麼。
- 計畫的第 3 到 5 步（固定連結、llm 行改寫連結、規範）等他定，沒做。
