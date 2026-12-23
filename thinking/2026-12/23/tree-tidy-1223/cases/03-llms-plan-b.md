llms 那份計畫的後半（誰寫著舊路徑、之後要改的檔、改名的意思、直接搬夾、退回、要他決定），文字沒改；前半在 02-llms-plan-a.md。

## 誰寫著舊路徑

**活樹：26 隻的 llm 行**，都存在各自的 `agent/save.json`，用 `repoint.py` 改：
- eca-kernel（15）：alt、alt/rf-talk、argon、comp-wsl、llm-proxy、peer-duet、peer-manjaro、butler、translator；guanyu 底下的 ops、model-entry、model-entry-se、smr、smr_ht、control_sender。
- llm-proxy（10）：sol、sol2～sol9、astra。llm-local（1）：qwen4。
- 核對 ops 的 #492：六隻 eca 的 save.json 都對。`eca/slot` 有舊路徑的是 ops、control_sender，還有 smr、model-entry-se（畫面開著的；alt 也是）；這檔由 eca-run 自己寫、結束就刪，不用改。
- 沒用到的：chores、vscode、user（human-llm）、flowscope 三隻（直接 4000）。

**guanyu/control_sender/kernel/registry.json**（ops 說的那條，屬實）：是停著的 fsm-text 起的時候給的 `--env AOS_LLM_KERNEL=…/llm-proxy`；它的 llm 行寫的是 `$AOS_LLM_KERNEL`，所以 `repoint.py` 不會列它。env 起了以後沒有指令能改，registry.json 也不該手改。正規做法是另起一筆再換名，由 ops 或 control_sender 做：

```sh
C=$O/guanyu/kernel/procs/control_sender
$aos req $C kernel exec --stopped --like fsm-text --name fsm-text-new --env AOS_LLM_KERNEL=$N/api-proxy
cp -a $C/kernel/procs/fsm-text/. $C/kernel/procs/fsm-text-new/
$aos req $C kernel rm --kill fsm-text; $aos req $C kernel rename fsm-text-new fsm-text
```

它是停的（工作夾是某個 session 的暫存夾），不改也不影響別人，只是下次起來會叫不到模型；不要了就直接 rm。`rm --kill` 是刪除，要先問。

**test、test-2**（webchats-maigpt 底下，都停著）：是兩隻 wca agent，拿 webchat 當模型，關在 ns 沙盒裡。寫著 webchat 舊路徑的有兩處：各自的 llm 行（起來後 `agent llm set`），與共用的 `~/repo/aos-comp-wsl/wca-maigpt/ns.json` 第 2 行（沙盒只放行那個 .sock，改檔就好）。`wca/session.json` 也記著舊 W，W 路徑不同就一定開一段新的網頁對話（`wcllmrecord.py` 的 `fits`）。

**活樹外的設定**：`~/aos/peer/.src/eca-peer-{manjaro,duet}/agent/llm` 各 1 行，只在重新起一隻時用到；由窗口改，或之後重跑 peer-setup 時給 `--eca-kernel`（它現在不能重跑，見 peer 那份計畫）。

**Windows**：不用改。llm-fwd、ensure-up 只認 4000 埠；`/mnt/c/code/aos` 只有一份舊安裝的規範範例寫到。

## 之後要改的檔（`eca-kernel` 這個名字沒變，只有路徑變，所以多半不用動）

