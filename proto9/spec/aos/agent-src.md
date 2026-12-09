這份是 aos agent・原始碼的現在全文（agent 的定義，還沒跑起來的那一份）；UA 哪條到這裡哪條看 [map/agent-src.md](map/agent-src.md)。

aos agent・原始碼 0.4.1（需要 基礎通用規範 ≥ 0.1.0、擴充通用規範 ≥ 0.1.0、kernel ≥ 0.2.0、tooldef ≥ 0.2.0、agent・執行中的本體 ≥ 0.2.0；領域爲agent）：
    這是agent的定義，還沒跑起來。

## 起成一隻

    1.必須能用 kernel exec <S> 起成一隻；起來的那隻符合agent規範・執行中的本體，它的src指回S。
    2.不認得的呼叫：返回碼非0，stdout用英文說明，不做任何事（同proc 第6條）。
      不帶argv、環境裡又沒有AOS_PROC_SELF（不是被kernel exec起的）：也一樣，不變成agent。
        被kernel exec起的（有AOS_PROC_SELF）照第1條，起成一隻。

## 預設：唯讀查與資料夾擺法

    3.用跟執行中的本體同一組名字，唯讀查這份定義的預設（起來之後一開始的樣子）：
        S agent llm：預設的llm（路徑與參數）。
        S agent system：預設的系統提示文字。
        S agent tools ls、S agent tools get <名字>：預設的工具。
        S agent hook ls [-a]、S agent hook <事件> ls：預設掛的hook。
      只能看，沒有set、add、rm。沒有的項目就印空。原始碼裡面怎麼擺不管。
    4.S爲資料夾時，預設也可以直接擺在 S/agent/ 底下，打開就看得到（對上基礎通用規範・呼叫第4條：S agent system 就是 S/agent/system，是直接讀的檔）：
        S/agent/llm：一行，路徑與參數（同 S agent llm 印的）。
        S/agent/system：系統提示文字。
        S/agent/tools/：一支工具一個（合tooldef介面的檔案、資料夾或連結）。
        S/agent/hooks/<事件>/notify/、S/agent/hooks/<事件>/blockable/：一個hook一個，放在哪個就是哪一種；逾時一律用預設60秒，要能改以後再說。
      找檔規則（system是第一個用的；一個名字一份內容的，像llm，也照這條）：
        名字N可以帶任意副檔名。同時有好幾個時只取一個，順序：N > N.json > N.md > N.txt > 其他（照字母與數字的預設排序）。
        .json會自動識別：內容合 {"role": ..., "text": ...} 這種一則（或一串這種則）就照則讀；不合就當一般文字。
        `.sock`、`.in`、`.out` 結尾的看檔案種類：`N.sock` 真的是 unix socket、或 `N.in` 與 `N.out` 兩個都是 FIFO，才算基礎通用規範・呼叫第 4 條的呼叫；普通檔不管叫什麼，都照這條當內容讀。
      撞名：S/agent/ 底下放了跟子指令同名、又叫得動的東西（例如一支叫 add 的工具 S/agent/tools/add、FIFO 的 S/agent/system.in 與 system.out、S/agent/llm.sock），照基礎通用規範・呼叫第4條會先叫到它，不是S；規範不另立規則，放的人自己承擔。
    5.沒有 S agent cwd，S/agent/cwd 也不讀（擺著也不算預設）。
      agent沒有自己的cwd，cwd只有kernel與proc有（kernel 第5條的exec --cwd、proc 第8條的cwd／cwd set）；起來時的cwd見agent・執行中的本體第28條。

## 一次性的 agent ask

    6.agent ask：臨時起一隻、交這句話、等到回答印在stdout，然後收掉。（可選）一份定義因此本身就是一支工具。

## 帶哪些擴充

    7.這份定義起成的那隻帶哪些，照擴充通用規範第5條一級一份寫在S的meta裡：S/.aosm指出最上層那份，寫這一級有哪些領域（例如agent、kernel）——也就是起來時要帶哪些（暫定，洞 251）；
        S/agent/.aosm指出agent那一級那份，寫agent的擴充（例如goal、compact）。列了的才帶，沒列的不帶。
      一個物件具備哪些領域，不是純看meta.json（擴充通用規範第7條）。
        所以（暫定，洞 251）：S的清單是「起來時要帶哪些」；跑起來的本體裡那份（擴充通用規範第6條）是登記；有沒有某個領域以實際為準。
