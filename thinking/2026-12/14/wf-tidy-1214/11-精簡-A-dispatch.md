精簡工人 A 的報告：dispatch／team-model 共 17 個檔做完內容精簡，124,319 → 102,659 bytes，沒丟任何原話，錨點檢查 0 條壞。

# 精簡 A：dispatch 與 team-model

← [README](README.md)｜照 [02-交接書](02-交接書.md)

## 每檔前後 bytes

| 檔 | 前 | 後 |
|---|---:|---:|
| dispatch/aos-teams.md | 17411 | 14879 |
| aos-teams/01-公司WSL.md | 7044 | 5719 |
| aos-teams/02-指令沙箱與試玩.md | 4476 | 4073 |
| aos-teams/03-使用者原話.md | 14544 | 13479 |
| aos-teams/04-進度回報.md | 1012 | 699 |
| aos-teams/05-同機session與Argon.md | 3354 | 3256 |
| aos-teams/06-公司WSL活樹與任務書硬規則.md | 11393 | 7795 |
| aos-teams/07-預設流程與agent-fsm.md | 18625 | 14730 |
| dispatch/CLAIMS.md | 8405 | 1341 |
| dispatch/README.md | 7693 | 7519 |
| dispatch/driving-cli-agents.md | 4669 | 4669（沒有可刪的歷史，沒改） |
| kits/README.md | 5136 | 4657 |
| kits/card.md | 2905 | 2645 |
| team-model.md | 9663 | 9517 |
| team-model/context.md、grades.md、plans.md、speed.md | 1203／3356／1460／1970 | 1179／3185／1379／1938 |

## 刪了什麼（各檔共通）

`~/aos-home`（含 `.stack`、`.llm-stack`、`~/aos-home/agents/`、`.old-1122`、兩台各哪天起樹）、`repo-aos` 那一列、`eca_main`、11-14 舊樹的部長和小廝、使用者專區（`aos-user send`／`verify`、「寄專區」、`q1:retire` 這類專區選項代號）、沿革句（「11-xx 起」「以前…」「原在 07…」「最後還在的 commit 是…」）、指到 `archive/` 的連結、踩坑經過（ok-misc、ok-view-sol-7、「主篇曾遺失一次」）、11-06 效能實測的原始數字（門檻數值留著）、`/tmp/teamPerf/analysis.md`（檔已不在）。aos-teams.md 裡 5 個沒人連的隱藏錨點，02 裡 2 個沒人連的也拿掉了（有人連的 `codex-呼叫與沙箱`、04 的 `論壇什麼時候發帖` 留著）。

## 需要調度者逐條看的動作

1. **CLAIMS.md 的「歷史」表**：29 列 11-13 收線紀錄全刪，只留表頭（README 寫明「歷史整理歸調度者」；舊列在 HEAD 版本裡）。原本壞掉的 `CLAIMS.md:41` 錨點也跟著不見了，所以 `check_anchors` 現在是 0 條。你要留的話就整段還原。
2. **06 與 aos-teams「2. 問使用者」照抄了規矩卡的 `~/aos9` 說法**：06 原本一句 `~/aos9` 都沒有，把 `~/aos-home` 刪掉之後「活樹」就沒有定義了。所以照抄 [規矩卡](../../../../wf/workflows/common/rules-card.md)：硬規則段的標題列、第 1 條（`~/aos9` 的 run／home／persist／mnt，加上 eca-usage 那個例外）、第 5 條（前面加「proto8：」，句尾加規矩卡的 proto9 那句）、第 9 條（`pgrep -af "$HOME/aos9"`；`ls -la` 那段用的是 aos-home 的路徑，刪了），「現況」也照這樣改寫。條號沒動，沒有新增條文。aos-teams 第 2 件換成規矩卡「問他的題目」那段的原文。
3. **原話搬位置（沒刪）**：07「回報」裡小廝由來那句 11-14 原話（「太多的請求...你可以派一個claude subagent…當小廝…」）搬到 03 的「已被取代的原話（留底）」，因為部長和小廝那段刪了。06 的 11-23「直接變成.stack，然後把它git ignore…」原地留著，掛在「proto8 那一代的 `.stack`」底下。
4. card.md 照它自己「改了就換日期」的規矩，標題日期改成 2026-12-14。

## LOST 清單（全部不是原話）

