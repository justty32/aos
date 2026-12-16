這份是 agent 規範的支線「原始碼」：agent 的定義（還沒跑起來的那一份）怎麼起成一隻、怎麼唯讀查預設、資料夾裡怎麼擺、一次性的 agent ask、帶哪些擴充；細項在檔尾。

# agent：原始碼

← [agent](readme.md)

exec、「檔名與找法」「物件具備領域」見 aos規範/base；「寫在檔裡的」「帶 $ 的字」見 aos規範/base/req；原始碼夾的 meta、本體裡的清單見 aos規範/base/ext；「不認得的呼叫」、`src`、cwd 見 aos規範/proc；kernel exec、`AOS_PROC_SELF`、`exec --cwd` 見 aos規範/proc/kernel；tooldef 見 aos規範/llm 的支線 tooldef。llm、system、tools、ask 見主線，hook 見支線 [hook.md](hook.md)。下面的 S 是一份 agent 的原始碼，X 是它起成的那隻的根基。

## 起成一隻

S 必須能用 `kernel exec <S>` 起成一隻；起來的那隻合這份規範的主線，它的 `src` 指回 S。

## 原始碼不認得的呼叫

不認得的呼叫：返回碼非 0，stdout 用英文說明，不做任何事，同 aos規範/proc 的「不認得的呼叫」。

不帶 argv、環境裡又沒有 `AOS_PROC_SELF`（不是被 kernel exec 起的）：也一樣，不變成 agent。被 kernel exec 起的（有 `AOS_PROC_SELF`）照「起成一隻」起成一隻。

## 唯讀查預設

用跟跑著的那隻同一組名字，唯讀查這份定義的預設，也就是起來之後一開始的樣子：

- `S agent llm`：預設的 llm（路徑與參數）。
- `S agent system`：預設的系統提示文字。
- `S agent tools ls`、`S agent tools ls -j`、`S agent tools get <名字>`：預設的工具。
- `S agent hook ls [-a]`、`S agent hook <事件> ls`：預設掛的 hook。

這些都是跑 S（exec），argv 是後面的字：`S agent llm` 就是跑 S、argv 是 `agent llm`。只能看，沒有 set、add、rm。沒有的項目就印空。原始碼裡面怎麼擺不管。`help` 也是這樣叫：`S help`、`S agent help` 印出那一級收什麼（見 aos規範/base 的「help」）。`help` 後面接字建議也往深處看，跟跑著的 agent 一樣（見 aos規範/base 的「help 後面接字」）。

## 資料夾裡的擺法

S 是資料夾時，預設也可以直接擺在 `S/agent/` 底下，打開就看得到；`S/agent/system` 就是直接讀的檔。

- `S/agent/llm`：一行，路徑與參數，同 `S agent llm` 印的；照 aos規範/base/req 的「寫在檔裡的」讀。
- `S/agent/system`：系統提示文字。
- `S/agent/llm-timeout`：一行秒數，問模型一次的上限（見支線 [timeout.md](timeout.md)）；沒有這個檔就用預設。
- `S/agent/tools/`：一支工具一個（合 tooldef 介面的檔案、資料夾或連結）。
- `S/agent/hooks/<事件>/notify/`、`S/agent/hooks/<事件>/blockable/`：一個 hook 一個，放在哪個就是哪一種；逾時一律用預設的。

找檔規則見細項。

## 原始碼沒有 cwd

沒有 `S agent cwd`，`S/agent/cwd` 也不讀，擺著也不算預設。

agent 沒有自己的 cwd，cwd 只有 kernel 與 proc 有（kernel 的 `exec --cwd`、proc 的 `cwd`、`cwd set`）；起來時的 cwd 見主線「agent 沒有自己的 cwd」。

## 一次性的 agent ask

`S agent ask`：臨時起一隻、交這句話、等到回答印在 stdout，然後收掉。可選。一份定義因此本身就是一支工具。

這也是跑 S（exec），argv 是 `agent ask` 與後面的字。

## 原始碼帶哪些擴充

這份定義起成的那隻帶哪些，照 aos規範/base/ext 的「原始碼夾裡怎麼寫」一級一份寫在 S 的 meta 裡：

- 最上層那份（預設 `S/meta.json`）寫這一級有哪些領域，例如 agent、kernel，也就是起來時要帶哪些。
- agent 那一級那份（預設 `S/agent/meta.json`）寫 agent 的擴充。

列了的才帶，沒列的不帶。S 的清單是「起來時要帶哪些」；跑起來的本體裡那份是登記。收不收某個領域的字（例如 `X eca …`）看清單；真的有沒有那個領域，還是以實際為準（見 aos規範/base 的「物件具備領域」）。

## 細項

### 資料夾裡的擺法

找檔規則：`system` 是第一個用的；`S/agent/` 底下一個名字一份內容的（單一檔的設定，像 `llm`、`llm-timeout`）都照這條；一個夾放好幾份的（像 `tools/`、`hooks/`）不算。

- 名字 N 可以帶任意副檔名。同時有好幾個時只取一個，順序：`N > N.json > N.md > N.txt > 其他（照字母與數字的預設排序）`。
- `.json` 會自動識別：內容合 `{"role": ..., "text": ...}` 這種一則（或一串這種則）就照則讀；不合就當一般文字。

`S/agent/llm` 那一行：

- 路徑可以是相對路徑，從那個檔所在的夾算。
- 「帶 $ 的字」裡會換的字照原樣留著，不接那個夾；起成的那隻每次問模型才換。
- 例：`$AOS_HOME/bin/aos req $AOS_LLM_KERNEL llm call --model smart-good`。這一份定義不寫死是哪一隻 llm kernel：起成一隻時用 `exec --env AOS_LLM_KERNEL=<根基>` 給（見 aos規範/llm/kernel 細項的「llm call 問一次模型」）。
- 起成一隻時那一行叫不起來（見 aos規範/base/req 的「叫不起來與跑了失敗」，含切不成字，例如引號沒關）：照樣起成一隻，status 警告一行，用英文寫為什麼。
- 之後每次問模型，沒問成的原因寫同一個為什麼，不寫成沒設 llm。修好了（給了缺的 env 再起，或 `llm set` 換一行）就照常問。

`S/agent/tools/`、`S/agent/hooks/` 裡的一個就是一個 target，不帶 argv。
