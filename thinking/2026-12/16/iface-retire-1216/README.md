這份是 12-16 查「舊規範 proto9/iface 能不能退場」的結果：哪些已搬進 spec-new、哪些還沒、外面誰還靠它、要先做什麼。只讀，沒動 iface 與兩棵新樹。

# iface-retire-1216：proto9/iface 能不能退場

← [12-16](../README.md)

依據：使用者 12-16 問舊的 iface 能不能退場。逐條對照的表在 [01-對照表.md](01-對照表.md)。裁決與搬移：[02-搬移.md](02-搬移.md)。

## 結論

**現在還不能退。** 內容上只差兩份沒搬（webchat、iface-check）和幾條寫法規矩；但外面有會跑的東西直接靠這夾（安裝、aos-mount、agent 的系統提示），而且 spec-new 自己的 base/home 還規定 `$AOS_HOME/iface/` 照舊夾的擺法。先做完下面「一定要先搬的」與「外面要先改的」，才能刪。

已搬的部分逐條比過行為、返回碼、名字、預設、上限：agent 本體 1～67、agent・原始碼、goal、compact、tools-call、llm-self、aos-mcp、mail、timer、eca、eca-a2a、wca、kernel 1～40、as-kernel、proc 1～19、llm、llm kernel、base 概念與操作、介面通用規範 1～5、req、ext-common、hook、home、aos-cmd、tooldef 的文字，都找得到落腳處。差別都是有意改的（見下）或只是例子、旁註。

## 一定要先搬的

| 舊的 | 缺什麼 | 建議放哪 |
|---|---|---|
| `webchat/README.md`（13 條） | 整份沒搬：對話 id、ls、rm／forget、send 的旗標與七個返回碼、取消、排隊與 `--from`、limit 與字數、status 四態、必備與可有可無、features、models、`before_send` hook、去留四態。wca 六個檔都寫「見 `proto9/iface/webchat`」 | 頂層 `spec-new/webchat/`（跟 llm 同級；W 是獨立的 proc，人也直接叫）。拆 readme、main、支線若干；搬完把 wca 六檔的指路改成 `aos-spec/webchat` |
| `other/iface/iface-check/`（12 條） | 整份沒搬：check 與答法、T 秒逾時、timeout、測試與檢查的分別、env、rules、readonly、kind、承諾。spec-new/base/iface/readme.md 指著舊夾；base/home 的「Programs do not write into it」提到的 timeout、readonly 也是它 | `spec-new/base/iface/check/`（base/iface 的子領域）。12-15 的筆記說「等重寫時搬」（spec-new-base-1215/04-邊界.md、07-新名字與要裁的.md） |
| iface 入口「一個介面一夾」三句 | ①有實作、沒檢查器的夾不要只放 `.exec`（規則 (4) 會把它當檢查器）②規範夾不是給規則 (5) 比佈局的；示範樹放子夾 ③檢查器答 ok 只代表「不改東西量得到的部分合」，kernel、agent 要起一隻才量得了的是測試、還沒約定 | `spec-new/spec/structure.md` 的「Runnable files」；③若 iface-check 搬了就指過去 |
| `other/tooldef/.exec`、`tooldef.json` | 檢查器本身（文字已在 llm/tooldef.md）。沒有程式在用它，只是示範 | 照 structure 放到 `spec-new/llm/` 下（例如 `llm/tooldef/.exec`），或乾脆不留（見問題 3） |

## 可以直接丟的

- `other/base/03-版本號.md` 第 1～8 條與各檔「需要 ≥」：故意拿掉。spec-new-base-1215/17-檔名與大小.md 第 11 行使用者「把版本號相關的東西刪掉吧，以後就是整份spec一個版本」；spec-new/readme.md 改成整份一個版本 0.1.0。
- 條號、段號、出處表、「暫定／洞 NNN」、proto8 對照：spec-new/spec/writing.md「What to leave out」。
- `other/user.md`、`other/tool-shell.md`、`other/base/02-呼叫.md`：本來就是「已拿掉」的空殼。
- 擴充短名字「整個 iface 夾不重複」：新樹照路徑引用 `aos-spec/<path>`，看起來用不到了（問題 4）。
- 小例子與旁註：kernel 第 37 條「別人信裡的回信地址」、llm 介面第 2 條「現在照這份的有誰」、「eca 的 peek usage 是另一件事」、base「寄信不是基礎操作」。新樹刻意不點名後面的領域。
- 有意改掉的（不是漏）：eca 第 9 條、wca 第 15、17 條、agent 第 61 條改成「照自己宣告」（f322bf89f）；eca-a2a 的 T 從投入起算、接到 CLI 閒下來（同一 commit）；kernel 第 30 條 `.sock` 認名字不認型態（os-neutral-1216）；as-kernel 不另收 `X/kernel/<子指令>`（對齊 kernel 0.12）。