- 專區選項代號：`「q2:move」`（aos-teams、07）、`「q1:retire」`（03、04）、`「q1:fix」`（07）。
- AI 寫的舊說法或引語：`「一條線＝一隻 opus 或 fable 的 eca、名字 ok-<線名>」`（改寫成現在式留著）、`「不停線、自己先代定」`（02，已被推翻的舊條文）、`「存檔即生效」`（06）、`「codex 一般工作一律…terra」`（grades）、`「上限放寬到 3,500」`（kits，eca-aos 的推薦，使用者答的那句「都先按照推薦」留著）、`「判官」`（CLAIMS 裡的術語）。
- 刪掉的「原在 X」括號裡引用的章節名：03 的 `「11-14 補」「codex 呼叫與沙箱」「codex：直接叫…」「commit 一律交給排隊指令」「fsm 真腦跑一整晚」「sonnet 搜集」「任務書開頭一定寫…」「使用者原話」「回報」「回覆風格」「權限邊界」「沙箱下 codex 不能寫 .git」「蒐集與實作交給 sol」「論壇」「頂層的雜務自動化」`，06、07 的 `「家機」`。
- `「太多的請求...」`（03）：只是個縮寫指標，現在 03 放的是整句原話；07 那條 LOST 也是同一句，已搬到 03（見上面第 3 點）。

被推翻而刪掉的原話：**0 句**。

## 拿不準（照交接書留著，只刪了沿革句）

- **eca-aos 當頂層、回報與放行對象**（aos-teams、07、04、card、team-model）：規矩卡現在寫的是「窗口 main/main、alt/main」，我這邊沒改，跟規矩卡有出入。
- `wf/org` 的位子、sol 打雜工與 agent-fsm（07 開頭已註明「proto8＋sol 那一代」）、`subagent`、`kits/`、`kernel_gate`、`wf/tree/`、全景頁（06 第 5 條「經全景頁答「可以」」）、proto8 指令（`aos-daemon-ctl`、`aos-feedback`）。
- 06 硬規則的標題列「你的 shell 繼承了它的環境」和第 2 條的 `AOS_STACK` 等變數是 proto8 的說法，aos9 是不是也這樣，我不知道。
- CLAIMS「現役」那列「併入線」（11-13 起就寫著還沒上線）；保留表的「其他隊用 worktree」跟 user.md 的「不開 worktree 分支」對不上，沒改。
- kits 的「維護者 repo-aos」：這一列已經不存在，名字還沒換。

## 整份過時的候選

- `aos-teams/04-進度回報.md`：只剩兩行指標，看板和論壇都停用了。連到它的：入口的分檔表、03 的導覽列、`thinking/2026-11/08/forum/README.md`（`#論壇什麼時候發帖`）。
- 06「停樹換檔的做法」整節：講的是 proto8 那棵樹，已經不存在。有 11 處連過來，大多在 `thinking/`、`proto8/archive/`、`wf/public`。
- `kits/` 整夾：sol 用不了，產品版在 proto8。連到它的：aos-teams、07、02、`wf/public`（sol-crew、recipes、活樹旁邊…）、`wf/org`。
- 01「效能上限」：用 codex 量出來的數字。`#效能上限11-06-實測` 有人連。

## 講地盤 `wf/ws/<上層>/<名字>/` 的段落（沒改寫）

aos-teams.md:10、:48；07:88；kits/card.md:7。

## 清單外看到要改的

- `wf/public/user-zone-mail.md`：講使用者專區，整份過時候選。連到它的：`wf/public/README.md`、`team-patterns.md` 等。
- `wf/workflows/dev-env/03-換機.md`：07、kits、card 都連到它講「上層沒傳 `AOS_LLM_KERNEL`」，它本身也在講 `~/aos-home`。
- 規矩卡的「回報」和「交件」兩節都指到 07 和 aos-teams；那兩處的 eca-aos 跟規矩卡寫的窗口要對齊，要由調度者裁。

## 驗收

每個檔都跑了交接書那組命令。LOST 全部列在上面。殘留掃描（`~~|後來|原本|…`）剩下的命中都在原話裡（03:38、:73，07:30），或已經是現在式的句子（03:61、:89、:96，team-model:5、:23）。`python3 wf/tools/check_anchors.py wf AGENTS.md` 的結果是 rc=0、0 條（原本那條 CLAIMS:41 隨著歷史列一起刪了）。沒有 commit、沒有 add，也沒碰清單外的檔。
