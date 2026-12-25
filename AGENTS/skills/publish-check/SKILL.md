---
name: publish-check
description: 要給外人看的東西，交出去前自己驗
walked: 2026-11-14 thinking/2026-11/14/release-1114.md
---

# 要給外人看的東西，交出去前怎麼自己驗

← [AGENTS/library.md](../../library.md)｜工具見 [tools/doc-run](../../tools/normal/doc-run/README.md)、[tools/scan](../../tools/normal/scan/README.md)

寫給外人照打的文件、宣傳頁、要公開的檔案，交人之前自己先驗。

## 照字實跑文件：從頁面本身抽指令來測，不另寫測試腳本

寫給外人照著打的文件（開始用、README Quickstart、教學），要確定照抄就會通：

1. 用 [tools/doc-run](../../tools/normal/doc-run/README.md) 的 `run-doc.py PAGE.md REPO_URL OUT.sh`，把頁面裡的 ```` ```bash ````／```` ```sh ```` 區塊依序抽成一支腳本；`<REPO_URL>` 換成本機鏡像（`file://…`）。測的就是讀者會打的那幾行。
2. 在乾淨複本裡跑，清掉所有 `AOS_*`（用 bash 逐一 unset，同 [patch-and-commit「環境沒清會假綠」](../commit/port-patch.md)），`HOME` 指到暫存夾裡的空資料夾。
3. 跑完看三件事：輸出和頁面上寫的「預期」一致；暫存夾裡沒有留下行程（掃 `/proc/*/cwd`）；`HOME` 底下多了什麼，拿來對頁面上「會寫哪裡」那句。
4. 給讀者看的預期輸出放 ```` ```text ```` 區塊，不會被抽到，指令和預期輸出可以放一起。只想展示、不想被執行的指令不要放進 bash 區塊。
5. 同一段指令抄在好幾頁（README、宣傳頁）時，指定照字實跑的那頁當正本，用 `check-cmds.py 正本.md 抄本…` 檢查抄本每一行指令都在正本裡。

實跑常抓到的：頁面寫「不寫家目錄」，建置卻寫了家目錄底下的快取（換了建法仍要實跑看寫了哪裡）；「再玩一次」要跑第二輪才知道得換示範夾；疑難排解裡「找殘留行程」的 `/proc` 迴圈，站在示範夾裡跑會列出自己的 shell（要先 `cd ~`）；準備投的意見前提錯了；抄本多了或少了一行指令。

## 無頭瀏覽器截圖看頁：有動畫的頁面要給虛擬時間

agent 寫了 HTML 頁（宣傳頁、草稿站），要自己先看一眼再交人：

```
google-chrome-stable --headless=new --screenshot=out.png --window-size=1280,2400 --virtual-time-budget=3000 file:///<頁面的絕對路徑>
```

- 一定要加 `--virtual-time-budget`。不加的話，有淡入動畫的頁面會截到動畫開頭，整頁看起來褪色，容易誤判成配色有問題。
- `--window-size` 的高度設長一點才看得到整頁；看手機版把寬度改成 390。
- 截圖放暫存夾或紀錄夾，交人時附路徑。圖片要公開的話也要過下一條的掃描（看 metadata）。

## 掃個人值（帳號名、主機名、email）要比字邊界

發佈前掃要公開的檔案，看有沒有帳號名、主機名、email、金鑰：

- 用 [tools/scan](../../tools/normal/scan/README.md)：`python3 -I scan.py --private 個人值清單.txt 要公開的檔或夾…`，沒命中退 0、有命中退 1、參數錯退 2。它照下面幾點做好了。注意它每筆會印出命中的那一行，輸出本身就含個人值，不要貼進報告。
- 帳號名、主機名這種短字串，用「不分大小寫＋字邊界」比，另外也比 URL 編碼後的樣子。只比子字串的話，短主機名會命中一般英文字中間的同樣字母，幾百筆誤報，真的反而看不到。
- 個人值清單放在 git 不收的地方（例如 `~/aos/scratch/<線名-日期>/`，或 repo 裡任何一層的 `temp/`：根 `.gitignore` 的 `temp/` 那行擋掉；原本寫的自己地盤 `wf/ws/` 12-17 整個刪了），不 commit，也不抄進報告。報告只寫「命中幾筆、在哪個檔」。
- 判斷二進位檔用「不是 UTF-8 或含 NUL」，不要看副檔名，不然 `.cpp` 之類會被跳過或誤判。圖片另外看 metadata（PNG 的 text 區塊、JPEG 的 EXIF、SVG 編輯器留下的欄位）。
