這份是 kernel 規範的支線「名單存檔的開關」：kernel 的名單預設寫檔，`conf.json` 寫 `{"registry": "off"}` 才關；細項在檔尾。

# kernel：名單存檔的開關

← [kernel](readme.md)

X 是 kernel 的根基。名單是 kernel 記著底下每隻 proc 的那一份，見主線「名單與狀態存在哪」。

## 名單存檔的開關

名單存檔預設開：kernel 把名單寫成檔，再起時讀名單。

`X/kernel/conf.json` 寫 `{"registry": "off"}` 才關。

關掉時，名單與狀態只放在記憶體裡，不寫檔也不讀檔。

## 細項

### 名單存檔的開關

哪些算開：

- 沒有這個檔、沒有這個鍵、檔讀不了或不是 JSON、值寫成 `"off"` 以外的（含寫錯的），都算開。
- 值不是 `"on"`、`"off"`，或檔讀不了、不是 JSON 時，kernel 的 log 記一句英文（有 log 時）。沒有這個檔、沒有這個鍵時不記。

什麼時候讀：kernel 只在起來時讀一次，不在每次寫名單前重讀。跑著時改了，下次起來才算。

關掉時：

- 碟上舊的名單檔不讀也不刪。
- `X/kernel/procs/` 底下這次不認得的本體夾，kernel 不碰：不列、不刪。
- 同名的 `--name` 照支線 [exec.md](exec.md) 的「exec --name」擋下；不給 `--name` 時，kernel 取的 proc id 避開它們。

關掉時的後果寫在各條的細項：

- 主線的「停了之後留著」「kernel 停時與再起時」「名單與狀態存在哪」「kernel 底下的 kernel」。
- 支線 [exec.md](exec.md) 的「exec --env」、[rename.md](rename.md) 的「rename」。
- 支線 [as-kernel.md](as-kernel.md) 的「帶法」「拿掉」；帶了 kernel 領域的 agent 什麼時候讀這個檔，也寫在那裡。