| 檔 | 處數 | 做什麼 |
|---|---|---|
| `wf/tools/spec_zh_call.py` | 4（真正要改第 74 行） | 寫死 root/llm-proxy，搬完 `spec-zh` 就壞；先用 `SPEC_ZH_PROXY=<新路徑>` 頂著 |
| `proto9/lib/proc/top/aos-top` | 1（第 46 行） | `-q` 寫死 `<kernel>/kernel/procs/eca-kernel`，搬完不再顯示誰在等名額，不報錯；要改碼再換版 |
| `proto9/tool/llm/llm-setup`、`README.md`、`prompt.md`、`prompt.zh.md` | 5、5、2、4 | 名字與位置寫死；**搬完不要重跑**，會在 root 再起一隻 llm-proxy |
| `proto9/install/docs/05-eca-kernel.md`、`.zh-TW.md` | 路徑各 1 | 可不改：給新裝的人看，放 root 底下也對 |
| `wf/tools/spec-zh` | 3 | 說明文字 |
| `AGENTS.md`、`wf/workflows/common/user.md`、`…/aos-teams/08-誰做什麼.md` | 1、3、1 | 改名；08 那行有整條路徑 |
| `wf/progress/`：doing-llm、doing-code、user-do、doing-spec、later、user-decide、user-talk、doing-eca | 4、4、7、2、2、1、1、1 | 只改現況與下一步那幾行，走 commit-request |
| `thinking/2026-12/22/watch-live-prep-1222/plan.md` | 11 | 見下 |
| `~/repo/aos-comp-wsl/wca-maigpt/ns.json` | 1 | 見 test、test-2 |
| `~/repo/aos-private/llm-proxy/prompt.md` | 2 行 | 系統提示正本；活的那份要 `agent system set` |
| `~/repo/llm_proxy/AGENTS.md` 第 7 行，另 `aos/prompt.md` 1、`wf/INDEX.md` 1、`code-map.md` 1 | 4 | 第 7 行用「位址結尾是 `/procs/llm-proxy`」認自己，不改它就不知道自己是 llm kernel。那是它的 repo，寄信請它改 |

- 不改：proto9 的規範範例與測試（自己的假樹）、handbook（講的是 `eca-kernel` 這個詞）、thinking 舊紀錄（有舊路徑的 31 檔）、aos-comp-wsl 的 plan 與說明（講 4000 埠那個服務）、aos-private 的 butler、fable、opus、spec-translator（家機路徑）。
- **看門狗**（還沒上線，`~/aos/watch` 不在）：aos-watch 只看所給 kernel 的直接子項。root.json 拿掉第 45～47 行三個，另開 `llms.json`（api-proxy、api-local、eca-kernel）加一行 cron，kernel 給 `$L`；表第 112～114 行改名。草稿 `~/aos/scratch/agent-ops-1222/watch-policy-company.json` 與 `…/agent-ops-1222/work/live-steps.md` 各 1 處。
- `spec_zh_call.py`、`aos-top` 兩台共用：家機沒搬之前，要寫成先找 `llms/…`、找不到再找舊位置。

## llm-proxy 改名的意思

- 信箱位址變成 `…/procs/llms/kernel/procs/api-proxy`。舊位址刪掉後，寄過去、或回它的舊信，都會失敗；要通知 alt、comp-wsl、ops。
- 它自己的歷史、信、帳本裡的舊名不改寫。系統提示開頭是「You are llm-proxy」，要重設。
- 多了一層：`kernel kill llms` 會一次停掉四個，等於所有 eca 不能開新的一輪、sol 都沒有模型。

## 趁整棵停著，直接搬夾改檔行不行

技術上可以，但**是硬改，不建議**。規範 kernel/rename 寫明：直接搬 `kernel/procs/` 底下的夾不會更新名冊，不要這樣做；名冊格式是實作自己的事。要手改 root 的 registry.json、手造 llms 的 registry.json、再改 26 份 save.json，錯一處 kernel 可能起不來。省下的只有約 10 秒停機。portable 准的「停著時搬」是整棵樹一起搬，不是這種。

## 退回

舊的還沒刪：停新的（`$aos req $L kernel kill <新名>`）、`$aos req $R kernel start <舊名>`、`python3 $D/repoint.py --back --only <舊名> --do`。eca-kernel 要先起舊的、改指，再停新的。api-proxy 搬完後新收的信只在新夾：兩邊都停著時，先把新夾整個抄回去再起舊的。
舊的已刪：同一套步驟反過來做（`exec --stopped --name <舊名>` 同樣的參數 → `cp -a` → start → `--back`）。全退回後 `$aos req $R kernel rm --kill llms`。

## 要他決定

1. **test、test-2 與空掉的 webchats-maigpt**：建議留在原地、只改兩處路徑（它們是 agent，不是端點；代價是這個 kernel 名字裡已經沒有 webchat）。另外兩條：搬去 repo-aos 底下並拿掉這個 kernel；或兩隻都刪（有對話歷史）。
2. **刪舊的四個實例夾**（有 tar 留底）要他點頭。
3. **舊位址要不要留一陣子**：可用 `kernel add` 在 root 留一條叫 llm-proxy 的連結，舊信還寄得到；但 `~/aos/mnt` 頂層就會還看得到舊名。建議不留，發信通知就好。（沒試過。）
4. **家機要不要一起改**：不改也能跑，但兩台名字不同，上面兩支共用程式要認兩種位置。
