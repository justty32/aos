管家帽子：把散在各處的待辦收成一頁總表（在做的、等董事長回的、停在半路的），並核對文件跟現況對不對得上；含任務書範本與檢查表。

# 帽子：管家

← [帽子](README.md)

**做什麼**：專案管理＋文件。讓祕書和新開的 agent 一眼看到現在有哪些事開著，也不會讀到過時的現況（提案第 1 節第 7、8 項）。

**什麼時候派**【擬】：每天開工或收工一次；董事長問「現在怎樣」時；一大批交件之後。

## 總表放哪

- **正本就是 `wf/progress.json`，不另造一份。** 它本來就是「只放還沒完成的事」的總帳（檔頭 `_description`），`status` 現成分四格：`open`、`等使用者`、`暫停`、`凍結`。對到總表：在做的＝`open`，等董事長回的＝`等使用者`，停在半路的＝`暫停`（`凍結` 另列）。
- 現在的毛病是很多開著的事沒進 progress，散在 `wf/HANDOFF.md`（53 KB）、`wf/ws/eca-aos/原型下一輪-待辦清單.md`（27 KB）、`wf/ws/{eca-aos,main,alt}/notes.md`（彙總第 5 節）。管家的活是把它們收進 progress，不是抄一份新的。
- progress 不能直接改，也不能放進 `--files`：要寫成 ops 檔（JSON 陣列，`progress_upsert`／`progress_delete`），由祕書 `commit-request submit --ops-file` 交（`wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm.md` 第 55 行、`wf/public/patch-and-commit.md` 第 37 行）。
- **`progress_upsert` 是整條換**（`wf/tools/commit_queue.py` 檔頭），沒辦法只換一段：先讀出原條目，保留仍然有效的內容再整條寫。一條混了好幾件事的（例如 12-12 的 proto9-next）：做完的拿掉、已另立條目的寫「拆到 <key>」、其餘照現況重寫；status 照原條目，要不要拆成幾條列進回報，不自己拆。別的線開的條目，任務書點名可改才寫進 ops，不然只附建議稿（12-12 第一次做時的做法）。
- **刪條目**：管家只列建議（附怎麼確認做完的），祕書點頭了才寫 `progress_delete`。
- **哪份算數**：HANDOFF（只留最上面一條，可能是前一天的）、待辦清單（流水帳）、筆記掃出來的每件，都再對一次 `git log` 與實物；對不上的當過時，列進回報、不進 progress。
- **看實物的界線**：`~/aos9` 只看檔（`ls`、`readlink`、`du`、`grep`、讀檔），不對 kernel、agent 發任何請求；只能讀程式推斷的行為，寫明「讀程式推的，沒實跑」。
- 給董事長看的一頁：當場從 progress 印出來、貼在回報裡，不存檔【擬】。他要一個隨時能翻的檔時，再放 `wf/company/總表.md`【擬】，檔頭寫「快照，正本是 progress.json」。

印的指令（12-12 試過）：把 ops 檔疊在 progress 上再印，新增的也印得出來；`OPS=` 留空就只印 progress。

```bash
cd ~/repo/aos && OPS=wf/ws/main/temp/progress-ops.json python3 -c 'import json,os;o=json.load(open("wf/progress.json"))["open"]
p=os.environ.get("OPS")
for op in (json.load(open(p)) if p else []):
  if op["op"]=="progress_upsert": o[op["key"]]=op["entry"]
  if op["op"]=="progress_delete": o.pop(op["key"],None)
for s in ("open","等使用者","暫停","凍結"):
  for k,v in o.items():
    if v["status"]==s: print("|",s,"|",k,"|",v["title"],"|")'
```

驗格式（只驗、不交）：訊息檔隨便寫一行，放 `wf/ws/<祕書>/temp/`（`temp/` 不進 git）或自己的 scratchpad；線名用派你的那條線。

```bash
cd ~/repo/aos && wf/tools/commit-request submit --line 〔派你的線名，例 main-main-1212〕 --msg-file 〔暫存訊息檔〕 --ops-file 〔ops 檔〕 --dry-run
```

最後一行 JSON 是 `"status": "DONE"`、`"code": "DryRun"` 才算過。祕書真交之前先 `wf/tools/commit-request claims` 看 `wf/progress.json` 有沒有被別的線 claim 著（12-12 還掛著 11-23 的線 `archive-links-1123c`）；有就回報，不自己 release。

## 任務書（照抄，填〔〕）

```text
你戴「管家」帽子。先讀 wf/workflows/common/rules-card.md 與 wf/company/hats/steward.md「總表放哪」。
不 commit、不 git add、不跑真的 submit（只 --dry-run）。~/aos9 只看檔，不對 kernel、agent 發任何請求。可寫：〔ops 檔路徑，例 wf/ws/main/temp/progress-ops.json〕，以及這次點名的文件：〔檔名，沒有就寫「無，只讀」〕。其他只讀；wf/user/ 與原話檔不碰。
這次要做：〔例：收 HANDOFF 與三份 notes 裡開著的事／核對某幾份文件〕。
1. 讀 wf/progress.json 的 open，再讀〔要掃的檔〕，找出開著但 progress 沒有的事。
2. 每件寫成一條 progress_upsert（key 小寫英數加 -；title、status、what 必填；see 放出處連結；改舊條目先讀出原條目，整條換）。已經做完的列進回報、附怎麼確認的，不寫 progress_delete；只有祕書點頭過的這幾條寫 progress_delete：〔key，沒有就寫「無」〕。
3. 用 commit-request submit --line 〔線名〕 --msg-file 〔暫存訊息檔〕 --ops-file 〔ops 檔〕 --dry-run 驗格式。
4. 文件核對：每處寫「檔:行、寫的是什麼、現況是什麼、怎麼查到的」。點名可改的才改，其餘只列。
回報第一行：DONE 或 BLOCKED，加一句結論。接著：一頁總表（用 steward.md 那支疊上 ops 印）、ops 檔路徑與條數、dry-run 結果、建議刪或凍結的（附理由）、改了哪些檔、拿不準的。最後附檢查表逐條打勾。
```

## 檢查表

- [ ] 每件新增的事都有出處（檔與行或 commit）
- [ ] 沒有另開一份待辦清單；全進 progress 的 ops 檔
- [ ] 沒有自己寫 progress_delete；建議刪或凍結的都寫了理由與怎麼確認的
- [ ] ops 檔 dry-run 過（DONE／DryRun）
- [ ] 總表分得出「在做／等董事長／停在半路」三格
- [ ] 文件核對的每處都寫了怎麼查到現況
- [ ] `~/aos9` 只看檔，沒對 kernel、agent 發請求
- [ ] 只改了任務書點名的檔；沒 commit

## 第一件活（提案第 3 節）：12-12 已做完

第一份總表 12-12 做完：對過[彙總](../../ws/alt/調查-1212/06-彙總.md)第 6 節 13 件、HANDOFF、待辦清單、三份筆記，progress 補了八條（`0b0e880af`），沒刪舊條目；回報在 `wf/ws/main/temp/steward-1212.md`（不進 git）。

**下一件**：報告第 4 節那批對不上的文件，祕書另派一條線改（12-12 董事長看過清單後說「改」，main/main 轉述）；那條線交完後，管家逐處核對是否都對上現況，對上了建議刪 progress 的 `doc-drift-1212`（祕書點頭才刪）。
