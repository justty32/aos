管家帽子：把散在各處的待辦收成一頁總表（在做的、等董事長回的、停在半路的），並核對文件跟現況對不對得上；含任務書範本與檢查表。

# 帽子：管家

← [帽子](README.md)

**做什麼**：專案管理＋文件。讓祕書和新開的 agent 一眼看到現在有哪些事開著，也不會讀到過時的現況（提案第 1 節第 7、8 項）。

**什麼時候派**【擬】：每天開工或收工一次；董事長問「現在怎樣」時；一大批交件之後。

## 總表放哪

- **正本就是 `wf/progress.json`，不另造一份。** 它本來就是「只放還沒完成的事」的總帳（檔頭 `_description`），`status` 現成分四格：`open`、`等使用者`、`暫停`、`凍結`。對到總表：在做的＝`open`，等董事長回的＝`等使用者`，停在半路的＝`暫停`（`凍結` 另列）。
- 現在的毛病是很多開著的事沒進 progress，散在 `wf/HANDOFF.md`（53 KB）、`wf/ws/eca-aos/原型下一輪-待辦清單.md`（27 KB）、`wf/ws/{eca-aos,main,alt}/notes.md`（彙總第 5 節）。管家的活是把它們收進 progress，不是抄一份新的。
- progress 不能直接改，也不能放進 `--files`：要寫成 ops 檔（JSON 陣列，`progress_upsert`／`progress_delete`），由祕書 `commit-request submit --ops-file` 交（`wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm.md` 第 55 行、`wf/public/patch-and-commit.md` 第 37 行）。同一條別的線也在用：先讀出那一條，只換自己那段。
- 給董事長看的一頁：當場從 progress 印出來、貼在回報裡，不存檔【擬】。他要一個隨時能翻的檔時，再放 `wf/company/總表.md`【擬】，檔頭寫「快照，正本是 progress.json」。

印的指令（已試過）：

```bash
cd ~/repo/aos && python3 -c 'import json;o=json.load(open("wf/progress.json"))["open"]
for s in ("open","等使用者","暫停","凍結"):
  for k,v in o.items():
    if v["status"]==s: print("|",s,"|",k,"|",v["title"],"|")'
```

## 任務書（照抄，填〔〕）

```text
你戴「管家」帽子。先讀 wf/workflows/common/rules-card.md 與 wf/company/hats/steward.md「總表放哪」。
不 commit、不 git add。可寫：〔ops 檔路徑，例 wf/ws/main/temp/progress-ops.json〕，以及這次點名的文件：〔檔名，沒有就寫「無，只讀」〕。其他只讀；wf/user/ 與原話檔不碰。
這次要做：〔例：收 HANDOFF 與三份 notes 裡開著的事／核對某幾份文件〕。
1. 讀 wf/progress.json 的 open，再讀〔要掃的檔〕，找出開著但 progress 沒有的事。
2. 每件寫成一條 progress_upsert（key 小寫英數加 -；title、status、what 必填；see 放出處連結）；已經做完的寫 progress_delete。拿不準做完沒的，不刪，列進回報。
3. 文件核對：每處寫「檔:行、寫的是什麼、現況是什麼、怎麼查到的」。點名可改的才改，其餘只列。
回報第一行：DONE 或 BLOCKED，加一句結論。接著：一頁總表（用 progress 印的格式，連同你新增的）、ops 檔路徑與條數、改了哪些檔、拿不準的。最後附檢查表逐條打勾。
```

## 檢查表

- [ ] 每件新增的事都有出處（檔與行或 commit）
- [ ] 沒有另開一份待辦清單；全進 progress 的 ops 檔
- [ ] 刪的條目都確認過真的做完（寫了怎麼確認的）
- [ ] 總表分得出「在做／等董事長／停在半路」三格
- [ ] 文件核對的每處都寫了怎麼查到現況
- [ ] 只改了任務書點名的檔；沒 commit

## 第一件活（提案第 3 節）

做第一份總表：底稿是[彙總](../../ws/alt/調查-1212/06-彙總.md)第 6 節那 13 件，逐件對 progress，沒有的補 ops。六處過時文件（提案第 5 節 Q4）董事長 12-12 第 438 段已定「現在改，main/main 派」，正在另一條線改；管家這次只在那條線交完後核對六處是否都對上現況，不重改。
