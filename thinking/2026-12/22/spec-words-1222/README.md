spec-words-1222：decl-base-1220 留下的「散文沒說清楚」五處對過程式與安裝，四處改字（home 的 tool 可以是檔、ext ls 的「本來就有」rm 會被拒、instance 的 .aosm 只是不拿來找 meta、aspect 提示是 stderr 的最後一行、未知字可另寫 stderr 但說明在 stdout），req/main.md:29 本來就對不改；aos-private 的 tg fake 測試拿掉沒用的開頭詞參數。

# spec-words-1222：規範幾句沒說清楚的字

他 12-22 選了兩件：「規範幾句沒說清楚的字」與「aos-private 的 tg 測試跟上新標題」。來源是 [decl-base-1220](../../20/decl-base-1220/README.md) 第 35 行列的散文問題。

## 對過程式後改的（都只是把現有行為寫清楚）

| 頁 | 原本 | 對照 | 改成 |
|---|---|---|---|
| `base/home/main.md:33` | `tool/<kit>/<tool>/`（夾） | 安裝的 `tool/demo/echo` 是檔；`llm/tooldef` 本來就允許檔或夾 | `tool/<kit>/<tool>`，each tool is a file or a folder；`home/decl.json` 的 `_note` 拿掉「沒查這條」那句 |
| `base/ext/main-detail.md:9` | 「本來就有」的從外面看不出 | `extdomlist.py` 的 `rm()` 對這種名回 1 | 括號加「`rm` of such a name exits non-zero」 |
| `base/ext/main-detail.md:81` | 「no `.aosm` … `.aosm` is not read」不知禁到哪 | `extdomreg.py` 只是不經 `.aosm` 找 meta | 「no `.aosm` is written to point to it, and an `.aosm`'s `"meta"` is not followed to find it」 |
| `base/ext/aspect.md:97` | 「the last line」哪條流 | `lib/base/cmd/aos` 的 `do_help` 用 `say`（stderr）最後印 | 「the last line on stderr」 |
| `base/call-help.md:19` | 未知字只說 stdout，stderr 可不可寫沒說 | `call-help.json` 第 2 條本來就丟掉 stderr、只看 stdout | 加「it may also write to stderr, but the explanation goes on stdout」 |

沒改：`base/req/main.md:29`（`"mapping"` 的 `.sock`）：`aos_req.find()` 跟文字一致；1220 記的是宣告檢查只看 `X/.sock`，是可查性的限制、不是散文錯。

沒碰、留著：`base/main-detail.md` 的 `AOS_MTPP` 被拒時沒寫碼與哪條流（`aos` 指令是 stderr、碼 2），不在這次的五處裡。

decl.json 只動了 `home` 的 `_note`；其他頁的 requires 不靠改的字。

## aos-private

`tg/fake/test-route.sh` 的 `row()`、`test-tree-lib.sh` 的 `mail()` 各有一個從不用的參數，呼叫處填 DONE、NEEDS-USER、PROGRESS、REQUEST（b67efc3 已查過：不進標題、tg 不靠開頭詞分路）。拿掉這個參數與呼叫處的字；標題本來就是一句話，路徑照舊。

## 做法與驗證

sol7 寫 aos 的六處（第一次只做了三處、還說它不改意思的；講明是照現有行為後補完），opus 逐行看 diff。aos-private 的改動 sol 寫不到，opus 自己用 sed 改、看 diff，私庫 c443b05。

- scratch（HEAD 加本線五檔）：`--only check` 55 過 0 不過；`base/home` 宣告對安裝的 home 9 過 0 不過。`fit` 1981 過 32 不過，全是 agent、eca、llm/kernel、cost 那幾格（fit 讀的是 repo 工作樹的 spec，含別條線未交的 cost、eca kernel 檔）；本線只改散文與一個 `_note`，沒動任何 requires。沒有拿乾淨 HEAD 再跑一次 fit 比對（12-22 同時只能跑一套全測）。
- 私庫：改前改後 `tg/fake/test.sh` 都是 148 過 1 不過（原本就不過的「an error in a round: said once」）；`test-tree.sh` 都是 119 過 0 不過（改後第一次在開機時 user 還沒起好就停，重跑過）。
- end-check 沒有本線的問題。
