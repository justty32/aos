// 12-07 規範草擬的拍板題，給 answers.html 用。一個 topic 一條線；之後要加線，就在陣列尾巴多放一個 topic。
// 題目取自各線 README 的「拍板題」，太濃的照 04-細化.md 補白話。id 全頁不能重複（存在 localStorage 用它當鑰匙）。
// 匯出時寫成「[topic] 題號：選項」，題號就是 id 斜線後面那段。
(function () {
  function O(key, text, consequence) { return { key: key, text: text, consequence: consequence || '' }; }
  var R = 'proto8/thinking/2026-12/07/';

  window.AOS_QUESTIONS = [
    {
      topic: 'before_shell',
      page: 'before_shell.html',
      readme: R + 'before_shell調查-1207/README.md',
      intro: '使用者第 136～140、146 段已答完：不加 before_shell 事件，用 before_tool 掛一支攔截 shell 工具的 `-b` hook（攔截程式）；改寫併進 -b 的 stdout；模型不知道參數被改了；對照表只放攔截程式，tooldef 不動。條文已寫進 user-advice 的執行中的本體 v0.1.14（跟 hook補事件同一版）。唯一的一題標已答。',
      questions: [
        {
          id: 'before_shell/Q1', title: '攔截程式算規範，還是只是範例',
          context: '攔截程式＝掛在 before_tool 上的 `-b` hook，自己帶對照表（哪支工具、指令在哪一欄），碰到禁止的就擋，要改就印 `{"args": {...}}`。頁上有一支範例 `shell-guard`。',
          options: [
            O('甲', '只是範例：proto9 出廠附一支，設定檔格式是它自己的，不寫進規範，也不預設掛上。', '規範一個字不加；別人寫的攔截程式，表的格式可能各不一樣。'),
            O('乙', '寫進規範：固定名字、設定檔的位置與格式，出廠預設掛上。', '每隻 agent 一起來就有同一套；要多一份規範，「改寫規則」要定成一套小語言，沒設定的人也會被擋。')
          ],
          recommend: '甲', note: '要擋什麼每個人不一樣；proto8 逐條擋指令的 guard 一直被繞、最後沒出廠。規範只管介面（-b 的 stdout）。',
          preset: { answer: '甲', why: '第 146 段：「都按推薦。」',
            note: '出廠附一支（例如 shell-guard）、預設不掛，不寫進規範；規範只在執行中的本體 v0.1.14 第 3 條留一句指路。' }
        }
      ]
    },

    {
      topic: 'log規範',
      page: 'log.html',
      readme: R + 'log規範調查-1207/README.md',
      intro: '使用者第 141～145 段已答完：不另出 log 規範，併進 proc 規範 v0.1.4（kernel 跟著開 v0.1.7），已寫進 user-advice。log 是文字檔，套找檔規則（`log > log.json > log.md > log.txt > 其他`）。7 題都標了已答；第 2、6、7 題的答案不是原本的選項，備註裡寫清楚了。',
      questions: [
        {
          id: 'log規範/Q1', title: '`X/log` 裡的字從哪來',
          context: '現在有兩種說法、兩個人在寫同一個 log：kernel 接 proc 的輸出，proc 自己也可能開檔寫。',
          options: [
            O('甲', '只來自這隻 proc 常駐行程的 stdout、stderr，由起它的那一方接好；proc 要記就往 stderr 印，不自己另外開檔。', '不加東西就把「兩種說法、兩個寫的人」一起收掉。'),
            O('乙', 'proc 自己也可以開檔寫，規定一律附加、一次寫一整行。', '有人沒照做時，別人的行會整批不見（實測 4 萬行剩 2 萬），沒人發現。'),
            O('丙', '分兩個檔：kernel 接的一份、proc 自己記的一份。', '兩份要對著看。')
          ],
          recommend: '甲', note: '甲不加東西就收掉兩個寫的人；乙出錯時沒人發現。',
          preset: { answer: '甲', why: '第 142 段：「甲」（前一段第 141 段：「那就把X/log納入新一版的proc規範中，歸類爲proc子領域的東西」）' }
        },
        {
          id: 'log規範/Q2', title: '子領域能不能有自己的 log（你第 89 段擔心的那件事）',
          context: 'proto8 長出了 10 種 log 檔。這題決定 proto9 會不會再長一次。',
          options: [
            O('甲', '一隻 proc 只有一份；根基底下除了頂層的 `X/log`，不准放叫 `log`、`logs`、`*.log` 的東西；子領域要記就印到同一份、行首寫領域名；給程式讀的紀錄不叫 log。', '只有一份，找得到；子領域的行靠行首分。'),
            O('乙', '准 `X/<領域>/log`，照同一套規則。', '會慢慢長回 proto8 那樣。'),
            O('丙', '不管（現況）。', '同乙，更快。')
          ],
          recommend: '甲', note: '乙、丙就是 proto8 那 10 種檔長出來的路。',
          preset: { answer: '丙', why: '第 143 段：「不管。...啊我想到了，來個X/logs/資料夾，建議子領域放這裏，比如agent.log, kernel.log, agent/tools.log這樣。但只是建議。」',
            note: '不是原選項：規範不管，但給建議——子領域建議全往 X/log 寫，有特殊需求才放 X/logs/（例如 agent.log、kernel.log、agent/tools.log），或自己另外放（第 143、144 段）。寫進 proc v0.1.4 第 8 條。' }
        },
        {
          id: 'log規範/Q3', title: 'kernel 自己的 log 搬不搬到 `K/log`',
          context: '你第 104 段：「等以後log的規範出來後再允許放K/log」。',
          options: [
            O('甲', '搬，`K/kernel/log` 退場；agent 同時是 kernel 時只有一份，kernel 那部分行首寫 `kernel:`。', '沒有例外，`K log` 直接通。'),
            O('乙', '不搬，留 `K/kernel/log` 當第 2 題的唯一例外。', '之後別的領域會問「為什麼 kernel 可以」；agent 當 kernel 時還是兩份。')
          ],
          recommend: '甲', note: '甲沒有例外。',
          preset: { answer: '甲', why: '第 144 段：「甲...對，因爲嚴格來說，這些子領域，大多都基於proc規範」' }
        },
        {
          id: 'log規範/Q4', title: 'log 的格式與時間',
          context: '每一行長什麼樣子、要不要時間。',
          options: [
            O('甲', '自由文字、英文、不設等級；只有 aos 自己的程式記的行寫成 `時間 領域: 一句話`（UTC）；target 印的原樣進去。', '人好讀；target 照舊。'),
            O('乙', 'kernel 替每一行加時間。', 'kernel 要夾在中間；實測 kernel 一死，target 下一次印東西就失敗。'),
            O('丙', 'jsonl。', '人難讀，最容易被當成資料讀。'),
            O('丁', '不管（現況）。', '各寫各的。')
          ],
          recommend: '甲', note: '乙讓 kernel 死了會拖垮 target；丙人難讀、容易被當資料。',
          preset: { answer: '甲', why: '第 145 段：「都按照推薦」' }
        },
        {
          id: 'log規範/Q5', title: 'log 的上限與誰清',
          context: 'log 一直長，要不要有上限、誰來修。',
          options: [
            O('甲', '只在每次起之前修剪（超過 1 MiB 只留最後 64 KiB，數字 AI 取的）並寫分隔行；跑著時不設上限、自己負責；人可以隨時截成 0。', '不需要 kernel 常駐做 log 的事；以後要升成乙不衝突。'),
            O('乙', '跑著時 kernel 也定期修剪。', 'kernel 要常駐做事；proto8 的清道夫做過，一次都沒觸發。'),
            O('丙', '起之前把舊的改名成 `log.1`。', '多一個檔。'),
            O('丁', '不設（現況）。', '會一直長。')
          ],
          recommend: '甲', note: '甲不需要 kernel 常駐；proto8 的清道夫做過乙，一次都沒觸發。',
          preset: { answer: '甲', why: '第 145 段：「都按照推薦」' }
        },
        {
          id: 'log規範/Q6', title: '`X log` 怎麼讀',
          context: 'proc v0.1.3 已定 `X log` 印整份。',
          options: [
            O('甲', '印整份；要尾巴、跟著看就用 `tail -n 20 X/log`、`tail -f X/log`。', 'log 就是普通檔。代價：模型用工具叫 `X log` 會一次吞整份。'),
            O('乙', '有 `.sock` 的 proc 必須答 `log -n N`、`log -f`。', '每隻 proc 都要做，純檔的又做不到，同一句 `X log -n 5` 會有兩種結果。')
          ],
          recommend: '甲', note: 'log 就是普通檔；乙每隻都要做還會不一致。',
          preset: { answer: '甲', why: '第 145 段：「都按照推薦，但X log只印最後20行或最多1kb。」',
            note: '不是原選項：X log 只印最後 20 行或最多 1 KB（AI 讀法：取最後 20 行，超過 1 KB 只留最後 1 KB、從整行開始）；要看整份直接讀檔（cat、tail -f）。標甲只因為「要尾巴用 tail」那半照留。寫進 proc v0.1.4 第 7 條。' }
        },
        {
          id: 'log規範/Q7', title: '「程式不准靠 log」管不管測試',
          context: '原型 run.sh 現在有一項用 grep 去 log 抓 `BUG`。',
          options: [
            O('甲', '也管；run.sh 那項改走別處。只有檢查 log 規範本身的測試可以讀 log。', '測試也不靠 log。'),
            O('乙', '測試除外。', '那一項照舊。')
          ],
          recommend: '甲', note: '那一項現在很可能是「路徑過時、找不到檔所以過」，正好是靠 log 不可靠的例子。',
          preset: { answer: '乙', why: '第 145 段：「程式不准靠log這塊我們不管。」',
            note: '不是原選項：「程式不准靠 log」整條不要，測試也不管（標乙只因為測試照舊不受限）。一起來就死附最後幾行、沒收尾時請人看 log 是既有功能，照舊。' }
        }
      ]
    },

    {
      topic: '使用者專區',
      page: 'user-area.html',
      readme: R + '使用者專區調查-1207/README.md',
      intro: '使用者第 148～154 段已答完：第一版只做「使用者喬裝成普通 agent」，寫成使用者專區規範 v0.1.0，agent 執行中的本體跟著開 v0.1.15（擱著與重跑）、v0.1.16（`--from`），已寫進 user-advice。第 1、2、3、7 題標已答（第 3 題多了「沒寫由發起端用 `AOS_AGENT_SELF` 補」）；第 4、5、6 題（授權、不在、決策單）標「留」＝留到以後的版本，這一版不定。',
      questions: [
        {
          id: '使用者專區/Q1', title: '你用哪一種樣子混進 agent 群',
          context: '「把人類當 llm」：你要怎麼讓別的 agent 叫得到你。',
          options: [
            O('甲', '換腦：你穿一副普通 agent 的身體（U），它的腦（llm）接到你。別的 agent 叫 U 跟叫別隻一樣；隨時能換回模型。', '以後 agent 有的（mail、timer、hook 守門）你都有；要新開「使用者專區規範」，還要第 2 題的 agent 小版本。'),
            O('乙', '自己做殼：另寫一支只答 say／ask／listen／status 的 proc。', '一句一答最自然，但要先定「agent 最少要答哪些」（現在沒有），以後 agent 加的東西你都沒有。'),
            O('丙', '只做信箱：等 mail 條文。', '別人 say／ask 叫不到你。')
          ],
          recommend: '甲', note: '「喬裝打扮」就是穿一副 agent 的身體；選甲，丙在 mail 出來那天自動有。',
          preset: { answer: '甲', why: '第 125 段：「使用者專區那個我覺得好，就是把人類當llm」' }
        },
        {
          id: '使用者專區/Q2', title: 'agent 問了你、你還沒答，那一輪怎麼辦（第 1 題選甲才要答）',
          context: '模型幾秒就答，你可能幾小時後才答。問的人在這段時間拿到什麼。',
          options: [
            O('甲', '擱著：問的人馬上拿到返回碼 3（收下了、還沒答，別重送）；你答了那一輪才重跑。', '你看得到全部的題、先答哪題都行，kernel 重啟也不掉。要補 agent v0.1.12（llm 返回碼 3、`ctl retry`、llm 的 stdin 多一欄 `round`）；`retry` 是第 15 段延後的那項，這次重提，對普通模型也有用。'),
            O('乙', '扣著：問模型那一下一直不回，直到你答。', '只要補「llm 逾時能關」一句；但你一次只看得到一題，其他人的 ask 600 秒後被退回、題目消失。'),
            O('丙', '先不改 agent：在等的話全滾成一題、一個回答大家共用。', '你答了要等下一個人說話才送得出去。只適合原型第一步。')
          ],
          recommend: '甲', note: '甲看得到全部的題、重啟不掉。',
          preset: { answer: '甲', why: '第 153 段：「兩種合起來，主體用擱著。」',
            note: '第 148 段先提「say 的底層實現是寄信」、馬上回「對方已收到，請注意信件」，第 153 段改成主體用擱著，以後者為準。條文是執行中的本體 v0.1.15（版號 AI 取的，草擬佔位 v0.1.12 不用）。答案出來時沒人在 listen 要不要寄信：可選，規範不要求（「我們要不要寄信就隨意」）。' }
        },
        {
          id: '使用者專區/Q3', title: 'say／ask 要不要能帶「誰說的」',
          context: '你看到「可以 push 嗎」時，想知道是誰問的。',
          options: [
            O('甲', '不加。', '你看不出是誰問的。'),
            O('乙', '可選的 `--from <根基>`，自報、不驗，記進 history 那一則與事件；B 替你說話時自動帶你的身體。', '能造假，所以授權走第 4 題。改的是 agent 規範（v0.1.13），不只為人。'),
            O('丙', '必填。', '現有每個呼叫都要改。')
          ],
          recommend: '乙', note: '是給你看的，不是拿來驗的。',
          preset: { answer: '乙', why: '第 149 段：「甲。然後--from沒寫的話，就預設填入AOS_AGENT_SELF...這樣好嗎？」第 154 段：「可以，就這樣定。」',
            note: '當時 main 問的甲就是這裡的乙（可選、自報不驗）。他多加一條：沒寫 `--from` 時，由發起端用自己 env 的 `AOS_AGENT_SELF` 補（env 過不了 .sock，所以是發話那一邊的事；hook、人的殼沒有，不會自動帶）。條文是執行中的本體 v0.1.16（版號 AI 取的）。「沒寫就請對方改寄信」不進規範，要的人自己掛 hook。' }
        },
        {
          id: '使用者專區/Q4', title: '你的回答能不能當授權（鐵律 2 的「專區回信」在 proto9 換成什麼）',
          context: '有些事（push、刪檔）要你本人同意。proto8 靠專區回信驗。',
          options: [
            O('甲', '`B user verify` 返回碼 0 就算你本人的話，含 push、刪檔；Claude Code 照你在對話裡說的去答要標 `relay`，verify 不給過。', '等級同 proto8：擋得住轉述、改 history、換腦後的回答；擋不住會自己叫 `answer` 或改 B 檔案的 agent。要改 AGENTS.md 鐵律 2 那句（proto9 的隊伍）。'),
            O('乙', '同甲，但 relay 也給過。', '你整天在 Claude Code 裡，這最順；代價是分不出「你說的」與「它說你說的」。也要改鐵律 2。'),
            O('丙', 'proto9 不做驗證，授權只認你當場在對話裡說的。', '回家前在網頁按一下「可以 push」這種用法就沒了。'),
            O('留', '留到以後的版本：使用者專區第一版不定這題。', '第 150 段：「關於公告,授權,決策單這些先等等，我覺得這應該要是後續的新版規範才有的」。')
          ],
          recommend: '甲', note: '甲分得出「你說的」與「代打的」。',
          preset: { answer: '留', why: '第 150 段：「關於公告,授權,決策單這些先等等，我覺得這應該要是後續的新版規範才有的」',
            note: '不是原選項：留到使用者專區以後的版本。這版沒有留底、verify、relay；過渡期照舊用 proto8 的 aos-user 與它的 verify，AGENTS.md 鐵律 2 不改。' }
        },
        {
          id: '使用者專區/Q5', title: '你不在的時候',
          context: '你出門、睡覺時，agent 照樣會問你。',
          options: [
            O('甲', '題照收，問的人馬上拿到返回碼 3 和你的公告（例如「away until 2026-12-08T09:00: 回家了」）；回來一次看全部。', 'proto8「公告上線沒人通知 agent」的痛點順便沒了。'),
            O('乙', '不在就不收（返回碼不是 3），題不留。', '回來看不到你不在時誰問了什麼。'),
            O('丙', '換模型代班。', '代班答的驗不過、不能當授權，但問的人不驗就分不出來。v0.1.0 不做，要的人自己 `body rm` 再 `llm set`。'),
            O('留', '留到以後的版本：使用者專區第一版不定這題。', '第 150 段：「關於公告,授權,決策單這些先等等，我覺得這應該要是後續的新版規範才有的」。')
          ],
          recommend: '甲', note: '題不丟、問的人也知道你不在。',
          preset: { answer: '留', why: '第 150 段：「關於公告,授權,決策單這些先等等」',
            note: '不是原選項：公告與不在（away／back／door）留到使用者專區以後的版本。這版題照樣收（擱著），只是沒有公告。' }
        },
        {
          id: '使用者專區/Q6', title: '決策單（選項、推薦、白話說明、不回就照預設）放哪',
          context: 'proto8 專區有 `--kind decide` 的選項表。proto9 要不要搬、搬到哪。',
          options: [
            O('甲', '當成「一句話的內容格式」，另出一份小規範，跟 mail 一起談；這版只留位置，前端認得就畫成選項表。在那之前，要選項表的題照舊寄 proto8 專區。', '不是只給人用的格式，agent 之間也能用。'),
            O('乙', '`user` 領域專用（像 proto8 `aos-user send --kind decide`）。', '問的人要為人寫特例，跟喬裝相反。'),
            O('丙', '不搬，全部自由文字。', '沒有選項表。'),
            O('留', '留到以後的版本：使用者專區第一版不定這題。', '第 150 段：「關於公告,授權,決策單這些先等等，我覺得這應該要是後續的新版規範才有的」。')
          ],
          recommend: '甲', note: '甲不用為人寫特例。',
          preset: { answer: '留', why: '第 150 段：「關於公告,授權,決策單這些先等等」',
            note: '不是原選項：決策單留到使用者專區以後的版本。這版條文不留位置。' }
        },
        {
          id: '使用者專區/Q7', title: '能不能穿到現成的 agent 身上（臨時接管某隻的腦）',
          context: '例如某隻 agent 卡住了，你想進去替它答幾輪。',
          options: [
            O('甲', '可以：`body add` 對任何 agent 都能下，`body rm` 還回去；只有對方正在忙（不是 idle）時不換。', '代價：你那幾輪說的話之後算那隻 agent 說的（history 是它的）。'),
            O('乙', '只能穿專門為你起的那幾副（出廠定義 `$AOS_HOME/src/user` 起的）。', '只是規矩，擋不了真的要換的人。')
          ],
          recommend: '甲', note: '`llm set` 本來誰都能叫；甲把它變成有紀錄（`body ls`）的正路。',
          preset: { answer: '甲', why: '第 151 段：「我是希望可以穿到任何一隻閒着的agent身上」',
            note: '「閒著」＝status 第一行 idle（AI 讀法）。他說換 llm「不管是執行中替換，還是停下來替換都可以」：跑著時換已有；停著的現在叫不動、這版穿不上。第 162 段「都按推薦」：規範不加，「停著的穿不上」就是定案，要穿停著的先 `kernel start` 再 `llm set`（`body add`）。條文是使用者專區規範 v0.1.0 第 1 條。' }
        }
      ]
    },

    {
      topic: 'tools-call',
      page: 'tools-call.html',
      readme: R + 'tools-call調查-1207/README.md',
      intro: '使用者第 156～158 段已答完，條文已寫進 user-advice 的執行中的本體 v0.1.17（tools call）。4 題都標了已答：第 1、2、3 題照推薦；第 4 題第 157 段「都按推薦」之後，第 158 段改成不要 `via`，跟推薦不同，備註裡寫清楚了。',
      questions: [
        {
          id: 'tools-call/Q1', title: '`tools call` 的返回碼怎麼分',
          context: 'agent 第 5 條說「其他非 0：沒收下或沒做，可以再送」。但工具跑了才失敗時，它可能已經改了東西，不合這句。',
          options: [
            O('甲', '0＝工具成功；4＝工具跑了但失敗；其他非 0＝工具沒跑。', '只看一個數就知道能不能放心再送。第 5 條加一句，其他指令不受影響。工具原本的返回碼要看 tool 事件。'),
            O('乙', '照傳工具自己的碼（跟 kernel procs 一樣）。', '看得到工具的碼；但工具回 1、2、3 時，跟 agent 自己的碼分不開。'),
            O('丙', '只分 0 與非 0。', '不用加新數；但分不出該不該再送，第 5 條要寫例外。')
          ],
          recommend: '甲', note: '三個方案下，被 hook 擋都是非 0。proto8 是「擋下不算錯」，要照 proto8 請在備註說。',
          preset: { answer: '甲', why: '第 156 段：「他除了測試，還有給eca使用之外，感覺就沒啥用了。你說給人類用？人類會自己用shell下argv...。好，就用甲。」',
            note: '0＝工具跑了且成功；4＝工具跑了但失敗；其他非 0＝工具沒跑。被 hook 擋算非 0（沒說要照 proto8 的「擋下不算錯」）；數字 4 是 AI 取的。寫進執行中的本體 v0.1.17 第 2 條，v0.1.0 第 5 條從這版起多一句。前半是說這個指令主要給測試與 eca 用，人類會自己用 shell 下 argv，條文不因此改。' }
        },
        {
          id: 'tools-call/Q2', title: 'agent 在 paused 時，外面叫工具怎麼辦',
          context: '`tools call` 是從 agent 外面直接叫它登記的工具。',
          options: [
            O('甲', '照叫。', 'pause 管的是它自己的一輪；外面叫的不碰 history，「改 history 前先 pause 就安全」照樣成立。'),
            O('乙', '等到 resume 才跑。', 'pause 變成連外面叫的也停，eca 上 pause 也擋得住 CLI 叫 aos 工具；但呼叫的人會一直等，要再加 `-t`。'),
            O('丙', '拒絕（返回碼非 0）。', '不會卡；但 eca 的模型會看到一串錯誤，可能一直重試。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '甲', why: '第 157 段：「都按推薦」',
            note: '照叫。寫進 v0.1.17 第 3 條。' }
        },
        {
          id: 'tools-call/Q3', title: '外面叫的要不要記進 history',
          context: '模型下次會不會看到「有人從外面叫了工具」。',
          options: [
            O('甲', '不記，只發 tool 事件。', '模型不會看到不是它叫的呼叫；要讓它知道，自己 `history append` 或 `say` 一句。llm 的格式不用改。'),
            O('乙', '記一則，標「外面叫的」。', '模型下次看得到；但 llm 的格式要多一種 tool 則，各家 llm 小殼都要改；eca 的對話在 CLI 手上，做不到。'),
            O('丙', '預設不記，`--record` 才記。', '同乙，只是預設不記；多一個旗標。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '甲', why: '第 157 段：「都按推薦」',
            note: '不記，只發 tool 事件；也不算進 done 的 "tools"。寫進 v0.1.17 第 3 條。' }
        },
        {
          id: 'tools-call/Q4', title: 'hook 要不要分得出「模型叫的」與「外面叫的」',
          context: '擋危險工具的 hook（第 38 段乙）可能只想管其中一種。',
          options: [
            O('甲', '事件 JSON 多 `"via": "llm"`／`"call"`；順便把 before_tool、tool 的欄位（`name`、`args`、`id`、`ok`、`exit`、`result`）寫進條文（原型已經有）。', 'hook 可以只管其中一種；同時好幾個呼叫也對得起來。條文多四行。'),
            O('乙', '不分，欄位照舊不寫進條文。', '條文最短；但 hook 只能一視同仁。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '乙', why: '第 157 段：「都按推薦」；第 158 段改掉：「等等，剛剛那個hook分不分得出是誰叫的，我想了想，其實via這東西不需要。」',
            note: '跟推薦不同，也不完全是原選項：不加 `"via"`，hook 不分模型叫的與外面叫的，事件長得一樣（標乙只因為「不分」這點跟乙一樣）。但 before_tool、tool 的其他欄位（name、args、id，tool 再多 ok、exit、result）照樣寫進 v0.1.17 第 6 條、外面叫的 id 照樣由 agent 自己編——這是調度者的讀法（他只說不要 via），當面確認。沒有 via 之後，外面叫的 id 可能跟模型的撞號：第 162 段「條文這塊改成：建議避開」，執行中的本體 v0.1.19 第 6 條寫成「建議避開正在跑的工具呼叫的 id」。tools call 收不收 `--from`：第 162 段「都按推薦」，這版不收，等「--from 拉到通用那一層」想清楚再一起定。' }
        }
      ]
    },

    {
      topic: 'llm-kernel',
      page: 'llm-kernel.html',
      readme: R + 'llm-kernel調查-1207/README.md',
      intro: '使用者第 158～161 段已答完，條文已寫進 user-advice：新開 llm kernel 規範 v0.1.0～v0.1.3，agent 跟著開執行中的本體 v0.1.18。7 題都標了已答：第 1、3、4、5 題照推薦；第 2 題不是原選項（preset 的叫法）、第 6 題跟推薦不同（只記不擋＋hook）、第 7 題第三個數換成「被 hook 擋下」，備註裡寫清楚了。寫條文時碰到的 3 題（agent 的重試、hook 掛法字序、hook 找不到算不算擋）：第 168 段答了重試（照推薦：不自動重試，`llm_failed` 多帶 `exit`）與 hook 找不到（放行，不照推薦），寫進執行中的本體 v0.1.20、llm kernel 規範 v0.1.4；字序還沒問，在頁上「要你決定的」。',
      questions: [
        {
          id: 'llm-kernel/Q1', title: 'llm kernel 是什麼',
          context: '要一個地方統一管金鑰、排隊、用量、額度。這個東西長什麼樣。',
          options: [
            O('甲', '一隻 proc（叫它 L），它的 `llm call` 就是一個 llm；管理在 `L llm <子指令>`、資料在 `L/llm/`。', 'agent 不用改；金鑰、隊伍、帳、額度都在這一隻。代價：「kernel」在這裡是另一個意思（條文寫明）；L 掛了大家都問不成。'),
            O('乙', '真的 kernel：`L kernel exec` 起每個後面一隻 proc。', '名字對得上；後面一個壞了不拖別的。但 kernel 規範整套要做，條文、程式多一倍；隊伍與帳照樣要另寫。'),
            O('丙', '不做，交給 LiteLLM；規範只寫一句「金鑰只在 llm 那邊」。', '不用寫程式；但規範綁一家；要分人就得把它發的鑰匙放進 agent 的 `llm set` 參數。')
          ],
          recommend: '甲', note: '第 9 段你已經定「llm 是一個可呼叫的東西」，甲只是讓它多做幾件事；以後要乙的好處，把後面用 kernel 起、名單指過去就好。',
          preset: { answer: '甲', why: '第 158 段：「…而llm這塊，則是llm領域下的kernel。…llm kernel就是作爲中間的降壓器，在llm呼叫請求進入最後端點前，做一些排程管理。」第 159 段：「都按推薦。」',
            note: '一隻 proc 擋在端點前、背後接真正的端點。定位句照第 158 段重寫：llm 領域的 kernel、管資源和排程、端點前的降壓器；「不是 kernel 規範的 kernel」那種口氣拿掉。「管的不是 proc，所以沒有 exec、kill、ls」是調度者的讀法。全名寫進 kernel 規範那句沒答，kernel 規範不動。寫進 llm kernel 規範 v0.1.0 開頭。' }
        },
        {
          id: 'llm-kernel/Q2', title: '問模型的那一下怎麼叫',
          context: '兩個做法功能完全一樣，只差寫法。',
          options: [
            O('甲', '`L llm call --model x`', '所有呼叫都是「領域＋子指令」，沒有例外；跟人腦的 `B user brain` 同形狀；人只打 `L llm` 會印用法。代價：`llm set` 多打 `llm call`。'),
            O('乙', '`L --model x`（argv 空或以 `-` 開頭就是問模型）', '「L 自己就是一個 llm」最好懂、最短；但多一條「第一個字是不是 `-`」的規則；人只打 `L` 會卡著等 stdin。')
          ],
          recommend: '甲', note: '甲多兩個字，換到一致。',
          preset: { answer: '甲', why: '第 160 段：「參數這塊希望是L llm call aaa，這個aaa就是某個preset。然後可以配上--temperature, --reason high這類，接在preset後面，沒設preset的話要設--model。」第 161 段：「一些常用的也補上吧，啥top k的。--reason改成--effort。」',
            note: '不是原選項：`L llm call <preset> [旗標…]`，旗標蓋過 preset；不用 preset 就 `L llm call --model <模型> [旗標…]`；兩個都沒給是叫法不對，沒有預設模型（標甲只因為 `llm call` 這半照留）。`--model` 是 L 登記過的模型名。規範定的旗標：`--model`、`--temperature`、`--top-p`、`--top-k`、`--max-tokens`、`--effort`（`--top-p`、`--max-tokens` 是 AI 取的），其他由實作加，不認得的算叫法不對。寫進 v0.1.0 第 1～3 條。' }
        },
        {
          id: 'llm-kernel/Q3', title: '做到哪一版',
          context: '五版依序：名單 → 金鑰 → 排隊 → 用量 → 額度。每一版都能單獨停。',
          options: [
            O('甲', '五版都要，一版一版做。', '多隻共用、查得到誰用多少、有上限。條文約 50 行、原型約 235 行。'),
            O('乙', '只到 v0.1.1（名單與金鑰）。', '「金鑰只在 llm 那邊」（第 40 段）成立；沒有隊伍與帳，多隻一起問時上游限流就各自失敗。')
          ],
          recommend: '甲', note: '第 124 段「剩下的都得做」。',
          preset: { answer: '甲', why: '第 160 段：「都按推薦。」第 161 段（版本順序那個邊緣）：「都按推薦。」',
            note: '全做，順序重排：v0.1.0 定位＋名單＋preset＋call＋排隊＋返回碼、v0.1.1 金鑰、v0.1.2 用量（只記不擋）、v0.1.3 hook。版號 AI 取的。' }
        },
        {
          id: 'llm-kernel/Q4', title: '排隊要不要分先後',
          context: '好幾隻 agent 同時要問模型時，誰先。',
          options: [
            O('甲', '不分，先來先送，整隻一個同時上限。', '最好懂；有人在等的那隻，可能排在跑背景的後面。'),
            O('乙', '加 `--pri high`，排前面，不搶正在送的。', '有人等的可以先；但誰都能自己加，大家都加就等於沒有。'),
            O('丙', '排滿就拒（排隊上限）。', '不會越排越長；但 agent 那一輪直接失敗，要等人再說話。')
          ],
          recommend: '甲', note: 'proto9 還沒有「誰比較急」的來源，有了再開一版。',
          preset: { answer: '甲', why: '第 160 段：「都按推薦。」第 159 段（上限與重試的邊緣）：「都按推薦。邊緣二這塊，重試確實該agent這邊處理。」',
            note: '先來先送、不分先後；上限只管同時幾個在送。L 不自己重試，上游說太快了也直接回 1；agent 那邊的重試現行條文沒有，還沒問。寫進 v0.1.0 第 4、5 條。' }
        },
        {
          id: 'llm-kernel/Q5', title: '怎麼知道是誰在叫',
          context: '`.sock` 本來就看不出是誰連進來。',
          options: [
            O('甲', '自己報 `--from <名>`，不驗；可以是一個詞或 agent 的根基。', '隊伍、帳看得到名字；每人額度擋得住失手；跟使用者專區的 `say --from` 同一個字。可以冒名、可以不報。'),
            O('乙', '不分。', '少一個修正；查不出是哪一隻燒的，額度只能設總量。'),
            O('丙', '每人一個入口 `L/llm/as/<名>.sock`。', '不用每次帶名字；但同一個帳號照樣能連別人的；多一堆 sock。')
          ],
          recommend: '甲', note: '甲最省，而且不假裝擋得住。',
          preset: { answer: '甲', why: '第 160 段：「都按推薦。…--from這塊感覺可以拉抬到通用函數規範那邊...初步想法啦，先幫我記起來」',
            note: '`--from` 自報、不驗、可不寫，沒寫記成 `-`；agent 叫 llm 沒人替它補，寫在 `llm set` 那行。拉到「通用函數規範」只記成想法（「通用函數規範」＝呼叫格式那一層是調度者的讀法），沒寫條文。寫進 v0.1.0 第 3 條。' }
        },
        {
          id: 'llm-kernel/Q6', title: '額度的單位與用完怎麼辦',
          context: '',
          options: [
            O('甲', 'token、每天 UTC 0 點（台灣早上 8 點）重新算、用完就擋（返回碼 4，說何時重新算）。', '有真的上限；到頂之後那隻當天問不成，要人去 `budget set`。'),
            O('乙', '只記不擋。', '不會有人被卡住；燒過頭要靠人自己看 `tokens`。'),
            O('丙', '用錢算。', '跟帳單對得上；要一張價目表，還要跟著上游改價。')
          ],
          recommend: '甲', note: 'token 是上游直接給的數字，不用另外維護東西。',
          preset: { answer: '乙', why: '第 160 段：「然後額度這塊先只記不擋，啊對，可以加上hook機制，要擋的話自己設。」',
            note: '跟推薦不同：只記不擋（乙），再加 hook（不是原選項）。流水帳與 `llm tokens` 留著，`budget`、`limits`、返回碼 4 拿掉（v0.1.2）。要擋的掛 `before_call` hook（照 agent 那套：進隊伍前問、JSON 不帶對話內容、非 0 就擋、只擋不改參數），hook 裡自己叫 `L llm tokens` 看數字（v0.1.3）。' }
        },
        {
          id: 'llm-kernel/Q7', title: '失敗的返回碼分不分',
          context: '腳本與掛在 `llm_failed` 的 hook 要知道該等、該改，還是明天再來。',
          options: [
            O('甲', '分：1 沒問成（晚點再試）、2 叫法不對（改了才會好）、4 額度用完（明天才會好）；3 L 自己不用，後面回 3 原樣轉。', '腳本與 hook 知道要不要等、要不要改。條文多三行。'),
            O('乙', '只分 0 與非 0（同 kernel）；後面回 3 照樣原樣轉。', '最短；要分只能讀英文訊息。')
          ],
          recommend: '甲', note: '使用者專區已把 llm 的 3 定成「擱著」；原型 litellm 小殼現在就是 1＝上游失敗、2＝叫法不對。',
          preset: { answer: '甲', why: '第 160 段：「都按推薦。」第 161 段（被擋下專用一個數那個邊緣）：「都按推薦。」',
            note: '分，但第三個數換了意思：額度不擋了，4 拿掉；被 hook 擋下專用 5（再試也沒用；不用 3 擱著、不用 4 tools call，數字 AI 取的）。0 回了、1 沒問成、2 叫法不對；3 L 自己不用、後面回 3 原樣轉。寫進 v0.1.0 第 5 條、v0.1.3 第 3 條。' }
        }
      ]
    },

    {
      topic: 'timer',
      page: 'timer.html',
      readme: R + 'timer調查-1207/README.md',
      intro: '使用者第 163、164 段已答完，條文已寫進 user-advice：新開 agent規範v0.1.0・timer，agent 跟著開執行中的本體 v0.1.19。5 題都標了已答，都照推薦；第 2 題多一個選項（`--missed skip` 錯過了不補），備註裡寫清楚了。`before_timer_exec`、kernel 的 timer 這版不做，記成以後的。寫條文時碰到的 2 題（skip 管不管只叫一次的、返回碼 3 算不算失敗）第 171 段「都按推薦」：都照現在寫，條文不改。',
      questions: [
        {
          id: 'timer/Q1', title: '到點能叫什麼',
          context: '11-10 你說過「改成寄信、不要跑任意 aos 函數」；第 115 段的甲原文是「到點照呼叫格式叫一次」。',
          options: [
            O('甲', '任何呼叫：`-- <根基> [argv…]`，stdin 存下來每次交過去。叫自己、叫別隻、叫 `kernel wake`、跑程式都一行。', '代價：到點那一下不經過 before_tool。'),
            O('乙', '只對自己 say 或 emit。', '合 11-10 的字面；條文少約 7 行、原型少約 100 行；叫別人、叫醒子 agent 要多寫一支 hook。'),
            O('丙', '只發一個事件，全部靠 hook。', '最少；什麼都要寫 hook。')
          ],
          recommend: '甲', note: '11-10 是在 proto8 說的，那時寄信和跑函數是兩條路；proto9 裡 say 本身就是一次呼叫。`hook add` 本來就能掛任意程式，沒有多開洞。',
          preset: { answer: '甲', why: '第 163 段：「甲」。第 164 段：「有需要的話再去提供before_timer_exec就好，以後再說。」',
            note: '到點可以叫任何呼叫（`-- <根基> [argv…]`，add 時的 stdin 存下每次交過去）；到點那一下不經過 before_tool。要攔的 `before_timer_exec` 這版不做，記進「先放著的」。寫進 timer v0.1.0 第 2、4 條。' }
        },
        {
          id: 'timer/Q2', title: 'agent 停著、睡著時錯過的',
          context: '',
          options: [
            O('甲', '有錯過才補一次，錯過幾次都一次，之後回到原本的格子。', 'proto8 的 clock_register 就是這樣。'),
            O('乙', '重複的每次起來都先叫一次（你 11-11 給 on_clock 定的「一起來立刻跑一次」）。', '「每天 9 點提醒」每次重起也會多叫一次。'),
            O('丙', '不補：重複的跳過，只叫一次的照叫。', '錯過就沒了。')
          ],
          recommend: '甲', note: '乙那種「起來就跑」，以後用 started 事件（B5）掛 hook 就有。',
          preset: { answer: '甲', why: '第 164 段：「這四題都按推薦。不過2.錯過了要不要補，我希望能有選項。」',
            note: '照推薦，再加一個選項：`timer add --missed once|skip`，不給就是 once（補一次、錯過幾次都一次、回到原本的格子），skip 不補、照格子排下一個；ls 多一欄看得出是哪一種。選項掛在每一個 timer、add 時給、兩個值是調度者的讀法；旗標名 AI 取的。只叫一次的不看 `--missed`、照補一次（照「不補」那個選項的字面）；第 171 段「都按推薦」：照這樣。寫進 timer v0.1.0 第 2、3、5 條。' }
        },
        {
          id: 'timer/Q3', title: 'timer proc 對外算什麼',
          context: '你說它「就算做自身的一部分」。',
          options: [
            O('甲', 'agent 的一部分、不是根基，沒有自己的 ctl、state、log；只保證 `X agent timer`、`X/agent timer`，都經 agent 轉。它掛了，agent 自己回錯、再開一隻。', '對外只有 agent 一張臉。'),
            O('乙', '同甲，但也保證 `X/agent/timer <子指令>` 直通。', '少轉一手；它掛了時直通的人連不上，沒人回英文說明。'),
            O('丙', '算一隻 aos proc（ctl stop、state、log）。', '名單得放 `X/agent/timer/timer/`；沒收尾時呼叫的人被叫去看 `X/agent/timer/log`，跟 log 規範「子領域不另開 log」打架。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '甲', why: '第 164 段：「這四題都按推薦。」',
            note: 'timer proc 是 agent 的一部分、不是根基，沒有自己的 ctl、state、log；外面一律經 agent。起來的順序 收話 → 叫醒子 proc → started → 開 timer（AI 取的）。寫進 timer v0.1.0 第 1 條、執行中的本體 v0.1.19。' }
        },
        {
          id: 'timer/Q4', title: '時間寫法收不收 cron',
          context: '',
          options: [
            O('甲', '這版只有 `--every`、`--after`、`--at`。「每天 9 點」寫成 `--at 09:00 --every 1d`。', '「平日 9 點」寫不出來。'),
            O('乙', '加 `--cron`，五欄用 `_` 接（`0_9_*_*_1-5`；參數不能帶空白）。', '多約 3 行條文、約 60 行程式。')
          ],
          recommend: '甲', note: 'proto8 出廠的定時全是「每隔多久」；以後加 cron 不會打破舊的。',
          preset: { answer: '甲', why: '第 164 段：「這四題都按推薦。」',
            note: '這版只有 `--every`、`--after`、`--at`，不收 cron。寫進 timer v0.1.0 第 2 條。' }
        },
        {
          id: 'timer/Q5', title: '叫失敗了，誰知道',
          context: '只叫一次的 timer 叫完就不在名單上了。',
          options: [
            O('甲', '只記：ls 的上次返回碼、log 一行。', '只叫一次的失敗了沒人知道。'),
            O('乙', '甲＋用 emit 發 `timer_failed`（名字、目標、返回碼、輸出最後幾行），hook 接得到。', '不加內建事件名，跟 goal 的 goal_paused 同一招。'),
            O('丙', '連續失敗 N 次就自己停用。', '會安靜地不見。')
          ],
          recommend: '乙', note: '只叫一次的叫完就不在名單上，不發事件就沒人知道它失敗了。',
          preset: { answer: '乙', why: '第 164 段：「這四題都按推薦。」',
            note: '不重試；記下上次返回碼、log 一行（照 proc v0.1.4，行首 `timer:`），再用 emit 發 `timer_failed`。返回碼 3 也算失敗（擬稿字面）；第 171 段「都按推薦」：照這樣。寫進 timer v0.1.0 第 3、6、7 條。' }
        }
      ]
    },

    {
      topic: '檢查時呼叫',
      page: 'check-calls.html',
      readme: R + '檢查時呼叫調查-1207/README.md',
      intro: '第 165～167 段換了方向：不改介面通用規範、不綁 iface-check，另開「介面檢查程式規範」；第 173 段答完，條文已寫進 user-advice（介面檢查程式規範 v0.1.0～v0.1.2，配套 proc v0.1.5、kernel v0.1.9、原始碼 v0.1.6）。原草擬的 Q1～Q5 不問了（備註寫了各自落到哪）；N1～N3 是重擬稿的 3 題，當面答過，標已答。timeout 可設、預設 3 秒，整次合計與 `C iface timeout` 子指令是 AI 的讀法。',
      questions: [
        {
          id: '檢查時呼叫/Q1', title: '「哪些呼叫算唯讀」寫在哪',
          context: '檢查程式只准叫唯讀的呼叫，得有一張表說哪些是。',
          options: [
            O('甲', '介面規範 v0.2 裡一次列完現有的；以後各領域開新版自己寫「唯讀：…」，寫了以它為準。', '今天就能用，表以後慢慢搬回各領域。'),
            O('乙', '各領域現在就各開一版自己標，介面規範只寫定義。', '一次多六個版號。'),
            O('丙', '不列表，照名字認。', '`S agent ask`、`listen`、`eca watch` 會被算成唯讀。')
          ],
          recommend: '甲', note: '',
          preset: { answer: "跳過", why: "第 165、166 段：「…不是要直接露出表，而是要能夠透過一套類似增刪查改的方式…比如對於唯讀這塊規則，能夠用readonly ls的方式列出」",
            note: "不問了（方向換了，不是原選項）：哪些唯讀寫在介面檢查程式自己的 `readonly` 規則裡，從外面用 `C iface readonly ls|add|rm` 看與改（介面檢查程式規範 v0.1.1）；不寫在介面通用規範。" }
        },
        {
          id: '檢查時呼叫/Q2', title: '檢查程式什麼時候可以對 target 叫唯讀呼叫',
          context: 'target 可能只是一支普通程式，不認得 `state` 這種參數。',
          options: [
            O('甲', '先看檔：位置或樣子說它是那個領域的，或已知是 proc，才叫；看不出來就不叫、答不合。proc、kernel、原始碼各開一小版答應「不認得的呼叫不做事」。', '不會去跑一支不知道是什麼的程式。'),
            O('乙', '都可以叫。', '普通程式會被拿 `state` 這種它不認得的參數執行一次。')
          ],
          recommend: '甲', note: '',
          preset: { answer: "跳過", why: "第 166 段「都按推薦」（「先看檔才叫」變成表的內容）；第 173 段「都按推薦」",
            note: "不問了（方向換了）：「先看檔才叫」變成每支檢查程式自己的 `kind` 認法，寫在 `kind ls` 的「怎麼認」那一欄（v0.1.2）；甲裡的配套三小版照開（N2）：proc v0.1.5、kernel v0.1.9、原始碼 v0.1.6。" }
        },
        {
          id: '檢查時呼叫/Q3', title: '要「會改東西的呼叫」才判得出來時（例如驗 `ctl stop` 真的會停）',
          context: '',
          options: [
            O('甲', '檢查不准；那叫測試，對自己起的那一隻做。檢查的 ok 只代表看得到的部分對。', '就是 A4 原本甲那句「真的起起來試的另叫測試」。'),
            O('乙', '准，但做判斷的人要明講（iface-check 多一個旗標）。', 'iface-check 看不到檢查程式叫了什麼，守不住。'),
            O('丙', '介面自己宣告「我要戳」，沒給旗標就判不了。', '要先定宣告寫在哪。')
          ],
          recommend: '甲', note: '',
          preset: { answer: "甲", why: "第 166 段：「都按推薦」（「動手的叫測試」留在規範）",
            note: "寫死在介面檢查程式規範 v0.1.0 第 5 條：要會改東西才判得出來的叫測試，只對自己起的那一隻做；check 不做測試。" }
        },
        {
          id: '檢查時呼叫/Q4', title: '`iface-check --wait` 時間到，檢查程式還沒答',
          context: '',
          options: [
            O('甲', '照舊：殺掉、算不合（返回碼 1）。', '卡住會被當成長得不對。'),
            O('乙', '殺掉、算判不了（返回碼 2、`error: … timed out`）。', '跟 iface-check 規則 3、iface-test 一致。')
          ],
          recommend: '乙', note: '卡住多半是對方不在或太忙，不是長得不對。',
          preset: { answer: "乙", why: "第 166 段：「都按推薦」（「等太久算判不了」留在規範）；第 173 段：「然後關於timeout這塊我希望可以設置，預設3秒。」",
            note: "寫死在 v0.1.0 第 3 條：等太久算判不了（error:、回 2）。時間：一次 check 合計最多 T 秒、T 預設 3 秒；`check -t S` 只管這一次；`C iface timeout [S]` 看與改預設值（第 4 條）。「合計」與 `timeout` 子指令是 AI 的讀法（main 問了沒回，當面說照推薦寫，他沒反對）。" }
        },
        {
          id: '檢查時呼叫/Q5', title: '「誰是什麼」的程式（iface-who）走哪些地方',
          context: '全景頁要知道「現在這棵樹裡有誰」。',
          options: [
            O('甲', '只照 kernel 的名單往下。', '每一隻都有依據、狀態現成；沒掛在任何 kernel 底下的看不到。'),
            O('乙', '整棵檔案樹都走。', '找得到散落的原始碼夾、工具；慢，大多數檔只能看樣子猜。')
          ],
          recommend: '甲', note: '名單就是「現在有誰」的答案。',
          preset: { answer: "跳過", why: "第 166 段：「都按推薦」（iface-who 這版不進規範）",
            note: "不問了：`iface-who` 是實作，不進規範；要做照舊可以做，走哪些地方到時候再定。" }
        },
        {
          id: '檢查時呼叫/N1', title: '（重擬稿第 1 題）問「它是不是 agent」，怎麼叫',
          context: '介面檢查程式規範 v0.1.2：檢查程式自己認得的種類列在 `kind ls`。',
          options: [
            O('甲', '給種類名：`C iface check agent <target>`；以 `/` 開頭的是物件 A，一律是「拿別人的介面來判」。', '`$AOS_HOME/iface/agent` 這類檔不再必要；一眼分得出自己的（名字）與外來的（路徑）。'),
            O('乙', '只收路徑：`C iface check $AOS_HOME/iface/agent <target>`，`kind ls` 多一欄對應的介面檔。', '同一支檔換個路徑就變成外來的，要拿路徑去對表。')
          ],
          recommend: '甲', note: '短、不靠路徑。',
          preset: { answer: '甲', why: '第 173 段：「都按推薦，rules留著。」', note: '寫進 v0.1.2 第 2、4 條。' }
        },
        {
          id: '檢查時呼叫/N2', title: '（重擬稿第 2 題）proc、kernel、原始碼各開一小版「不認得的呼叫不做事」',
          context: '',
          options: [
            O('甲', '照開，跟這份分開進、不互等。', '出廠那支可以對已知是 proc 的直接問「你是不是 agent」，沒擺 `X/agent/` 夾的也認得出來；原型已經這樣做。'),
            O('乙', '不開。', '出廠那支只能靠看檔認。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '甲', why: '第 173 段：「都按推薦」', note: 'proc v0.1.5、kernel v0.1.9、agent 原始碼 v0.1.6（版號是各系列下一個空號，AI 取的）。' }
        },
        {
          id: '檢查時呼叫/N3', title: '（重擬稿第 3 題）介面（A）的入口要不要也收 `.sock`',
          context: '',
          options: [
            O('甲', '這版不放寬：只認可執行檔（A 本身、`A/.iface`、`A/.exec`）。', '活的東西想當介面，要另外放一支可執行的小殼。'),
            O('乙', '放寬：A 是 sock 或資料夾有 `.sock` 時也當入口，要開介面通用規範新版。', '拿一個活的 kernel 夾當介面，會真的送一個呼叫給它。')
          ],
          recommend: '甲', note: '還沒有人需要活的介面。',
          preset: { answer: '甲', why: '第 173 段：「都按推薦」', note: '寫進 v0.1.0 第 1 條一句：A 的入口照介面通用規範，`.sock`、`.in/.out` 這版不認。' }
        }
      ]
    },

    {
      topic: '比佈局常用詞',
      page: 'layout-words.html',
      readme: R + '比佈局常用詞調查-1207/README.md',
      intro: '使用者第 169、170 段已答完，條文已寫進 user-advice：介面通用規範 v0.2（比佈局的詞），另開呼叫格式 v0.0.12、kernel 規範 v0.1.8（`.sock` 要收拾乾淨）。5 題都標了已答：第 1 題乙，但寫法是 `.aosm` 指到 iface 領域的 meta；第 2 題不是原選項（兩張名單＋`all_optional`）；第 3、4 題照推薦；第 5 題先放著。備註裡寫清楚了。寫條文時碰到的 4 題（meta 在同層算不算成員〔調度者的讀法〕、`"meta"` 的寫法、target 同名的 meta、kernel 再起時掃不掃）第 177 段「都按推薦」：都照現在的寫法，條文不改；kernel 再起時不掃（第 182 段停的時間差講完後確定，調度者的讀法）。',
      questions: [
        {
          id: '比佈局常用詞/Q1', title: '這幾個詞（可有可無、不准多、每個都合、要叫得動）寫在哪',
          context: '拿資料夾當介面去比時，要有地方說「這一夾怎麼讀」。',
          options: [
            O('甲', '介面夾每一層自己的 `.aosm`，收在一個鍵 `"layout"`。', '介面這邊的 `.aosm` 壞了從提醒變成回 2；不用等 meta。只佔一個鍵，跟 `"lookup"` 同類。'),
            O('乙', '`.aosm` 只寫 `"layout": "<檔路徑>"` 指過去，詞寫在那個檔（meta）。', '`.aosm` 維持只指路；每個用詞的子夾多一個檔，檔名、放哪要再定。'),
            O('丙', '資料夾介面不學，要用就在那一格放 schema-check 的 JSON。', '零新條文；資料夾介面照舊說不出、看不穿。')
          ],
          recommend: '甲', note: '「拿去比時怎麼讀這一夾」不屬於哪個領域，照第 57 段的標準算通用。',
          preset: { answer: '乙', why: '第 169 段：「1.乙。」第 170 段：「2.啊？那不如.aosm裏面寫一個指向iface領域的meta的路徑，然後在裏面寫這類規則。」',
            note: '跟推薦不同。乙，但指過去的不是一個 layout 檔，而是 iface 領域的 meta：介面夾每層的 `.aosm` 寫 `"meta": {"iface": "<路徑>"}`（寫法 AI 取的），meta 是一份 JSON，詞收在它的 `"layout"` 裡；`.aosm` 照舊只指路。meta 就在同一層時不算成員，是調度者的讀法（第 170 段「啊？」回的是這個麻煩），要當面確認。寫進介面通用規範 v0.2 第 5 條開頭。' }
        },
        {
          id: '比佈局常用詞/Q2', title: '可有可無怎麼寫（12-05 第 39 段你選過「照抄 required」）',
          context: '注意：這題的推薦跟你那次選的不同。那次之後入口搬到 `A/.iface`、`A/.exec`，這兩個名字放不進介面夾。',
          options: [
            O('甲', '`"optional"` 列例外：沒列的照舊必須有；同一個名單也能點到介面夾放不進去的名字。', '出錯時會報 missing。（跟那次不同）'),
            O('乙', '`"required"` 列必須的，寫了之後沒列的全變可有可無。（維持那次）', '字跟 JSON Schema 一樣；要再加一個名單點放不進去的名字；多放一格忘了補會安靜變鬆，沒人知道。')
          ],
          recommend: '甲', note: '甲出錯時會報 missing，乙出錯時沒人知道。',
          preset: { answer: '甲', why: '第 169 段：「2.甲乙都可，額外添加一個all_required。」第 170 段：「1.那還是叫all_optional吧，默認就是false。」',
            note: '不是原選項（標甲只因為 `"optional"` 那張照留）：`"optional"`、`"required"` 兩張名單都有，再加總開關 `"all_optional"`——不寫或 false＝沒被點名的都必須有（＝v0.1），true＝都可以缺。兩張名單在 true、false 時都能寫、同一個名字兩張都有算寫錯，是 AI 取的。寫進 v0.2 第 5 條 a。' }
        },
        {
          id: '比佈局常用詞/Q3', title: '「每個成員都合某介面」管不管有點到的成員',
          context: '',
          options: [
            O('甲', '只管沒點到的（JSON Schema、schema-check 現在的讀法）。', '一層裡可以同時有固定成員與名冊；第 9 條寫得出。'),
            O('乙', '點到的也要合（TypeScript 的讀法）。', '一層只能放同一種東西；第 9 條寫不出。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '甲', why: '第 169 段：「剩下都用推薦。」',
            note: '`"others"` 只管沒被點到的成員；被點到＝A 這層有同名的格，或列在 optional、required、callable。寫進 v0.2 第 5 條 b。' }
        },
        {
          id: '比佈局常用詞/Q4', title: '「要叫得動」怎麼判',
          context: '',
          options: [
            O('甲', '只看得到的：可執行檔、sock，或資料夾有 `.exec`、`.sock`、`.in`＋`.out`；不去叫。', '`--run=no` 也判得出；`.sock` 檔還在、程式已死時會判成叫得動（活不活著是 proc 的 `state` 在答）。'),
            O('乙', '真的叫一次。', '判得準；會動到對方，要等「檢查時准做哪些呼叫」那版先定。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '甲', why: '第 169 段：「剩下都用推薦。4.所以通用呼叫那邊要說一下，.sock記得要收拾乾淨。」第 170 段：「3.甲」',
            note: '`"callable"` 只看不叫（v0.2 第 5 條 c）。另外為了不被死掉的 `.sock` 騙：呼叫格式 v0.0.12 第 3 條，正常停的自己拿掉 `.sock`、`.in`、`.out`；kernel 規範 v0.1.8，被硬殺的由管它的 kernel 收（第 170 段③甲）。範圍、時機等細節 AI 取的；kernel 自己被硬殺、再起時掃不掃還沒問。' }
        },
        {
          id: '比佈局常用詞/Q5', title: 'layout-check 跟這些詞的關係',
          context: '',
          options: [
            O('甲', '`$AOS_HOME/iface/root/` 是第 9 條的正本，layout-check 只替每個根基跑一次 iface-check。', '以後頂層多名字只改一行名單；順便補上 `status`、`ctl`、`cwd`、`X/<領域>.sock`；layout-check 要有 iface-check 才能跑。'),
            O('乙', 'layout-check 照舊自己判，`iface/root/` 只當說明。', '兩份要人工同步（現在的程式已經漏了三個名字）。'),
            O('丙', '兩邊不相干，這版不寫 `iface/root/`。', '新詞沒有第一個真用戶。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '丙', why: '第 169 段（main 問時已改推薦「先放著，這版只定詞，不動 layout-check」）：「5.好，先放着」',
            note: '不是原選項（標丙只因為「這版不寫 `iface/root/`」這點一樣）：先放著，這版只定詞本身，layout-check 不動、不改用這些詞寫；`iface-ls`、`schema-check` 的句子也不進條文（程式的事）。記進 user-advice「先放著的」。' }
        }
      ]
    },

    {
      topic: '複合領域盟約',
      page: 'compound-pact.html',
      readme: R + '複合領域盟約調查-1207/README.md',
      intro: '第 174 段：「…複合領域盟約這東西我只是一個初步構想…先寫一份idea草稿就好，不急着定。」整份是想法草稿、不進條文，6 題不問了。他定了的兩件寫在 Q4、Q6 的備註：兩個 pause 是不同的東西（執行中的本體 v0.1.21）；`AOS_KERNEL` 規範不管。Q5 停的時間差另有 fable 在想。',
      questions: [
        {
          id: '複合領域盟約/Q1', title: '盟約寫在哪',
          context: '一個根基同時是 proc、kernel、agent 時，幾份規範怎麼疊在一起。第 60 段原話是「再去出一版新規範」。',
          options: [
            O('甲', '新開一份「盟約規範」：總則九條＋盟約一；proc、kernel、執行中的本體各補一小版。', '照第 60 段。'),
            O('乙', '寫進呼叫格式 v0.0.12。', '不多一個系列；呼叫格式會多出跟「怎麼叫」無關的條文，各系列的「依」也要推一版。'),
            O('丙', '不寫總則，只補洞。', '約 10 行；下一個複合（eca、使用者專區）來時要再問一次。')
          ],
          recommend: '甲', note: '',
          preset: { answer: "跳過", why: "第 174 段：「1.寫多大...老實說，複合領域盟約這東西我只是一個初步構想，目前還沒遇到一個真的需要這個的狀況，我是覺得先寫一份idea草稿就好，不急着定。」",
            note: "不是原選項：先寫一份想法草稿，不進條文、不開版號。" }
        },
        {
          id: '複合領域盟約/Q2', title: '兩份規範說法不一樣時以誰為準',
          context: '',
          options: [
            O('甲', '被疊的贏（呼叫格式 > proc、kernel > agent > eca）；疊上去的只能加，要改就到被疊的那個系列開新版。', 'cwd 與 src 都是照這樣做的。'),
            O('乙', '疊上去的可以蓋掉，寫明蓋哪一條。', '之後看 proc 規範的人要先知道它上面疊了什麼。'),
            O('丙', '一律日期晚的贏。', '要看日期才知道哪條算數。')
          ],
          recommend: '甲', note: 'agent 想讓出 cwd，是自己開新版讓，不是去改 proc。',
          preset: { answer: "跳過", why: "第 174 段（整份當想法草稿）",
            note: "不問了，留在草稿。" }
        },
        {
          id: '複合領域盟約/Q3', title: '一個根基合哪幾份規範，怎麼讓人與程式知道',
          context: '',
          options: [
            O('甲', '不另外宣告：頂層有 `X/<領域>/` 就是合那個領域，有 `X/state` 就是 proc；版號根基上不寫。', '零新東西。'),
            O('乙', 'proc 多一個可選的 `X specs`，一行一份「規範名 版號」。', '看得到版號；多一個呼叫。'),
            O('丙', '寫在 `.aosm` 的一個鍵裡。', '多一個鍵。')
          ],
          recommend: '甲', note: '現在沒有程式要讀版號；檢查時呼叫的擬稿也是先看領域夾。',
          preset: { answer: "跳過", why: "第 174 段（整份當想法草稿）",
            note: "不問了，留在草稿。" }
        },
        {
          id: '複合領域盟約/Q4', title: '跑著的 agent 上，`X ctl pause` 與 `X agent ctl pause` 是不是同一件事；`X/state` 要不要看得到 paused',
          context: '這題決定第 59 段「必須各管各的」說的是「放的地方」，還是連「效果」也要分開，請你自己定。',
          options: [
            O('甲', '是同一件事（兩個名字、各放各的地方、一份狀態）；agent paused 時 `X/state` 寫 paused。pause 只停 agent 自己，不停它起的。', 'proc v0.1.2 與 agent v0.1.1 講的 pause 本來就是同一個動作。'),
            O('乙', '不是：agent 不收 `X ctl pause`；`X/state` 照舊只有 running／stopping，要看 paused 去 `X agent status`。', '最貼第 59 段字面。'),
            O('丙', '`X/state` 改成多行，每個領域一行（`agent: paused`）。', '讀 state 的程式都要改。')
          ],
          recommend: '甲', note: '',
          preset: { answer: "乙", why: "第 174 段：「agent ctl pause和proc ctl pause是不同的東西，不要混爲一談。」第 175 段：「1按推薦」",
            note: "兩個 pause 是不同的東西：agent 這版不做 proc 的 `X ctl pause`／`X ctl resume`，叫了回 2、不做事（執行中的本體 v0.1.21）；proc v0.1.2 第 1 條不改。`X/state` 不因 `agent ctl pause` 改是 AI 的讀法。原型要改成拒收 `X ctl pause`。" }
        },
        {
          id: '複合領域盟約/Q5', title: '也是 kernel 的 agent 被上層收掉時，怎麼在 5 秒內停完（洞 92）',
          context: '上層等 5 秒就 SIGKILL；agent 自己停要等子 agent、hook，加起來可能超過，留下孤兒。',
          options: [
            O('甲', '它收自己起的只給 3 秒，跟「回完手上的呼叫」同時做，合計最多 4 秒。', '兩層以內一定來得及，超過兩層條文寫明可能被強制。'),
            O('乙', '上層多等，等到它底下都停完。', '要改 kernel v0.1.6 的 5 秒。'),
            O('丙', '期限往下傳，每層自己扣（多一個 env 或 `ctl stop` 的參數）。', '多一個東西要傳。')
          ],
          recommend: '甲', note: '現在最深是 kernel → agent → 子 agent；proto8 也是「每層自己做、葉先根後」。',
          preset: { answer: "跳過", why: "第 174 段：「timeout的時間差確實是問題，，幫我開fable想想複合領域盟約能不能規定這塊。」",
            note: "不問了：fable 另擬了停的時間差（洞 92，同夾 06）；第 182 段講了那份的兩題：「1.乙。要的話自己建議用cgroup處理，倒是可以用一個after_stop的hook做一些處理。2.這塊關於時間的我還需要沉澱思考，先不管」——都不進條文。" }
        },
        {
          id: '複合領域盟約/Q6', title: 'agent 叫工具時，env 的 `AOS_KERNEL` 給誰（UA「先放著的」那題，也是洞 85）',
          context: '',
          options: [
            O('甲', '給它自己：工具起的子 agent 掛在它底下、跟它一起停。hook、llm 不給。', '原型現在的行為，接得上 v0.1.10。'),
            O('乙', '給它的上層 kernel：工具起的變成它的兄弟。', '它停了那些不停。'),
            O('丙', '都不給，工具一律用 `$AOS_AGENT_SELF kernel exec`。', '工具要多知道一件事。')
          ],
          recommend: '甲', note: '（before_shell 原第 4 題因第 136～138 段不再問，不再等這題。）',
          preset: { answer: "跳過", why: "第 175 段：「2.這邊，我們沒有規定要不要給AOS_KERNEL吧，這個我們就不管了」",
            note: "不是原選項：規範不管，agent 叫工具、hook、llm 時給不給、給誰都不寫。原型現在給工具的是 agent 自己，照留、不算規定。" }
        }
      ]
    },

    {
      topic: '用量與compact',
      page: 'usage-compact.html',
      readme: R + '用量與compact調查-1207/README.md',
      intro: '使用者第 178、179 段已答完，條文已寫進 user-advice：執行中的本體 v0.1.22（compact，跟 goal 同一類的語法糖、開新版）、v0.1.23（用量）。那兩段用的是另一套題號（05 對過今晚的決定的 8 題），這裡 6 題照內容標已答：第 1、4、5、6 題照推薦，第 2 題（原文）不留、第 3 題（自動壓）乙加出廠腳本，第 5 題的「帶 compact 記號」不做。第 7 題（eca 上的 compact）這次沒問，留給 eca 那條線；12-08 第 188、189 段答掉：照 v0.1.22 字面，eca 不另寫。',
      questions: [
        {
          id: '用量與compact/Q1', title: 'compact 給到哪',
          context: '對話太長時，把前面壓成一段摘要。',
          options: [
            O('甲', '語法糖 `X agent compact [-k K] [指示]`：agent 自己停、問自己的 llm 寫摘要、換掉、接著做。', '人一行就壓；不拆配對、未答的話不丟、失敗不改，都只在 agent 裡顧一次。條文約 34 行。'),
            O('乙', '規範不加，出廠一支腳本（pause → ls → 問 llm → summarize → resume）。', '規範零行；切點、防重複、逾時、腳本死掉 agent 一直 paused，都是腳本的事；別人 pause 住的會被它 resume 掉。'),
            O('丙', '這版只做用量，compact 先放著。', '長對話只能人手動 `history summarize`，摘要自己寫。')
          ],
          recommend: '甲', note: '你在 Claude Code 上就是「整理一下，我要compact」一行手動壓；goal 已經是同一種語法糖。',
          preset: { answer: '甲', why: '第 178 段：「1.甲，但這要放在跟goal同個版本。」第 179 段：「1.那還是開新版吧。」',
            note: '開新版：執行中的本體 v0.1.22，寫法照 goal 那版當語法糖；v0.1.7 不改字。' }
        },
        {
          id: '用量與compact/Q2', title: 'compact 換掉的原文留不留',
          context: '',
          options: [
            O('甲', '換之前抄到 `X/agent/compacted/<第幾次>`；`history summarize` 本身照舊不留。', '摘要寫錯（數字抄錯、「先不要修」變「已修」）找得回原文；佔磁碟、沒人清。'),
            O('乙', '不留（照 v0.1.2「換掉的內容不留」）。', '一致；寫壞就救不回。'),
            O('丙', '預設不留，`--keep-originals` 才留。', '自動壓那次沒人記得加。')
          ],
          recommend: '甲', note: '手動 summarize 是人自己寫的；compact 的摘要是模型寫的，會錯。proto8 一直都留。',
          preset: { answer: '乙', why: '第 179 段：「4.不留。」',
            note: '不照推薦：照 v0.1.2「換掉的內容不留」，`X/agent/compacted/` 不做。' }
        },
        {
          id: '用量與compact/Q3', title: '自動壓',
          context: '',
          options: [
            O('甲', '`compact auto <N>`，N 是 token 數，hook 掛在 `llm` 事件；壓完要低於 N 才再觸發。', '一輪叫很多工具的中間也壓得到；hook 拿得掉、換得了。門檻要人照模型自己算；llm 沒回用量就永遠不觸發。'),
            O('乙', '不做自動，要的人自己掛 hook 或用 timer 叫 `X agent compact`。', '條文少約 10 行；防重複觸發每個人自己寫。'),
            O('丙', '門檻用百分比。', '換模型不用改數字；要先有「模型上限」的來源，現在沒有。')
          ],
          recommend: '甲', note: 'token 數是手上唯一真的數字；proto8 的 context_wrap 也是這樣。',
          preset: { answer: '乙', why: '第 178 段：「2.乙，但提供腳本做語法糖。」',
            note: '不照推薦：規範不做 `compact auto`；出廠附一支掛在 `llm` 事件上的 hook 腳本（不是條文，放哪、門檻、防重複是實作）。v0.1.22 第 8 條。' }
        },
        {
          id: '用量與compact/Q4', title: 'agent 自己數不數用量',
          context: '',
          options: [
            O('甲', '數：`X agent tokens` 印最近一次與累計；停了再起接著算。', '一打就有；沒有 llm kernel 也有。約 10 行條文。'),
            O('乙', '數，但停了再起從 0 算。', '不用存；「這隻總共花多少」重起就沒了。'),
            O('丙', '不數，只發 `llm` 事件。', '條文最短；第 3 題甲就做不成。')
          ],
          recommend: '甲', note: 'v0.1.9 已經定「再起接著原本體」，用量跟著走最不意外。',
          preset: { answer: '甲', why: '第 178 段：「3.甲，後續有需要再擴充更多功能。」',
            note: '`X agent tokens` 印最近一次與累計，停了再起接著算；這版只做這些。v0.1.23。' }
        },
        {
          id: '用量與compact/Q5', title: '摘要誰寫',
          context: '',
          options: [
            O('甲', 'agent 自己的 llm、不給工具；stdin 多帶 `"compact": true`，要換便宜模型交給 llm kernel 看這個。', '不用多設東西；預設用貴的模型寫摘要。'),
            O('乙', '`compact --llm <路徑> [參數]` 另外指定。', '能直接指便宜的；多一個修正，auto 也要帶；便宜模型比較會漏。')
          ],
          recommend: '甲', note: 'proto8 最後也從「便宜模型分段摘要」改回「自己的腦寫」。',
          preset: { answer: '甲', why: '第 179 段：「剩下按推薦」（摘要用自己的 llm）；「7.不帶。」',
            note: '摘要用 agent 自己的 llm、不加 `--llm`；但送給 llm 的 stdin **不帶** `"compact": true`（甲選項的後半不做），agent 自己的事件帶（AI 取的）。' }
        },
        {
          id: '用量與compact/Q6', title: '每一次的帳（取代 proto8 的 observed.jsonl）',
          context: '',
          options: [
            O('甲', '規範不定；`llm`、`tool` 事件帶 `sec`、`usage`，要記的自己掛 hook。', '規範零行；沒掛就沒有逐筆紀錄。'),
            O('乙', 'agent 自己寫 `X/agent/ledger/<日期>`，格式進規範。', '每隻都有；用 llm kernel 時跟 L 的帳重複；要定誰清。')
          ],
          recommend: '甲', note: 'observed.jsonl 真正被讀的只有「最後一次」與「加總」，`tokens` 已經給了。',
          preset: { answer: '甲', why: '第 179 段：「剩下按推薦」',
            note: 'agent 不逐筆記帳；`llm` 事件帶 `sec`、`usage`，`tool`、`llm_failed` 多帶 `sec`（v0.1.23 第 4、5 條）。' }
        },
        {
          id: '用量與compact/Q7', title: 'eca 上的 `X agent compact`',
          context: 'eca 的對話在 CLI 手上，agent 自己換不了。',
          options: [
            O('甲', '等同 `X agent ask /compact [指示]`；`-k`、`-n`、`auto` 不收。', '同一個指令兩種 agent 都能用；做的事不完全一樣（不留備份、沒有 K、不發事件）。'),
            O('乙', '不收，返回碼非 0，請改用 `X agent say /compact`（同 peek 的做法）。', '不假裝一樣；寫腳本的人要分兩種 agent。')
          ],
          recommend: '甲', note: 'compact 本來就是排進去做的。eca 那條線還沒擬，可以併過去再定。',
          preset: { answer: '跳過', why: '第 188 段：「eca也是一個規範，他承繼於agent規範，並在此之上額外規定一些邊緣狀況下的處理方式，還有open/close等使用方法。重新想想」；第 189 段：「…簡單來說，就是我們這第一版eca規範，他就是純純把他當LLM接口再用，其他東西管不著」',
            note: '不是原選項（被答掉）：照執行中的本體 v0.1.22 字面，eca 不另寫；eca 的 llm 是一支 CLI 轉接（eca agent規範v0.1.1），compact 照樣是 pause＋問自己的 llm＋summarize＋resume，`-k` 照收。CLI 自己壓或有人打 `/compact`，history 不跟著改（v0.1.1 第 3 條）。原本推的甲撤回。' }
        }
      ]
    },

    {
      topic: 'mail',
      page: 'mail.html',
      readme: R + 'mail調查-1207/README.md',
      intro: '使用者第 180、181 段已答完，12-08 第 190、191 段又把第 1 題從甲改成丙（「丙」），條文已寫進 user-advice：mail 現在照 agent規範v0.1.1・mail（投遞改成叫 put，停著落到 .exec）、執行中的本體 v0.1.25；v0.1.0、v0.1.24 照留不動。第 5 題選丙（不照推薦）；第 181 段另問 7 個細節「都按你的推薦」，壞檔「直接刪」、寄件人「必須是一個符合agent執行期規範的物件」、你的身體 U「先不管它」。第 4 題早被第 153 段答掉。照甲時寫成【擬】的 4 處（tmp 再改名、檔名、每秒看一次、何時建夾）改丙後不用問了，都是收件人自己的實作，見 mail 頁。',
      questions: [
        {
          id: 'mail/Q1', title: '信怎麼放進對方信箱',
          context: '',
          options: [
            O('甲', '寄件人直接寫檔進 `R/agent/mail/new/`（proto8 的做法）。', '最省事、停著也收；信箱夾名、檔名、格式要寫進規範，跑著的要每秒看一次。'),
            O('乙', '只能叫 `R agent mail put`。', '最乾淨；對方停著、睡著就寄不到。'),
            O('丙', '一律叫 `R agent mail put`；對方停著時落到它自己擺的 `.exec`，照樣收。', '對外只有呼叫、停著也收；條文多 3 行；停著時是寄件人的行程在跑對方的小程式；被 kill -9 的要多試一次。')
          ],
          recommend: '丙', note: '停著的 proc 的 `X state` 也是這樣印出來的，同一招；信怎麼存不寫進規範。',
          preset: { answer: '丙', why: '第 180 段：「1.甲。」→ 12-08 第 190 段：「等等，寄信這塊原來是靜態的檔案寫入與讀取嗎？我以為是在通用函數呼叫規範上，去實作類似http, restapi, jsonrpc那種」；第 191 段：「丙」',
            note: '12-08 改的：第 180 段先選甲（寄件人直接寫檔進 `R/agent/mail/new/`，寫成 mail v0.1.0），第 191 段改成丙（照推薦）：寄＝對收件人叫 `R agent mail put`、信走 stdin；停著、睡著時落到對方自己擺的 `R/agent/mail/.exec`，等起來才編號、發事件；信怎麼存是收件人的實作。開 agent規範v0.1.1・mail、執行中的本體 v0.1.25，v0.1.0、v0.1.24 不動。被硬殺的不多試一次（照 05 第 8 題推薦，沒問）。' }
        },
        {
          id: 'mail/Q2', title: '信到了，腦怎麼知道',
          context: '',
          options: [
            O('甲', '發事件 `new_mail`；出廠預設掛一支 hook，對自己 say 一行（號碼、status、誰、標題）。', '你 11-11 的原話；拿掉 hook 就是免打擾；閒著時一封一輪模型。'),
            O('乙', 'agent 內建 `mail notify on|off`。', '一個開關；多一種機制。'),
            O('丙', '只發事件，預設不掛。', '最省；沒人教的 agent 不知道有信。')
          ],
          recommend: '甲', note: 'proto8 那時沒有事件，才改成每分鐘輪詢。',
          preset: { answer: '甲', why: '第 181 段：「都按你的推薦。」',
            note: '`new_mail` 事件＋出廠預設 hook `mail_notify` 對自己 say 一行（mail 第 9 條）。' }
        },
        {
          id: 'mail/Q3', title: '你的身體 U 上，這支 hook 要不要照掛',
          context: '',
          options: [
            O('甲', '照掛（推薦，先這樣）。', 'U 跟別隻完全一樣，換回模型不用改；每批新信在 `aos-user ls` 多一題，看完要 drop；在那題打的回答到不了寄件人。'),
            O('乙', 'B 認得「身體自己對自己說的」，不開題、只列成通知。', '不吵；`--from` 要先定。'),
            O('丙', 'U 不掛，你自己 `U agent mail ls --new`。', '不吵；換回模型時要記得掛回去。')
          ],
          recommend: '甲', note: '第 125 段說讓人方便的接口以後再做；乙留到那時。',
          preset: { answer: '跳過', why: '第 181 段：「不過3.我怎麽不知道有aos-user，這個也在規範中嗎？先不管它吧，我還沒開始規劃這個。」',
            note: '先不管：mail 條文不提人的那副身體。`aos-user` 那句在使用者專區規範 v0.1.0 第 5 條（不是安裝佈局，當面說錯了）。' }
        },
        {
          id: 'mail/Q4', title: 'ask 拿到 3 之後，晚到的回答',
          context: '問你的 ask 都馬上拿 3（還沒答、別重送），你可能幾小時後才答。',
          options: [
            O('甲', '不做；問的人自己守著 `listen`。', '問的人是模型時要卡著幾小時。'),
            O('乙', 'say／ask 加 `--answer-to <根基>`：答出來時沒人在等，就寄一封 DONE 信。', '專區留給 mail 的洞補上；你照樣用 `answer` 答，`verify` 驗得到；約 7 行條文。'),
            O('丙', '帶了 `--from` 就一律寄。', '每句 say 都多一封信；`--from` 還沒定。')
          ],
          recommend: '乙', note: '沒有這個，專區那套問了等於沒問。',
          preset: { answer: '甲', why: '第 153 段：「答案出來時沒人在listen所以就寄信，這塊我認爲是可選項…我們要不要寄信就隨意」；第 181 段第 7 題照推薦：不寫建議。',
            note: '不做 `--answer-to`；專區 v0.1.0 第 3 條那句可選照舊，mail 條文不寫寄信的建議。' }
        },
        {
          id: 'mail/Q5', title: '信留不留、要不要算「沒結的」',
          context: '注意：推薦跟你 11-10 說的「默認讀完就沒」相反。',
          options: [
            O('甲', '收到的、寄出的都留，`rm` 才刪；`ls --open` 列沒結的 REQUEST。', 'compact 後查得回；「誰欠誰一封回信」算得出來；沒有上限。'),
            O('乙', '都留，不做 `--open`。', '少約 35 行；欠回信的要自己翻。'),
            O('丙', '照 11-10：讀完就沒，`--keep` 才留；不做 `--open`。', '最像 proto8；proto8 的查不回、寄件人沒底、待辦蒸發照舊。')
          ],
          recommend: '甲', note: 'proto8 的三個毛病都是「沒留」造成的。',
          preset: { answer: '丙', why: '第 180 段：「2.丙，那三個毛病要自己用--keep處理。」',
            note: '不照推薦：預設讀完就沒；第 181 段第 1 題照推薦，`show --keep`、`send --keep` 才留；不做 `ls --open`（mail 第 7、8 條）。' }
        },
        {
          id: 'mail/Q6', title: 'status 與欄位',
          context: '',
          options: [
            O('甲', '六種 status，別的不收；必有 `id from to at status title`、內文 `text`；`outputs`、`not_done`、`decide` 是建議的鍵；多的鍵照留。', '你選的「六種」；模型寫錯 status 會被退。'),
            O('乙', '照搬 proto8 八欄全必有，沒內容寫 none。', '最像 proto8；每封多三個 none。'),
            O('丙', '六種只是建議，別的大寫詞也收。', '寬；`--open` 認不出終局。')
          ],
          recommend: '甲', note: '5 隻說請保留的那幾欄留著，只是不逼著寫 none。',
          preset: { answer: '甲', why: '第 181 段：「都按你的推薦。…5.直接刪。6.對，先這樣，但規定必須是一個符合agent執行期規範的物件。」',
            note: 'status 只收六種、必有六鍵（mail 第 2、3 條）；壞檔「直接刪」：12-08 改丙後壞信由 put 當場拒收、寄件人馬上知道，直接刪只剩放進信箱後讀不懂的（AI 的讀法，mail v0.1.1 第 5 條）；寄件人一律信箱主人、必須是 agent（收件人不驗是 AI 的讀法）。' }
        }
      ]
    },

    {
      topic: '依格式自動配',
      page: 'auto-checker.html',
      readme: R + '依格式自動配調查-1207/README.md',
      intro: '你第 76 段要的：`x.json` 用 JSON Schema 驗、`x.py` 用 py lint 驗之類，iface-check 依格式自動配檢查程式。第 176 段選乙：整份當想法草稿、不進條文，6 題不問了。',
      questions: [
        {
          id: '依格式自動配/Q1', title: '一個文字檔是什麼格式，看什麼',
          context: '',
          options: [
            O('甲', '看副檔名；那一層的 `.aosm` 可以用 `"format"` 逐個改，或寫 `"none"` 關掉。', '`x.json`、`x.py` 不用寫任何設定就會被驗；`.aosm` 多一個會改判斷的鍵。'),
            O('乙', '只看副檔名。', '`.aosm` 不加鍵；沒副檔名的配不到；「這個 `.json` 只是範例」只能靠量的人下 `--format=no`。'),
            O('丙', '只看 `.aosm` 寫的。', '舊介面絕對不變；每一格都要自己寫一行才會驗。')
          ],
          recommend: '甲', note: '甲讓你說的兩個例子直接成立，又留一個地方處理例外。',
          preset: { answer: "跳過", why: "第 176 段：「乙」（先當想法草稿，跟盟約一樣）",
            note: "不問了（整份當想法草稿）。下午的擬稿綁 iface-check、例外寫在 `.aosm`，跟今晚的介面檢查程式規範、介面通用規範 v0.2 對不上；以後要做時改成介面檢查程式的第三種規則 `format`、例外寫進 iface 領域的 meta（調度者的想法，你沒選）。" }
        },
        {
          id: '依格式自動配/Q2', title: '格式對到哪支程式，記在哪',
          context: '',
          options: [
            O('甲', '`$AOS_HOME/iface/format/<格式名>`，一個名字一支程式；`ls` 就是表，加一種就放一支。介面裡只能寫格式名。', '安裝佈局開 v0.1.1 加一行。'),
            O('乙', '一份 JSON 表（`$AOS_HOME/iface/format.json`）。', '一個檔看全部；要多定一種檔的寫法，程式還是要另外放。'),
            O('丙', '寫死在 iface-check，只有出廠那幾種。', '最省；你說的「之類」加不進去。')
          ],
          recommend: '甲', note: '跟 12-05 定的 schema-check `format`「值是一個介面名」同一個意思。',
          preset: { answer: "跳過", why: "第 176 段：「乙」（先當想法草稿，跟盟約一樣）",
            note: "不問了（整份當想法草稿）。下午的擬稿綁 iface-check、例外寫在 `.aosm`，跟今晚的介面檢查程式規範、介面通用規範 v0.2 對不上；以後要做時改成介面檢查程式的第三種規則 `format`、例外寫進 iface 領域的 meta（調度者的想法，你沒選）。" }
        },
        {
          id: '依格式自動配/Q3', title: '介面裡的 `x.json`，內容是什麼',
          context: '介面夾裡放的 `x.json` 可能是 schema，也可能只是範例或空檔。',
          options: [
            O('甲', '有 `"$schema"` 鍵的才當 JSON Schema，驗 target 的內容；空檔或範例只驗 target 是合法 JSON；寫的不是 JSON 算介面寫錯。', '代價：schema 忘了寫 `"$schema"` 只會驗語法。'),
            O('乙', '一律當 JSON Schema。', '規則最短；放範例的人會得到「幾乎什麼都合」或「判不了」。'),
            O('丙', '只驗 target 是合法 JSON；要 schema 另寫一支可執行的介面。', '最穩，但沒有你要的 JSON Schema。')
          ],
          recommend: '甲', note: '甲不會把範例當成規則；12-05 也提過「`.json` 裡有 `$schema` 就當 JSON Schema」。',
          preset: { answer: "跳過", why: "第 176 段：「乙」（先當想法草稿，跟盟約一樣）",
            note: "不問了（整份當想法草稿）。下午的擬稿綁 iface-check、例外寫在 `.aosm`，跟今晚的介面檢查程式規範、介面通用規範 v0.2 對不上；以後要做時改成介面檢查程式的第三種規則 `format`、例外寫進 iface 領域的 meta（調度者的想法，你沒選）。" }
        },
        {
          id: '依格式自動配/Q4', title: '出廠的 `.py` 驗到哪',
          context: '你說的是「py lint」。',
          options: [
            O('甲', '只看語法（python 自己的 `compile()`，不跑、不寫快取）。', '每台都有；要 ruff、pyflakes 的自己包一支（約 6 行）放進表。選甲等於 lint 要自己加一支。'),
            O('乙', '出廠就用 pyflakes 或 ruff，沒裝的機器答判不了。', '真的是 lint；這台就沒裝，帶 `.py` 的介面都量不了；工具換版答案會變。'),
            O('丙', '出廠不放 `.py`，只放 `json`。', '')
          ],
          recommend: '甲', note: '出廠的要每台答案一樣，lint 規則留給裝的人選。',
          preset: { answer: "跳過", why: "第 176 段：「乙」（先當想法草稿，跟盟約一樣）",
            note: "不問了（整份當想法草稿）。下午的擬稿綁 iface-check、例外寫在 `.aosm`，跟今晚的介面檢查程式規範、介面通用規範 v0.2 對不上；以後要做時改成介面檢查程式的第三種規則 `format`、例外寫進 iface 領域的 meta（調度者的想法，你沒選）。" }
        },
        {
          id: '依格式自動配/Q5', title: '預設開不開；跟 `--with` 誰蓋誰',
          context: '',
          options: [
            O('甲', '預設開。`--with=程式` 照舊蓋全樹；新旗標 `--format=no` 關掉、`--format=<格式>:<程式>` 只換一種。', '現有介面答案不變；`--with` 一字不改。'),
            O('乙', '預設關，`--format=yes` 才開。', '絕對不影響舊用法；每次都要記得開。'),
            O('丙', '預設開，`--with` 改成只管表裡沒有的格式。', '一條命令可以混用；`--with=schema-check` 這種現有用法碰到 `.json` 答案會變。')
          ],
          recommend: '甲', note: '甲不改 `--with` 一個字，又不用每次開。',
          preset: { answer: "跳過", why: "第 176 段：「乙」（先當想法草稿，跟盟約一樣）",
            note: "不問了（整份當想法草稿）。下午的擬稿綁 iface-check、例外寫在 `.aosm`，跟今晚的介面檢查程式規範、介面通用規範 v0.2 對不上；以後要做時改成介面檢查程式的第三種規則 `format`、例外寫進 iface 領域的 meta（調度者的想法，你沒選）。" }
        },
        {
          id: '依格式自動配/Q6', title: '該跑的格式程式找不到',
          context: '',
          options: [
            O('甲', '看名字認出的、表裡沒有：照舊只驗「有」。`.aosm` 或旗標寫明的、表裡沒有：判不了。表裡有卻叫不起來：判不了。', '沒人要求驗的不吵，有人要求驗卻驗不了的要說。'),
            O('乙', '全部算過、提醒一行。', '換一台少裝東西的機器，介面悄悄變鬆。'),
            O('丙', '全部判不了，連 `.md`、`.txt` 也是。', '等於每種副檔名都要先有程式，推翻第 76 段。')
          ],
          recommend: '甲', note: '',
          preset: { answer: "跳過", why: "第 176 段：「乙」（先當想法草稿，跟盟約一樣）",
            note: "不問了（整份當想法草稿）。下午的擬稿綁 iface-check、例外寫在 `.aosm`，跟今晚的介面檢查程式規範、介面通用規範 v0.2 對不上；以後要做時改成介面檢查程式的第三種規則 `format`、例外寫進 iface 領域的 meta（調度者的想法，你沒選）。" }
        }
      ]
    },

    {
      topic: 'hook補事件',
      page: 'hook-started-rewrite.html',
      readme: R + 'hook補事件調查-1207/README.md',
      intro: '使用者第 146、147 段已答完，條文已寫進 user-advice 的執行中的本體 v0.1.14（started 事件、before_tool 的 -b 用 stdout 改參數）。6 題都標了已答；第 1 題鍵名改成 `init`，第 3 題跟推薦不同、第 4 題不是原選項，備註裡寫清楚了。',
      questions: [
        {
          id: 'hook補事件/Q1', title: 'started 什麼時候發，hook 怎麼分第一次和再起',
          context: '',
          options: [
            O('甲', '每次起來都發，帶 `"restored": true|false`。', '分不出 start 和 wake。'),
            O('乙', '只有第一次起來發。', '再起時要做事的沒地方掛；跑著時才掛上的永遠收不到。'),
            O('丙', '兩個事件名：`started`（第一次）、`restarted`（再起）。', '兩邊都要的 hook 得掛兩次。')
          ],
          recommend: '甲', note: '你 11-11 給 on_clock 定過「每次睡醒、重起也都會先跑一次」；proto8 after_start 也是每次都發；timer、使用者專區兩份擬稿都要再起時也發。',
          preset: { answer: '甲', why: '第 147 段：「1.甲，restored改init。」',
            note: '鍵名從 restored 改成 init：`"init": true|false`。意思反過來（AI 讀法）：true＝第一次起來，false＝停掉或睡著之後再起。寫進執行中的本體 v0.1.14 第 1 條。' }
        },
        {
          id: 'hook補事件/Q2', title: 'started 的 hook 失敗，agent 要不要跟著起不來',
          context: '注意：推薦是改掉你在 proto8 定過的事（11-20「四個點都跟著停」、11-21「daemon 也停」），所以要問。',
          options: [
            O('甲', '不要。只通知，失敗不管；要它停的 hook 自己叫 `ctl stop`。', '不加東西，也不會卡死。'),
            O('乙', '要，照 proto8。', '要讓 started 破例能掛 `-b`（或加 `before_start`），kernel exec「一秒內回完」跟 hook 的 60 秒要另外合；壞掉的 hook 存在本體裡，每次再起都起不來，又叫不到 `hook rm`，只能去改存檔。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '甲', why: '第 147 段：「2.甲」',
            note: '只通知，hook 失敗不影響起來；要它停的 hook 自己叫 ctl stop。改掉 proto8 11-20、11-21 的做法。寫進 v0.1.14 第 1 條。' }
        },
        {
          id: 'hook補事件/Q3', title: '返回碼 0，stdout 卻寫壞了（不是空、也不是合格的 `{"args": {...}}`），怎麼辦',
          context: 'v0.1.5 的 -b 放行時 stdout 沒人看；現在 before_tool 上的 -b 放行時 stdout 會被讀。',
          options: [
            O('甲', '擋下，理由用英文寫是哪支 hook 的 stdout 不合。', '想改卻寫錯的不會悄悄照原參數跑；放行時順手印字的舊 hook 要改成不印，stderr 混進來的也會變成擋。'),
            O('乙', '當成放行、不改，照原參數跑；寫一行警告進 status。', '舊 hook 照常；但想改的沒改成，工具照原參數跑了，不一定有人發現。')
          ],
          recommend: '甲', note: '守門程式寫錯時寧可擋下讓人發現；照原參數跑，可能正好跑了 hook 想攔的東西。',
          preset: { answer: '乙', why: '第 146 段：「2.stdout寫壞的話就放行，風險自己承擔。」',
            note: '跟推薦不同：放行，照這支 hook 之前的參數跑、當它沒改，風險自己承擔。警告不寫 status，改成往 X/log 記一行英文（AI 取的），不告訴模型。寫進 v0.1.14 第 2 條。' }
        },
        {
          id: 'hook補事件/Q4', title: '改過的參數，要不要再驗一次 inputSchema',
          context: '',
          options: [
            O('甲', '全部 hook 跑完、有人改過才再驗一次；驗不過就不執行，當成被擋。', '工具一定收到合格的參數；只驗一次（下午擬稿就是這樣）。'),
            O('乙', '每支改完就驗一次。', '壞在哪支馬上知道；中間版本不合、最後才合的會被擋。'),
            O('丙', '不再驗。', '最省；工具可能收到不合 inputSchema 的參數。')
          ],
          recommend: '甲', note: 'v0.1.4 定了叫工具前先驗參數，工具可以相信收到的是合格的；改寫不該破這個保證。',
          preset: { answer: '丙', why: '第 146 段：「3.我會希望可選...但這塊以後再做吧。」',
            note: '不是原選項：希望「再驗」做成可選，以後另出一版。這一版不驗（AI 讀法；標丙只因為這一版的行為跟丙一樣），工具自己要防。寫進 v0.1.14 第 2 條。' }
        },
        {
          id: 'hook補事件/Q5', title: 'stdout 改寫能用在哪些 before_ 事件',
          context: '',
          options: [
            O('甲', '只有 before_tool，改工具的參數。', '要搬的（proto8 before_tool 改 arguments）就這個；攔截 shell 指令也只要這個。'),
            O('乙', '再加 before_received：印 `{"text": "..."}` 換掉收進來的那句話。', '原話不留；要再定誰看到哪一份；別的 before_received 的 -b 放行時印字也會開始被讀。'),
            O('丙', '所有 before_ 都能，before_llm 也算。', 'before_llm 的事件裡沒有對話內容，要改得先把整份對話放進事件。')
          ],
          recommend: '甲', note: '以後要開別的事件，格式照樣是「返回碼 0＋一個 JSON 物件」，只是鍵不同。',
          preset: { answer: '甲', why: '第 146 段：「4.先甲就好，以後有需要再做別的。」' }
        },
        {
          id: 'hook補事件/Q6', title: '守門的 hook 排在前面，看到的是改之前的參數，要不要管',
          context: '好幾支 -b 照 ls 順序（掛上去的先後）一支接一支，前一支改過的交給下一支。',
          options: [
            O('甲', '不管：要看最後版本的就最後掛；事件裡有 `orig_args`，後面的看得出前面改過。', '規則最少；要調順序只能 rm 再 add。'),
            O('乙', '`hook add` 多一個 `--first`（或 `--before 名字`）調位置。', '多一個旗標；ls 順序不再等於掛上去的先後。'),
            O('丙', '有人改過就從第一支重跑一遍，直到沒人再改。', '每支都看到最後版本；hook 被叫好幾次，兩支互改會兜圈。')
          ],
          recommend: '甲', note: '下午「改的先跑、守門的後跑」要靠 -r 分出誰會改；併成一種 -b 之後分不出來了。',
          preset: { answer: '甲', why: '第 146 段：「都按推薦。」' }
        }
      ]
    },

    {
      topic: 'eca',
      page: 'eca.html',
      readme: R + 'eca調查-1207/README.md',
      intro: '使用者 12-08 第 188、189 段已答完，條文已寫進 user-advice：eca agent規範v0.1.1（第一版）。eca 承繼 agent 規範、照字面，agent 系列不開新版；第一版只把 CLI 當 llm 接口（eca 的 llm 是一支 CLI 轉接、回覆不帶 calls、aos 工具經 tools call）；人在畫面上打的、CLI 自己的工具、CLI 動了它的對話三樣不管，以後有需要另開規範。7 題都標了：第 4 題丙、第 6 題乙（都不照推薦），其餘被「承繼、照字面」答掉或早就不問。',
      questions: [
        {
          id: 'eca/Q1', title: 'eca 的身體、原始碼、做不到的必有項（三件事綁在一起問）',
          context: 'CLI 不是 agent v0.1.3 那種 llm。盟約擬稿說疊上去的只能加，所以照字面做不到的那幾條（pause 停在兩步之間、cancel、改 history）要有地方交代。',
          options: [
            O('甲', '另一支 eca 本體；`S/agent/llm` 指一支 CLI 轉接；agent 開一小版 v0.1.17，只放寬「一輪可以交給外面做」；其餘 agent 的呼叫全收。', '`llm set` 換 model 兩種 agent 一樣打；你在畫面上打的看得到。agent 多約 10 行；`history rm／set／summarize`、`ctl cancel` 之後會換新的 CLI 對話。'),
            O('乙', '同甲，但 CLI 寫在 `S/eca/cli`，`S/agent/llm` 不放。', 'CLI 不跟 llm 混在一起；`X agent llm` 在 eca 上要另外定（印 `S/eca/cli`，或回非 0）。'),
            O('丙', '一般 agent，把 llm 換成一支 CLI 小殼。', 'agent 條文與原型都不動；但你在畫面上打的那一輪 agent 不知道（status 說 idle），cancel 停不了 CLI。')
          ],
          recommend: '甲', note: '換新 CLI 對話的代價是 CLI 讀過的檔、工具結果都不在了；要留前文就在畫面上按 Esc（算沒問成，不換對話）。`history append` 不換。跟「用量與compact」第 7 題連在一起：甲把 compact 交給 CLI 自己壓，`-k`、`-n`、`auto`、`check` 不收，寫在 agent 這一小版。',
          preset: { answer: '跳過', why: '第 188 段：「eca也是一個規範，他承繼於agent規範，並在此之上額外規定一些邊緣狀況下的處理方式，還有open/close等使用方法。重新想想」',
            note: '不是原選項（被答掉）：eca 承繼 agent 規範，agent 每一條在 eca 上照字面、不換讀法，agent 系列不開新版（甲的「agent 開一小版」不要）。形狀最接近丙：eca 的 llm（`S/agent/llm`）是一支 CLI 轉接，照 v0.1.3 被叫、回覆不帶 calls、aos 工具經 tools call。寫成 eca agent規範v0.1.1 第 1 條。' }
        },
        {
          id: 'eca/Q2', title: '畫面的 tmux 開在哪、名字是什麼',
          context: '你第 26 段要「stdout 最後一行是 xxx，用 `tmux attach -t xxx` 接上」。這只在預設的 tmux server 上成立；proto8 每隻用自己的 socket，名字都叫 `cli`，這樣接不到。',
          options: [
            O('甲', '預設的 tmux server；名字像 `aos-3-a1b2c3`（根基最後一段＋路徑雜湊），整台不重複。', '`tmux attach -t aos-3-a1b2c3` 直接接上；你的 `tmux ls` 會看到它們，`tmux kill-server` 會全關（對話還在）。'),
            O('乙', 'aos 自己一個 server（`tmux -L aos`）。', '跟你自己的 tmux 分開；要打 `tmux -L aos attach -t xxx`，或用 `open -a`。'),
            O('丙', '每隻自己的 socket（proto8），名字都叫 `cli`。', '最後一行只能印整條指令，不合第 26 段。')
          ],
          recommend: '甲', note: '你自己的 tmux 設定、前綴鍵照用。',
          preset: { answer: '跳過', why: '第 189 段：「…簡單來說，就是我們這第一版eca規範，他就是純純把他當LLM接口再用，其他東西管不著」',
            note: '不問了：照 eca v0.1.0 第 1 條（`tmux attach -t xxx` 接得上，只有預設 server 合這句）；名字怎麼取是實作，v0.1.1 不寫。' }
        },
        {
          id: 'eca/Q3', title: '畫面關著時，對它 say',
          context: '',
          options: [
            O('甲', '起一次不帶畫面的 CLI 答這一輪，接同一個對話（proto8 的 `claude -p --resume`）。', '不開畫面也能用，最穩；這一輪在答時不能 open（請用 watch 或等它答完）。'),
            O('乙', '自動在背景把畫面開起來，再送進去。', '只有一條路，隨時接得上去看；但每隻 eca 都掛著一個沒人看的 CLI，起來要幾秒。'),
            O('丙', '拒絕，請先 open。', '最簡單；腳本要自己先 open。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '跳過', why: '第 188 段：「eca也是一個規範，他承繼於agent規範，並在此之上額外規定一些邊緣狀況下的處理方式，還有open/close等使用方法。重新想想」',
            note: '被答掉（不是原選項）：照 agent 規範字面，畫面關著時話照樣要答（eca v0.1.1 第 2 條）；怎麼答（例如起一次不帶畫面的 CLI）是實作。' }
        },
        {
          id: 'eca/Q4', title: '你在畫面上自己打的那一輪',
          context: '',
          options: [
            O('甲', '算一輪：status busy；答完記進 history（一則 user、一則 assistant）；發 done（`ids` 是空的）。', '`history ls` 看得到你打的，換新 CLI 對話時帶得進去；掛在 done 上的 hook（例如 goal 的催）在你打完之後也會跑。'),
            O('乙', 'busy，但不進 history、不發事件（proto8）。', 'aos 這邊的紀錄只有經 say 進來的；換新對話時你打的那些都不在。'),
            O('丙', '完全不管。', 'status 可能說 idle 其實在忙。')
          ],
          recommend: '甲', note: '你打的不發 received、不經 before_received（打進去了，擋不了）；`/xxx`、`!xxx` 不記。',
          preset: { answer: '丙', why: '第 189 段：「1.我自己在畫面上打的，目前是管不著的，以後再看看要不要新開一版規範看看能不能攔截到並處理，比如claude code有hook機制。」',
            note: '不照推薦：這版不管，不算一輪，status、history、事件都不反映（eca v0.1.1 第 3 條；寫法是 AI 的讀法）；以後有需要另開規範。' }
        },
        {
          id: 'eca/Q5', title: 'eca 停的時候，畫面怎麼辦',
          context: '',
          options: [
            O('甲', '馬上關（CLI 一起收），4 秒內。', '合盟約「停往下傳」；剛停完想回頭看畫面看不到，再起後 open 接得回對話。'),
            O('乙', '延後 600 秒才關（proto8）。', '停完還能看；但 eca 已經停了、CLI 還活著，它叫 aos 工具會連不上，盟約要開例外。'),
            O('丙', 'CLI 收掉，tmux 的 session 留著給人看最後的畫面，下次 open 才清。', '沒有活著的行程；全螢幕的 CLI 結束後留下的畫面可能是空的（沒試）。')
          ],
          recommend: '甲', note: '',
          preset: { answer: '跳過', why: '第 189 段：「…簡單來說，就是我們這第一版eca規範，他就是純純把他當LLM接口再用，其他東西管不著」',
            note: '不問了：停的時候 CLI 與畫面怎麼收不進條文，留給實作（停照 proc、kernel、agent v0.1.9 字面）。' }
        },
        {
          id: 'eca/Q6', title: 'CLI 自己的 Bash，要不要經過 before_tool 的 hook',
          context: '第 136～140 段定了不加 before_shell 事件：要擋 shell 指令就在 before_tool 掛 `-b` 的攔截程式（執行中的本體 v0.1.14，能擋也能改參數）。在 eca 上會跑任意指令的就是 CLI 的 Bash，它不經過 agent 叫工具那條路；不接的話，攔截程式在你每天用的那種 agent 上一次都不會被叫到。',
          options: [
            O('甲', '要：CLI 跑 Bash 之前（靠 CLI 自己的 hook 通知 eca，例如 Claude Code 的 PreToolUse），eca 替它發 before_tool（`via: cli`）；-b hook 照 v0.1.14 擋、放行或改參數，擋下的理由回給 CLI 的模型。', '一支攔截程式兩種 agent 都能用，對照表多一列 CLI 的 Bash；改過的參數要交回 CLI，CLI 吃不吃得下要另看（沒驗）；你在畫面上打的 `!xxx` 不經過，不是牆。'),
            O('乙', '不要：寫明管不到，要擋用 CLI 自己的 hook（`S/eca/settings`）。', '條文少 3 行；攔截程式在 eca 上幾乎不會被叫到。')
          ],
          recommend: '甲', note: '跟「before_shell」那份連在一起：甲讓 before_tool 事件的 `via` 多一個值 `cli`。這題 12-07 晚上因第 136～140 段改問過（原本問「要不要經過 before_shell」），還沒答。',
          preset: { answer: '乙', why: '第 189 段：「2.不管，要擋用自己的hook。有需要的話另開規範，規定要提供相關實作。」',
            note: '不照推薦：CLI 自己的工具不經 agent，不驗參數、不發 before_tool、tool；要擋用 CLI 自己的 hook（eca v0.1.1 第 3 條）。攔截程式在 eca 上攔不到 CLI 的 Bash。以後有需要另開規範。' }
        },
        {
          id: 'eca/Q7', title: 'CLI 經 aos-mcp 叫 aos 工具，算誰叫的',
          context: 'tools call 擬稿讓 hook 分「模型叫的」（`via: llm`）與「外面叫的」（`via: call`）。eca 的模型叫工具，走的也是 tools call。',
          options: [
            O('甲', 'aos-mcp 用 `tools call --own`：算它自己的模型叫的，hook 看到 `via: llm`。', '給一般 agent 寫的 hook 在 eca 上不用改；誰都能加 `--own`，不是牆。'),
            O('乙', '一律 `via: call`。', 'tools call 擬稿一個字不動；hook 分不出是它自己的模型還是外面的人。'),
            O('丙', 'eca 另開 `X eca tools call`。', '分得出來；同一條路寫兩次。')
          ],
          recommend: '甲', note: '跟「tools-call」那份連在一起：甲讓 tools call 多一個修正 `--own`。三案下 done 的 `"tools"` 都數 CLI 這一輪叫的全部工具（含它自己的 Bash），goal 才判斷得出有沒有進展。',
          preset: { answer: '跳過', why: '第 158 段「via這東西不需要」（執行中的本體 v0.1.17）',
            note: '不問了：前提（`via`、`--own`）沒了；CLI 叫 aos 工具就是 `X agent tools call`，事件不分誰叫的（eca v0.1.1 第 1 條）。done 的 `"tools"` 照 v0.1.17 第 3 條字面不算，所以 goal 在 eca 上每輪都當沒進展。' }
        }
      ]
    },

    {
      topic: '安裝',
      page: 'install.html',
      readme: R + '安裝調查-1207/README.md',
      intro: '使用者 12-08 第 192 段「都用推薦。」已答完（題目是 05 重排過的 6 題，這裡是舊 5 題，對照寫在各題備註）：佈局寫成 aos安裝佈局（$AOS_HOME）v0.1.1（加 5 條），安裝程式不寫成條文、只做程式加 README；介面檢查程式放哪這版不定；出廠 src/agent 不帶 llm。推薦全是 AI 推的。`proto9/home` 退場只記決定、沒動。',
      questions: [
        {
          id: '安裝/Q1', title: '沒給夾時裝到哪裡',
          context: '',
          options: [
            O('甲', '`~/.local/share/aos`。', '不用 sudo；跟 `~/.aos/`（執行中的）分開。'),
            O('乙', '沒有預設，每次都自己給夾。', '不會裝錯；每次多打一段。'),
            O('丙', '`/usr/lib/aos`（真的 apt 位置）。', '要 sudo，原型每次升級都要；建議等做 .deb 再用。')
          ],
          recommend: '甲', note: '甲現在就能用；丙以後打包時用 `--destdir` 照樣做得到。',
          preset: { answer: '甲', why: '12-08 第 192 段：「都用推薦。」',
            note: '05 細節 4 的前半：`~/.local/share/aos`，寫進安裝程式 README（不進條文）。' }
        },
        {
          id: '安裝/Q2', title: '預設抄一份，還是連回 repo',
          context: '抄：改了 repo 要重裝才生效。連（`--link`）：每個檔連回 repo，改了馬上生效。',
          options: [
            O('甲', '預設抄（像 apt），開發與測試加 `--link`。', ''),
            O('乙', '原型階段預設連，要抄才加 `--copy`。', '少打一個旗標；但裝好的那棵會跟著 repo 換分支而變，給 agent 長期用時要記得加 `--copy`。')
          ],
          recommend: '甲', note: '「裝」的意思從現在到 .deb 都一樣。你自己天天改的那棵，裝一次 `--link` 就不用再管。',
          preset: { answer: '甲', why: '12-08 第 192 段：「都用推薦。」',
            note: '05 細節 4 的後半：預設抄、`--link` 連回 repo，寫進安裝程式 README。' }
        },
        {
          id: '安裝/Q3', title: '`proto9/home` 怎麼辦',
          context: '`proto9/home` 是現在手做的假 home（只有 `bin`、`iface` 兩條連結）。',
          options: [
            O('甲', '退場：拿掉那兩條連結，README 改成「用 `proto9/install --link <夾>`」；`tests/aos-home.sh` 改叫安裝程式。', ''),
            O('乙', '留著當 `--link` 的固定目標（內容不進 git）。', 'repo 裡有固定路徑；但安裝樹又回到原始碼裡，`.gitignore` 要補。'),
            O('丙', '都不動。', '兩套手做的 home 繼續缺 `lib/ src/ tool/ doc/`，跟佈局對不上。')
          ],
          recommend: '甲', note: '假的 home 只剩一種做法，測試量的就是真的佈局。',
          preset: { answer: '甲', why: '12-08 第 192 段：「都用推薦。」',
            note: '05 細節 5：退場。拿掉兩條連結算刪檔，使用者還沒當場確認，這次只記決定、沒動。' }
        },
        {
          id: '安裝/Q4', title: '過渡期怎麼跟 proto8 並存',
          context: '',
          options: [
            O('甲', '一個殼一套：rc 照舊是 proto8，要用 proto9 的殼 source `lib/env.sh`。', '那個殼裡不操作 proto8 的樹、不開 Claude 工作；從它再開的子殼會被 rc 改回 proto8，要再 source 一次。proto8 退場那天，rc 那段換成這一行。'),
            O('乙', '現在就把 rc 換成 proto9。', '要先改 proto8 的 env.sh、`AGENTS.md`、proto8 定義裡指 `AOS_HOME` 的地方，等於先動 proto8。')
          ],
          recommend: '甲', note: '你第 114 段說過渡期 proto8 的 `aos-user` 照用；甲一行 proto8 都不用改。兩邊的指令名除了 `aos-directive` 都沒撞。',
          preset: { answer: '跳過', why: '05 第二節：照第 114 段「過渡期 proto8 的 aos-user 照用」只有甲合，改成不問（AI 的判斷）',
            note: '沒問：安裝程式照甲做（一個殼一套、source `lib/env.sh`），寫進 README，不進條文。' }
        },
        {
          id: '安裝/Q5', title: '`aos-directive` 從哪來',
          context: '`schema-check` 處理 `$ref`、`$env` 靠它，現在是 proto8 編出來的 C++ 執行檔。',
          options: [
            O('甲', '先從 `proto8/bin/` 抄一份進 `bin/`，proto9 自己重寫另外排。', 'proto8 沒編過時印警告、照裝。'),
            O('乙', '這次就用 Python 重寫。', '安裝完全不靠 proto8；但要先把 `$ref`、`$env` 的行為從 C++ 讀清楚，是另一件工作。')
          ],
          recommend: '甲', note: '要取代 proto8，乙遲早要做；只是不必卡住安裝。',
          preset: { answer: '甲', why: '12-08 第 192 段：「都用推薦。」',
            note: '05 細節 6：先從 `proto8/bin/` 抄，proto8 沒編過時印警告、照裝；寫進 README。' }
        }
      ]
    },

    {
      topic: '原型第九輪的洞 83～99',
      page: '',
      readme: 'proto9/experiments/agent-1207/README.md',
      intro: '每個洞：甲＝照原型 README 寫的「建議」，乙＝不照（請在備註寫你要的）。建議裡有兩條路的，選甲時可在備註說哪條。洞 84 已解（第 126 段甲），不列。12-08 第 193 段「都按推薦，洞那兩題也是。」之後全部標已答：洞 87 寫 `added`（kernel v0.1.10）；洞 90 連帶的被停時還在等的 `ask` 回 3（執行中的本體 v0.1.26）；洞 83、93、95 照現在、不加（算被「都按推薦」蓋到，調度者的讀法）；洞 92 第 182 段先不管；其他被條文答掉或先不管，分類見 `proto8/thinking/2026-12/07/洞83到99-對過今晚的決定.md`。',
      questions: [
        { id: '洞83', title: '洞 83　unix socket 路徑太長（最多 107 位元組）',
          context: '子 agent 的 sock 一層套一層，第二層就超過，bind 直接失敗。原型改用 `/proc/self/fd/<夾的 fd>/<檔名>` 繞過（只有 Linux 有）。',
          options: [O('甲', '照建議：條文寫一句「實作要能處理超過 sun_path 的路徑」並附這個做法，或 kernel 的 id 取短、層數設上限；以後有 FUSE 再看。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '`nc -U`、`socat` 這類照字面一定連不上。',
          preset: { answer: "乙", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "不照建議：規範不寫（路徑這類實作限制不進規範），原型的 `/proc/self/fd` 繞法照留。main 第 193 段請你點頭的三處之一；你沒逐處答，算被「都按推薦」蓋到（調度者的讀法）。" } },
        { id: '洞85', title: '洞 85　agent 叫工具、hook、llm 時的 `AOS_KERNEL`',
          context: '原型：起來時把繼承的拿掉；工具給 agent 自己，hook、llm 不給。',
          options: [O('甲', '照建議：照這樣寫進本體 v0.1.10。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '跟「複合領域盟約」第 6 題是同一件事，兩邊答一樣就好。', preset: { answer: "跳過", why: "第 175 段：「2.這邊，我們沒有規定要不要給AOS_KERNEL吧，這個我們就不管了」", note: "不寫進本體：規範不管（同複合領域盟約 Q6）。原型的做法照留、不算規定。" } },
        { id: '洞86', title: '洞 86　停著、睡著的 proc 在 `ls` 與 `procs` 裡',
          context: '原型：`ls` 列全部；`procs <id> …` 對停著的照樣轉（`procs <id> log` 印出 log、`procs <id> agent ask` 回 127 nothing to call）。',
          options: [O('甲', '照建議：照這樣；127 的英文多說一句「它停著，`kernel start <id>`」。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '',
          preset: { answer: "跳過", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "被條文答掉：不帶 -l 的 ls 停的、睡的也列（kernel v0.1.4 第 1 條）；正常停的自己拿掉 `.sock`、硬殺的 kernel 收（呼叫格式 v0.0.12 第 3 條、kernel v0.1.8），所以 `procs <id> agent ask` 回 127 是推得出的。127 的英文多說一句「它停著」是程式的事。" } },
        { id: '洞87', title: '洞 87　add 進來的 proc 與停了再起',
          context: 'add 進來的 kill 後記 stopped，但不能 start、sleep、wake；`ls -l` 那欄只是 kernel 最後做過的，不是去問來的。',
          options: [O('甲', '照建議：add 進來的那欄另寫 `added`，或叫它 `X state` 拿真的狀態。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '建議有兩條路，可在備註說哪條。',
          preset: { answer: "甲", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "照推薦，建議的第一條路：`ls -l` 第二欄寫 `added`；kernel 不替它記狀態、列的時候不碰它，要真的狀態自己讀那隻的 `X/state`。條文是 kernel v0.1.10。" } },
        { id: '洞88', title: '洞 88　kernel 被 SIGKILL 之後再起',
          context: '名冊裡還寫 running 的，起來時記 stopped；但它們多半還活著，之後 `kernel start` 會在同一個 PROC 再起一隻，兩隻搶同一個 `.sock`。原型沒防。',
          options: [O('甲', '照建議：名冊多記 PID 與啟動時間，起來時對 `/proc` 查還在不在（在就收回來管、不在才記 stopped），或 proc 自己對 `PROC/state` 加鎖、第二隻起不來。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '建議有兩條路，可在備註說哪條。',
          preset: { answer: "跳過", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "先不管：kernel v0.1.4「自己處理」、v0.1.8 第 3 條「kernel再起時不另外掃」；停的時間也先不管（第 182 段）。防兩隻搶同一個 PROC 是實作品質，規範不要求。" } },
        { id: '洞89', title: '洞 89　「接著原 history 與設定」留哪些',
          context: '原型留 history、system、llm、tools、`--desc`、hooks、goal、`cwd set`、下一個 id；不留誰答過什麼、收件匣、警告。存檔蓋過原始碼預設，所以之後改了原始碼夾，再起的那隻看不到。',
          options: [O('甲', '照建議：條文列出留哪些；要「回到原始碼預設」另給一個動作（例如 `rm --kill` 再 exec，或 `agent reset`）。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '',
          preset: { answer: "跳過", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "被條文答掉：留哪些列在執行中的本體 v0.1.9（history、system、llm、tools、hook、goal、cwd、id 接著編、沒答完的話留著），再加 timer（v0.1.19）、tokens 累計（v0.1.23）；不從原始碼重來，要回到原始碼就 `rm --kill` 再 `exec`。`agent reset` 這類動作當想法、不加。" } },
        { id: '洞90', title: '洞 90　停的那一刻正在跑的那一輪',
          context: '照第 13 條回 `agent stopped`（1），這一輪寫進 history 的拿掉，再起時不見了；人可能以為那句還在。',
          options: [O('甲', '照原型：照拿掉（呼叫的人拿到 1，可以重送）。'), O('乙', '不照：另一個做法是把它當「停著等下一輪的話」存起來、再起後跟下一句一起送（或寫在備註）。')],
          recommend: '甲', note: '這個洞沒寫「建議」，甲是原型現在的做法。',
          preset: { answer: "乙", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "照另一個做法：執行中的本體 v0.1.9 早就寫「停的時候還沒答完的話…留在history裡，等下一輪一起送」，是原型沒照做。連帶的小角落（被停時還在等的 `ask` 回幾）第 193 段照推薦：回 3，最後一行是那句的 id，之後 `listen <id>` 拿；`listen` 照 v0.1.12 回 1（執行中的本體 v0.1.26）。" } },
        { id: '洞91', title: '洞 91　sleep／wake 跟 stop／start 對 proc 來說一樣',
          context: '都是 SIGTERM、之後用同一個 PROC 再起，proc 分不出自己是被 sleep 還是被 kill。`start` 只收 stopped、`wake` 只收 sleeping 是原型定的。',
          options: [O('甲', '照建議：照這樣；要讓 proc 知道，另給 env（例如 `AOS_WOKEN=1`）。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '',
          preset: { answer: "跳過", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "被條文答掉：`started` 事件只帶 `\"init\"`，分不出是 start 還是 wake（執行中的本體 v0.1.14）；`AOS_WOKEN` 不加。`kernel start` 收 stopped、sleeping 都可以（kernel v0.1.4 第 2 條），原型只收 stopped 要改。" } },
        { id: '洞92', title: '洞 92　一層套一層的停',
          context: '上層等 5 秒，agent 自己停可能超過，不理 SIGTERM 的子 agent 會成為孤兒。',
          options: [O('甲', '照建議：當 kernel 的 proc 等子的時間要比上層的短（例如 3 秒），或 kernel 停時先 sleep 子的、再停自己。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '跟「複合領域盟約」第 5 題是同一件事（那邊推薦 3 秒；盟約第 174 段改成想法草稿，停的時間差另有 fable 在想）。',
          preset: { answer: "跳過", why: "第 182 段：「2.這塊關於時間的我還需要沉澱思考，先不管」",
            note: "先不管：停的時間這版不管；孤兒照 kernel v0.1.4「自己處理」。fable 的想法在 `複合領域盟約調查-1207/06-停的時間差.md`，不進條文。" } },
        { id: '洞93', title: '洞 93　`ctl cancel <id>` 只收停著的（第 101 段乙）',
          context: '還在收件匣的（`--queue` 排隊、或等下次問模型）不能用 id 丟。',
          options: [O('甲', '照建議：收件匣的也收（退回，listen 回 `cancelled`、發 `cancelled`）。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '',
          preset: { answer: "乙", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "照現在、不加：`ctl cancel <id>` 只丟停著的那一句（第 101 段乙、執行中的本體 v0.1.8；擱著的輪也算停著，v0.1.15 第 4 條）；排隊的要退有 `ask -t` 逾時。main 第 193 段請你點頭的三處之一，算被「都按推薦」蓋到（調度者的讀法）。" } },
        { id: '洞94', title: '洞 94　`ctl cancel <id>` 丟停著的其中一句',
          context: '那句那行 history 拿掉，可是那一輪模型的 call 與工具結果留著，下一輪模型看到「沒有問題的回答」。',
          options: [O('甲', '照建議：條文定「丟一句只拿掉那句自己」。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '',
          preset: { answer: "甲", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "條文字面就是：`ctl cancel <id>` 只丟停著的那一句（執行中的本體 v0.1.8 第 2 條）。原型在那句是最後一句時連那一輪的呼叫與結果一起拿掉，跟字面有一點差，是程式的事。" } },
        { id: '洞95', title: '洞 95　`cancelled` 事件的時機與範圍',
          context: '正在跑的那一輪要等真的停下才發；`ctl stop` 停下的不發；`ask -t` 退回的也不發。',
          options: [O('甲', '照建議：照這樣，退回另出一個事件或併進 `cancelled`。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '',
          preset: { answer: "乙", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "照現在、不加：只有 `ctl cancel` 發 `cancelled`（v0.1.8），所以 `ctl stop` 不發、真停下才發是條文推得出的；`ask -t` 逾時退回不另發事件、也不併進 `cancelled`。main 第 193 段請你點頭的三處之一，算被「都按推薦」蓋到（調度者的讀法）。" } },
        { id: '洞96', title: '洞 96　`layout-check` 的「領域」',
          context: '頂層的資料夾一律當領域、不往裡查；寫檔用的暫存檔剛好碰到就算違規（原型改成暫存檔放 `PROC/agent/` 再換名）。',
          options: [O('甲', '照建議：條文寫明「頂層的資料夾都是領域」與暫存檔不准放頂層。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '檢查時呼叫、複合領域盟約的擬稿都已照這樣寫。',
          preset: { answer: "跳過", why: "第 169 段：「好，先放着」",
            note: "先不管：layout-check 不動（第 169 段第 5 題）。「頂層其他東西一律放 `X/<領域>/`」呼叫格式 v0.0.10 第 9 條本來就有；原型已經把暫存檔放進 `PROC/agent/` 再換名。" } },
        { id: '洞97', title: '洞 97　`X status` 呼叫與 `X/status` 檔',
          context: '頂層不准有 `status` 了（只有 `state`），可是 `X status` 呼叫照收，所以 `X status` 與 `X/status` 不再一樣。',
          options: [O('甲', '照建議：proc 的 `status` 別名拿掉，只留 `state`。'), O('乙', '不照：別名留著（或寫在備註）。')],
          recommend: '甲', note: '注意：複合領域盟約的「不問、AI 取的」寫了「status 別名不拿掉（洞 97 的建議不採）」，比佈局第 5 題也把 `status` 補進頂層白名單。選甲要跟那兩份對。',
          preset: { answer: "乙", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "不照：別名留著。洞的前提不成立：呼叫格式 v0.0.10 第 9 條寫明頂層包括 status（state 的別名），proc v0.1.0 也說 status 視同 state，所以 `X/status` 檔是准的；是原型 layout-check 白名單漏了。" } },
        { id: '洞98', title: '洞 98　kernel 的 `PROC/log` 與 target 自己的 log 是同一個檔',
          context: 'kernel 接的輸出與 agent 自己寫的混在一起，分不出誰寫的；log 一直長。',
          options: [O('甲', '照建議：等 log 規範（第 89 段）定檔名、輪替、誰清。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: 'log 規範已擬好（第 1、5 題就在答這件事）。',
          preset: { answer: "甲", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "log 規範已經出來（第 141～145 段，併進 proc v0.1.4、kernel v0.1.7）：`X/log` 只來自這隻的 stdout、stderr，aos 程式記的行寫 `時間 領域: 一句話`，每次起之前修剪；混在同一個檔是條文要的，靠行首的領域分。原型還是舊做法。" } },
        { id: '洞99', title: '洞 99　kernel 自己的錯加 `kernel <K>: `',
          context: 'K 是絕對路徑，一行常常很長；agent 當 kernel 時寫的是 agent 的根基，看起來像 agent 錯了。',
          options: [O('甲', '照建議：照這樣；要短可以只寫 `kernel:`，誰的 kernel 由呼叫的人自己知道。'), O('乙', '不照（寫在備註）。')],
          recommend: '甲', note: '複合領域盟約寫了「錯誤前綴 `kernel <根基>: ` 不改」。',
          preset: { answer: "甲", why: "第 193 段：「都按推薦，洞那兩題也是。」",
            note: "照這樣、不改短：呼叫格式 v0.0.11 第 6 條「它自己失敗時，英文說明寫出是它」（第 116 段，洞 76 照定）；llm kernel 也寫成 `llm kernel <L的根基>: …`。" } }
      ]
    }
  ];
})();