## 外面還靠它的

會跑的（刪了會壞）：

- `proto9/install/install` 第 170 行 `cp -a proto9/iface $D/iface`，第 3、6、168 行註解。
- `proto9/install/system.md` 第 8 行：叫 agent 去讀 `$AOS_HOME/iface/`。
- `proto9/aos/aosiface.py`、`aos-mount --view`：在 `$AOS_HOME/iface/<名>/` 或 `<名>.md` 找節點介面，跳過 `README`、`map`、`other`。新樹的 eca 在 `agent/eca/`、kernel 在 `proc/kernel/`，直接換成 spec-new 時 `--view eca`、`--view kernel` 會找不到。
- `spec-new/base/home/main.md`「iface/」「Finding node interface definitions by name」：規定第一層一個節點介面一夾、其餘在 `iface/other`，就是舊夾的擺法。要退場得先改這兩節（spec-zh 同）。
- `proto9/tool/speccheck`：只檢查 proto9/iface（版號、條號、引用）。舊夾沒了它就沒用；新樹已有 `spec-new/spec/.exec`。
- 裝好的 `~/aos/home/iface/`（agent eca kernel llm other wca webchat）是舊夾的複本；`~/aos/home/lib/aos/aosiface.py`、`aos-mount` 同上。重裝前不受影響。

只是連結、文字（刪了變死連結）：

- 新樹自己：spec-new 與 spec-zh 各 11 處（readme、base/iface/readme、llm/tooldef、proc/kernel/as-kernel、wca 六檔、spec/writing 的例子）。as-kernel 還寫「agent 見 `proto9/iface/agent`」，agent 已搬，可以先改成 `aos-spec/agent`。
- proto9：README.md（第 1、11、15 行）、spec/README.md、aos/README.md、install/README.md、tool/README.md、tool/lualib、tool/quotes、experiments/agent-1207（README 33 處、docs 9 處）、experiments/maigpt-1209、user-advice/20261207。
- 程式註解：agent-1207、aos、install 共 84 檔、約 530 行寫「第 N 條」或「rule N」，指的是舊條號。impl 規範要「寫標題」，舊夾刪了這些就對不回去。照 12-16 的說法「下次動到時改」即可，不擋退場。
- wf/：progress.json 的 iface-rewrite 線（下一步就寫著「全搬完改 install、speccheck、aosmt.py、iface-check、home 的 iface/ 擺法，最後刪舊夾」）、wf/ws/cmain/p9-wca-1214 的舊工作紀錄。AGENTS.md 沒提。thinking/ 舊筆記的連結不用管。

## 建議的退場順序

1. 搬 webchat、iface-check；補 structure 那三句；決定 tooldef 檢查器去留。
2. 改 base/home 的 `iface/` 兩節與 install、system.md、aosiface.py（見問題 1）。
3. 新樹裡 10 處指路改掉（writing 那個例子換別的路徑）；兩棵樹跑 `spec/.exec` 答 ok。
4. 退 speccheck（刪或標停用）。
5. proto9 各 README 的連結改指 spec-new；experiments 的照「動到再改」。
6. 舊夾換成只剩一個指路 README（見問題 2），重裝兩台。

## 問使用者的

1. **`$AOS_HOME/iface/` 以後裝什麼？** 甲：裝 spec-new 原樣，`--view` 改成在整棵樹裡找名字（eca → agent/eca）。乙：裝時照舊擺法攤平成一層。丙：不裝規範，`--view` 改讀別的。**推薦甲**：只有一份擺法，改 aosiface 一個函式與 home 兩節。
2. **舊夾怎麼收？** 甲：整夾刪，只靠 git 歷史與 tag。乙：刪內容，留一個 README 寫「已搬到 spec-new」與最後一個 commit。丙：搬進 `proto9/archive/`。**推薦乙**：外面舊連結點進來還知道去哪，又不留兩份全文。
3. **tooldef 的 `.exec` 檢查器？** 甲：照 structure 搬到 spec-new/llm 下。乙：不留，要時從 git 拿。**推薦乙**：沒人用，留著要多維護一份。
4. **擴充短名字整樹不重複還要不要？** 推薦不要（新樹靠路徑認）。
5. 順便看到的兩處，跟退場無關：spec-new/agent/mail/main/send.md 第 55 行「`show` and `rm` follow the previous sentence」會讀成空信箱時也回 0（本意是沒這號碼回非 0）；f322bf89f 定的「跑著時 rm eca 不關畫面、印一行提醒」還沒寫進 as-eca 或 ext。
