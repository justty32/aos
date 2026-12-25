lua-steps-1225：Lua 計畫的第 1、2 步做好了，可以自己試：同一個計數器三種做法，叫的人分不出來；用 Lua 直接叫 agent 與模型也能用，但一段簡單的程式只比 shell 好一點。

# Lua 第 1、2 步：你來試（2026-12-25）

## 結論

- **第 1 步成立。** 同一個計數器，用腳本資料夾、Python、Lua 各做一份，叫起來輸出、錯誤、結束碼、help、重起後留下的值都一樣。唯一例外：詞裡如果有不是正常文字的位元組（不是合法 UTF-8），aos 會先擋下，腳本那份則會自己收到，錯誤訊息因此不同。
- **第 2 步能用。** `llm("…")`、`agent(某某):ask("…")` 就是普通函數。你可以給一個函數說「怎樣才算好答案」，不符合就帶著原因再問，最多三次；失敗會直接說原因。
- **比 shell 好嗎？** 只叫一兩次：差不多，用 shell 就好。要判斷答案、重問、分辨哪種失敗：Lua 好讀很多。

## 試試看

照順序貼。它自己開一棵小樹，不碰你的活樹；兩隻 agent 與模型都是 haiku，會用一點你的 Claude 額度。

**1. 開起來**（約 5 秒）

```
cd ~/repo/aos/proto9/tool/lualib/trial && ./try up
```

看到三行 `up: …`，結尾是 `llm`、`bold`、`careful`。

**2. 比對三個計數器**（約 10 秒）

```
./try check
```

看到一排 `ok`，一個 `DIFFERENT`（就是上面那個例外），最後一行 `check: 59 same, 1 different`。

**3. 問兩隻 agent 同一件事，再讓模型比較**（約 7～20 秒，偶爾更久）

```
./try run examples/two.lua "午餐吃飯還是吃麵？"
```

看到 `A（bold）`、`B（careful）` 兩個回答，再一行 `比較：`。問題可以換成你自己的。

**4. 同一件事的 shell 版**

```
./try run examples/two.sh "午餐吃飯還是吃麵？"
```

看到的格式一樣，回答的字每次會不同。

**5. 收掉**

```
./try down
```

看到一行 `down: removed …`，整棵小樹刪掉。

## 看這兩個檔就能判斷

[two.lua](../../../../proto9/tool/lualib/trial/examples/two.lua) 與 [two.sh](../../../../proto9/tool/lualib/trial/examples/two.sh) 做同一件事。Lua 版最重要的幾行：

```lua
local function names_one(answer)          -- 怎樣才算好答案
  return answer:match("^[AB]: %S") ~= nil, "start with 'A: ' or 'B: '"
end
local a = agent(procs .. "/bold"):ask(question)
local b = agent(procs .. "/careful"):ask(question)
local verdict = llm(…, {ok = names_one, tries = 3})
```

| | Lua | shell |
|---|---|---|
| 這個例子的行數（不算空行、註解） | 14 | 19 |
| 判斷答案、不好就重問 | 寫一個函數 | 自己寫迴圈、計次、把原因接回去 |
| 失敗 | 不處理也會停下來說原因 | 每次呼叫後面都要自己接 |
| 模型的 JSON | 看不到 | 要自己用 `jq` 包和拆 |
| 同時問兩隻 | 還不行，一隻問完才問下一隻 | 加 `&` 就行，試過約省一半時間 |
| 接檔案、接別的指令 | 比較囉嗦 | 本來就是它的長處 |

**老實說：** 好處大多來自後面那個 176 行的小程式庫，不是 Lua 這個語言；換成 Python 寫，也會得到差不多的東西。Lua 真正可能贏的地方是下一步：一個常駐的地方，裡面同時等很多個 agent。

## 先照推薦做、還沒定的

計畫裡第 2、3 題你還沒選，這裡先照推薦的做，都好改：計數器的值以硬碟上的檔為準；要改值就請那個程式改。
所以計數器跑著的時候，你直接改 `count` 檔：腳本那份會看到，Python 與 Lua 那兩份會默默蓋掉你的字。

名字（`trial`、`try`、`bold`、`careful`、`ok`、`tries`）都是暫時的。

## 要知道的

- 這台有的四種 Lua（5.1、5.4、5.5、LuaJIT）都跑過，沒裝新東西。5.1 有個缺點：沒接住的錯誤只印 `(error object is not a string)`。Lua 版的計數器只能用 LuaJIT。
- 「不好就重問」不保證問得到：真的試過要 haiku 用 15 個字以內回答，三次都太長，程式就停下來說 `not ok` 和原因。
- 公司那台沒試。
- agent 背後的模型失敗時，aos 回的是「收下了，還沒好」，跟「太慢」是同一個結束碼，只能看訊息分辨。
- 一次執行最多叫 50 次模型或 agent，防止迴圈燒額度，可以改。
- 不要了：刪掉 `proto9/tool/lualib/trial/` 一個夾就好，它沒有裝進 aos，別的地方也沒改。

給 agent 看的用法與錯誤種類：[trial/README](../../../../proto9/tool/lualib/trial/README.md)（英文）。計畫：[lua-plan-1225](../lua-plan-1225/README.md)。
