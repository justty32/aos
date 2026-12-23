srv-tail-1223：門牌與搬家那批小修（冷讀 C 的 F2、F3、F4、F6、F7、F8）都收完了：六條修了程式或規範，沒動成本與上限；換版後生效，全套還沒跑。

# srv-tail-1223：冷讀 C 留下的小修

← [12-23](../README.md)｜上一步：[srv-self-1223](../srv-self-1223/README.md)、[tree-tools-1223](../tree-tools-1223/README.md)

依據：他 12-23 選項框勾「那批小修現在先做」。opus 帶隊、審；sonnet 四隻寫。

## 做了什麼

| 條 | 原本 | 現在 | commit |
|---|---|---|---|
| F2 | `aos-refs --do` 會把有角色的門牌也改指 | 列成 no，說誰拿著、用哪行 `kernel srv`；不動它 | 8fc4d5ccd |
| F3 | `aos-mv --stop` 悄悄收掉 eca 的背景工作 | status 有 `background:` 行就拒絕，說兩條出路；`--wait` 會等 | c2b5d5475 |
| F4 | 規範沒說門牌被別人刪掉會怎樣 | 寫明不會自己掛回來，三種情形會 | 7d502bb4a |
| F6 | `aos-top -q <子 kernel>` 在子 kernel 底下找門牌 | 到最頂的根找 | 95418e728 |
| F7 | p9ft 的控制 socket、`mail-exec` 把忙當成死 | 只有「拒絕」「不在」算死；忙就說忙 | 42096ca27、add12feb6 |
| F8 | 寫記錄時沒拿鎖走訪名冊；讀不到環境當成死 | 拿鎖；讀不到就留著門牌 | 2dae8999b |

另加：`aos-mv --dry` 註解裡說明有角色的門牌不用管（F2 之後，那份清單會把它列成要手改的），decd97ba0。

## 試過的與沒試過的

- 試過：暫存安裝上跑 aos-refs、aos-srv、aos-mv、mail-pointer 四組與 p-srv-self、p-orphan、p-top、p-p9ft-sock，0 不過；F2、F3、F6、F7 與 F8 的「讀不到環境」換回舊程式都有項目不過。
- 沒試過：真 CLI 帶著真的背景工作去搬（`background:` 那行是測試手寫的）；`eca close` 會收掉背景工作是讀程式看的；全套；活樹。

## 留著沒做

- kernel 重起時，若服務把自己設成環境不可讀，kernel 認不出它，可能再起一份（它的 `.sock` 有人聽時不會）。讀程式看到的，沒重現；我們自己的服務沒有這樣做的。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪看、在哪改 |
|---|---|---|---|
| 門牌被別人刪掉 | 只寫明，不定時補掛 | 還不能設 | `proto9/spec/proc/kernel/srv.md` |
| 有背景工作時搬家 | 拒絕，沒加硬搬的選項；要搬先 `eca close` | 還不能設 | `wf/tools/aos_mv_checks.py` 的 `check_running` |
| 環境讀不到、又沒記起始時間 | 當成死了（照舊） | 還不能設 | `kernsrv.py` 的 `_gone` |
| `mail-exec` 遇到忙 | 返回 126，不自己重試 | 還不能設 | `proto9/lib/agent/mail/mail-exec` |
