這份是 aos tooldef 的現在全文：一支可以拿來當工具的函數怎麼描述自己、怎麼被叫；這夾現在有概念（「一個可以拿來當工具的函數」）、規範（文字與檢查器 .exec）、實作（.exec 本身也是一支工具，描述是 tooldef.json）、出處（map.md）。

← 檢查器與實作：[.exec](.exec)（`<這夾> <target>`，答 `ok` 就是工具）｜它的描述：[tooldef.json](tooldef.json)｜出處：[map.md](map.md)

aos tooldef 0.5.0（需要 基礎通用規範 ≥ 0.5.0；承繼基礎通用規範・操作的exec，加上tool的JSON Schema描述）：

## 描述與呼叫

    一個可以拿來當工具的函數。
    1.描述：X爲資料夾時讀 X/tooldef.json（只認這個名字，不套找檔規則），而且X要有exec的metatable（基礎通用規範・操作第5條）；X爲檔案時，跑X、argv是 tooldef（X tooldef），stdout就是那份json。
      內容：{"name": "...", "description": "...", "inputSchema": {JSON Schema}}
      name只用英文字母、數字、_、-，1～64字，不必跟資料夾同名。description可以是空字串。
      X爲檔案時：沒有執行權的純文字檔不算工具；X tooldef 只讀stdout，stderr分開。
    2.呼叫：跑X（基礎通用規範・操作第6、10條），參數json走stdin；stdout爲結果（給模型看的）；返回碼0表示成功，非0表示失敗，結果照樣交給模型。失敗時stdout寫什麼不另外定。
      結果只算stdout，stderr分開、不交給模型。工具想讓模型看到錯誤，就自己把錯誤印到stdout。stderr接到哪裡不在這裡定。
