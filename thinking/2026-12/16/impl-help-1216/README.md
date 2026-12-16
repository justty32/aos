這份是 12-16「通用 help」的程式施工筆記：照 help-plan-1216 的裁定做了 `aos help X [字…]`、各級 `help <字…>` 往下走、動作的說明、被跑的夾只收 `help` 時只印；測法、自己定的、規劃沒寫清楚的。

# impl-help-1216：aos help 與各級 help 往下走

← [2026-12-16](../README.md)｜規劃與裁定：[help-plan-1216](../help-plan-1216/README.md)｜規範（另一條線 fable 寫）：spec-new/base/call-help.md、base/cmd/help.md

依據：使用者 12-16（公司）裁定（help-plan-1216「使用者裁定」）；之後經協調轉達：「`<action> help` 每個動作都講那個動作（字 help 本身走 stdin 或 `--`）；第一行之後的行不縮排，一樣是『用法 TAB 一句話』」。沒有 commit；規範兩棵樹沒動；doc/agent.md 那一行 fable 已加（proto9/install/agent.md 第 8 行），我沒再加。

## 改了什麼

| 檔 | 改動 |
|---|---|
| proto9/aos/aoshelpobj.py（新） | `aos help X [字…]`：只看 X 一次；收請求就發 `help [字…]`；有自己的 exec metatable 就帶 `help [字…]` 跑（stdin 空、最多 2 秒、超過整個 process group 砍掉）；工具只讀 tooldef.json；沒自己 exec 時沒帶字列 `X/<字>/.exec`（工具寫描述第一句）、帶字就照 `aos exec` 的轉送問 `X/<第一個字>`；檔一律不跑。分組印 `# aos req …`／`# aos exec …`。返回碼照規劃：0 有一組、1 X 自己叫不動（stderr 一句＋掛著的清單）、2 X 不在或沒有一邊認得那些字（原樣印那一級的說明、不加標頭）。一邊答、另一邊不認得：不吭聲；另一邊壞了：stderr 一句，仍 0 |
| proto9/aos/aos | `help` 分出 `do_help`：不帶物件照舊；`aos help <子指令>`（沒 `/`）印那一行；其他交 aoshelpobj。help 那列字句補一句 |
| agent-1207/aoshelp.py | 行改成 (用法, 一句[, 細節行])，`word_of` 取用法第一個字；`answer_help` 收字往下走（`down`、`is_level`）、走到動作印那行加細節；新 `action_help`（`<動作> help` 講動作，後面再有字回 2、說 help 這個字走 stdin 或 `--`）、`help_at`（兩種合一，各級都叫它）、`HELP_ROW`、`source_row`（不收字的定義夾那一行） |
| agenthelp.py、agentcalls.py | 表的第一格改成用法；`say`、`ask`、`mail send` 有細節行；`help_check` 走到 kernel／ext 這類別處答的級就把 `help` 往後挪、重新派一次（`down`） |
| kerncalls.py、kernel | 表改用法（exec 有細節）；`help_at`；`kernel help`、`S/.exec help` 只印怎麼叫、回 0（以前 `kernel help` 會把 ./help 當根起 kernel） |
| llm-kernel、llmkbase.py、webchat、wcbase.py、wcsend.py | 同上；`S/.exec help` 回 0；webchat 的 `send help` 改走共用的 `action_help`，旗標行是 send 那列的細節（`wcbase.help_rows` 照 features 篩） |
| proclib.py、prochook.py、extdom.py | `help_at`；hook 的事件、proc 的領域算一級，`help <事件>` 往下走 |
| agent-src | `src_help`：`S help agent tools`、`S agent ask help` 都只印；以前 `S agent ask help` 會真的起一次問「help」 |
| eca-attach | `help`、`help open`、`open help` 自己答 `open -a` 那一行；`help <別的字>` 回 2 並指到請求；其他字照舊轉請求 |
| mail-exec、maildoor.py、mailspool.py | `PUT_ROW`；`help put`、`put help` 也收 |

