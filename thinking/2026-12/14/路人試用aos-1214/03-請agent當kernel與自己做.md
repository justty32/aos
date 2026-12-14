路人試用 aos 走查的第 4 步後半：請第一隻 agent 成為有限制 namespace 的 kernel 並在底下掛另一隻 eca（他的原話）、開始自己做（推）；每步寫期待、現在實際給的、差在哪。

# 第 4 步後半：請 agent 當 kernel，與自己做

← [入口](README.md)｜上一份 [02-安裝與第一隻](02-安裝與第一隻.md)｜下一份 [04-轉正後的樣子](04-轉正後的樣子.md)

## 第 4 步之二：請它成為 kernel，底下掛另一隻 eca

**期待（他的原話）**：示範跟 agent 說：aos home 在這邊，請它成為 kernel，有限制 namespace 的那種，並在它底下掛另一隻 eca。

**現在**（讀程式與文件得知；要真模型，沒實跑）

- 跟 agent 說：`agent ask` 或在它的畫面裡打字都行。它的環境裡本來就有 `AOS_HOME`，系統提示叫它需要時讀 `$AOS_HOME/doc/agent.md`。
- 成為 kernel：有。`aos req "$AOS_AGENT_SELF" ext add kernel`，`agent.md` 有寫。出廠的 eca-claude 不列 kernel，是當場加上的（第 300、313 段）。
- 底下掛另一隻 eca：有。`kernel exec --cwd … $AOS_HOME/src/eca-claude-sub`，`agent.md` 有寫。
- 限制 namespace：只有原型有，規範沒有，`agent.md` 一個字沒提。
  - 現在的做法不是「kernel 的一種」，是被起的那一夾自己帶一份清單 `S/kernel/ns`（一行一項：`ro 路徑`、`rw 路徑`、`mail 某隻的根`）；kernel 起它時用 bwrap 關起來，清單以外的看不到、寫不了。
  - 所以要多一個前提：bwrap。
  - agent 要照做，得把 eca 的原始碼夾抄一份到 `$AOS_HOME` 外面、加清單、再起。抄出來就撞上下面之三的「複製出來就壞」；Claude Code 自己的設定夾也要列進清單，不然關在裡面的那隻看不到帳號。

**差在哪**

- 「成為 kernel」「掛另一隻 eca」現成，agent 讀了 `agent.md` 就會做。
- 「有限制 namespace 的那種 kernel」現在沒有這樣東西。有的是每個原始碼夾自己帶清單。他 12-09 說過「之後我們會做namespace kernel」（第 268 段），12-12 說「可以盡力就好」「能自由組合的組件」（第 495 段）、「應該要晚一點了」（第 504 段）。
- 兩種讀法要他說：這種 kernel 底下起的一律關起來（關多少由 kernel 定）；還是照現在，各夾自己帶清單、kernel 只是照做。
- `agent.md` 沒寫 namespace，agent 不會知道有這回事。
- 邊緣狀況：
  - 第一隻 eca 自己沒被關，它是全開的；示範裡被關的是第二隻。把「全開」的風險接住的是這一步，可它排在第一隻之後。
  - 這個示範靠真模型照一句話做對好幾步。做歪了，路人看不出歪在哪；門面上同時擺出「它實際會下的那幾句指令」比較穩（推）。
  - 人要怎麼看結果：`aos req . kernel ls -l` 列出它底下的；第二隻在 `yyy/kernel/procs/kkk/kernel/procs/<名>/`。這句現成。

## 第 4 步之三：開始自己做（推）

**期待（推）**：複製一個範例夾，改系統提示，加一支自己寫的工具，起來。再往下：換模型、寫自己的 proc、照規範自己做一套。

**現在（實測）**

- `cp -a $AOS_HOME/src/alice ~/my/bob` 之後 `aos exec ~/my/bob agent ask hi` 退 126（`is a folder with no exec metatable`）。原因：`.exec`、工具、`agent/llm` 那行、hook 都是指回安裝樹的相對路徑。`$AOS_HOME` 裡面又不該改（佈局第12條）。
- 手改四處就能跑：`.exec` 的連結、`agent/llm` 那一行、`agent/tools/` 的連結、`agent/hooks/` 的連結，都改成絕對路徑。
- 自己寫的工具很容易：一個可執行檔，收到 `tooldef` 印自己的說明，其他時候從 stdin 讀 JSON。放進 `agent/tools/` 就被認到，實測 `tool results: HI`，掛在 kernel 底下也一樣。
- 我們自己的做法（`aos9-switch` 的 `mark`、`templates` 重抄範本並改連結）綁在 `~/aos9` 的排法上；用 lua 寫夾的 lib（`proto9/tool/lualib`）沒裝。
- 接真模型有三條路，沒有「貼一把金鑰就能用」的短路：
  - eca（Claude Code）。
  - `llm/litellm` 轉接：要本機有一台 OpenAI 相容的代理，不送金鑰，模型名有前綴白名單。
  - llm kernel：`conf.json` 加一份權限 600 的金鑰檔，上游走 OpenAI chat completions。
- 照規範自己做一套：介面檢查程式 12-14 刪了（條文 iface-check 0.4.0 還在），測試 12-14 全刪。

**差在哪**：「自己做」是這個工具包的賣點，卻是整條路上最沒路的一段。最小的缺口是「範例複製出來就能跑」。