動到的檔都在 300 行內（mailspool 299）、每行 200 字內。

## 測試（~/.aos/scratch/help-1216，`env -i` 乾淨環境、scratch 裝一棵）

- 起 root kernel、一隻 fake-llm agent（fa）、一隻宣告 eca 的 agent（ea，替身 claude 取自 impl-agent-1216，沒開畫面）。
- `aos help X`、`X eca`、`X eca open`（兩組）、`X eca close`（只有請求那組，attached 的 2 不吭聲）、`X agent mail send`（細節九行）；root、`root kernel exec`；src/kernel、src/llm、src/human（含 `agent tools`）；tool/base（rc 1、列十個工具）、tool/base/now、`tool/base now`；一般夾 rc 1；檔 rc 1；不存在 rc 2；`aos help req` 0、`aos help req x` 2；死掉的 sock 只說沒跑著、rc 1；睡 30 秒的 .exec 2 秒放棄、程序已收掉。
- 請求這邊：`agent say help`（細節）、`agent say help me`（2）、`agent ask -- help` 與 stdin 的 help 照常送出；`help agent hook new_mail`、`agent hook new_mail help add`、`help ext rm`、root 的 `help kernel procs`、`ctl help`；不認得的字 2。mail send 正常寄送沒壞。
- webchat：impl-webchat-1216 的第 50 節複製到 `wc/`，跟新樣子改了 5 條期待（`^send `、`^--session ID`、`^rm ID`、`^add `、`help x` 的訊息），加 4 條（`help send`、`help webchat hook before_send`、`rm help`、`help send x`）：50 過 0 不過，end.2 沒留程序。舊套件 35～41 節（`wc-old.sh`）254 過 37 不過，不過的那 37 條跟 impl-webchat-1216 改完時的清單一字不差，沒有退步。
- 測完 `aos-shutdown`，`pgrep` 沒有留下的。

## 自己定的

- 等候時間：請求、程式各 2 秒（規劃只寫程式那邊，請求也用同一個常數 `WAIT`）。
- 不收字的定義夾（kernel、llm、webchat 的 `S/.exec help`）印一行，用法欄寫 `(no words)`；工具那行用法欄寫 `(no words; JSON on stdin)`。規則說用法以字開頭，這兩種沒有字可寫。
- 工具帶了字（`aos help 工具 x`）：不跑，stderr 一句「工具不收字」，rc 1。
- eca-attach 的 `help close` 回 2 並說「其他字是請求」，不轉送；這樣 `aos help X eca close` 不會同一段印兩次。
- `<動作> help`：只認動作後面緊接的第一個字；agent 的 `say --from R help` 這種旗標後才出現的 help 照舊當成話（webchat 的 send 本來就擋，回 2）。
- `X help help` 印 `help [WORD...]` 那一行。

## 規劃沒寫清楚的（給規範那邊）

1. `<動作> help` 與 fable 寫的 call-help.md「help followed by words」最後一條衝突（那裡寫 `X a say help` 是說出 help）；我照協調轉達的使用者裁定做，規範要跟上。
2. `aos help <src/kernel>` 這類不收字的定義夾：一行該怎麼寫才「照打」得通，規劃沒定（我寫 `(no words)`）。
3. `aos help X` 的 exec 那組只看 X 下一層：`X/agent/mail/.exec` 在兩層下，列不出來，要 `aos help X/agent/mail` 才看得到。
4. 請求那邊等多久規劃沒寫。
5. 一些名字可能撞 help：`agent tools get help`、`timer rm help`（名字叫 help 的工具／timer）現在會變成講動作；規範只說「當一級的名字」不能叫 help。
6. agent 那張表之外，kernel、webchat、llm 的表都有 `help` 自己那一行（HELP_ROW），agent 各級照舊不列（impl-agent-1216 定的），兩邊不一致。
