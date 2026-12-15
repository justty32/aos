已搬到 proto9/spec-new/base/iface，這裡凍結。這份是 aos 介面通用規範的現在全文：用一個物件 A 描述物件 target 時，照規則 1～5 怎麼判斷；這夾現在有規範（文字）與子介面 iface-check，概念在基礎通用規範，沒有檢查器、沒有實作（12-14 刪了）。

← 概念：[基礎通用規範・概念](../base/01-概念.md)「然後是第一個概念：介面」那兩行

aos 介面通用規範 0.3.2（需要 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0）：

## 判斷規則

    你用物件A去描述物件target。那物件A需符合以下判斷中的至少一種，判斷時應從規則1~N依序判斷。
    1.若物件A爲可執行檔案，則能夠呼叫A <target>去判斷物件B是否符合要求，答案走stdout：若符合則stdout第一行爲ok；stdout爲空時，照舊以返回碼0爲符合。其中<target>爲unix路徑。
    2.或物件A爲可讀取檔案，則能夠用符合以下使用方式的程式配合該檔案進行判斷，執行方式爲<程式> <介面檔> <target>，答案同規則1。
    3.若物件A爲可寫入檔案，則能夠用echo "<target> <result>" > <介面檔>來進行判斷，其中>也可以是>>，也就是不管是append或override，只要支援其中一種就可以。<result>是回覆路徑。
    4.若物件A爲資料夾，且A/.iface爲符合規則1的檔案，那就用這個檔案跑規則1。若A/.iface不存在，則找A/.exec(.exec 是 exec 的 metatable，見基礎通用規範・操作第5條)。.iface和.exec都必須是符合規則1的可執行檔，若不是，算作此規則失敗，並不繼續規則5的判斷。ps.後續可能會有其他的規範，將.iface,.exec的路徑替換成其他的(寫在.aosm指出的meta裡，見第5條)。

## 比佈局

    5.若物件A爲資料夾，則可以直接將其佈局拿去跟物件B比對，A有的B也必須有，但A沒有的就忽略。具體比對程度僅到"存在與否"和"是否爲資料夾"，權限/檔案屬性/rwx皆忽略。比對後，會逐一對整個檔案樹上的所有節點(物件)，進行規則1~4的判斷，全部通過才算介面符合。ps.其中可能會有一些類似跳脫字元的東西，比如.aosm不會被算在其中做判斷，要有的話需要用.aosma之類的。
      詞寫在iface領域的meta裡，.aosm照舊只指路：
        比佈局時，介面夾A每一層資料夾自己的 .aosm 可以寫 "meta": {"iface": "<路徑>"}，指到這一層用的iface領域的meta。
            "meta" 是一個物件：鍵是領域名，值是那個領域的meta的路徑。這份規範只看 "iface"；別的鍵是別的領域的，不看。
            路徑：絕對路徑照用；$AOS_HOME/ 開頭換成環境變數；其餘從這份 .aosm 所在的資料夾算。
        meta是一個普通檔，內容是一份JSON物件。這版認一個鍵 "layout"（物件），收下面的詞；以後iface領域別的設定也放這份meta。
        只管指它的那一層，不往下傳；子夾要用，就在子夾自己的 .aosm 指（可以指同一份meta）。
        指到的meta就在這一層裡（跟這份 .aosm 同一個資料夾）時，它不算這一層的成員：同 .aosm，不算對target的要求，不跑規則1～4。
        iface領域的meta沒有預設：沒指就是沒有，這一層的meta.json照舊是成員、照舊要比（擴充通用規範第5條「預設吃那一級的meta.json」只管ext清單；這裡若也吃預設，上一句會讓它不算成員，介面夾就沒辦法要求target有meta.json）。
      沒指meta、或meta裡沒寫 "layout" 的那一層照舊：A有的target必須有，A沒有的不管。
      "layout" 認五個鍵；名單裡寫的都是target那邊的名字（A的 .aosmi 對到 ".aosm"）：
        a.必須有、可以缺：
            "all_optional": true／false　A這一層有、又沒列在 "optional"、"required"、"callable" 的格，target可不可以缺。
                不寫或false：都必須有（同沒寫 "layout" 的那一層）。true：都可以缺；有，就照A的那一格判。
            "optional": [名字…]　列到的，target可以缺；有，就照A的那一格判。
            "required": [名字…]　列到的，target必須有；照A的那一格判。
            兩張名單不管 all_optional 是true還是false都能寫：寫的是例外、還是重述一次，都照名單。
            名單可以點A這層沒有的名字：optional＝准有、required＝必須有；是檔是夾都行，裡面不管。
              所以介面夾放不進去的名字（.exec、.iface）、檔或夾都行的名字（例如 ctl），都點得到。
            同一個名字同時在 "optional" 與 "required"，算介面寫錯。
        b."others": true／false／"<介面路徑>"　沒被點到的成員：
            沒寫或true＝不管；false＝不准有；介面路徑＝每一個都要合那個介面（照規則1～5判 target/<成員>）。
            被點到＝A這一層有同名的格，或列在 "optional"、"required"、"callable"。target的 .aosm 永遠不算。
            介面路徑：絕對路徑照用；$AOS_HOME/ 開頭換成環境變數；其餘從這份meta所在的資料夾算。
        c."callable": [名字…]　要跑得動或收請求：列到的名字target要在（除非也列在 "optional"），而且是下面其中一種：
            可執行檔或sock；或資料夾裡有可執行的 .exec、sock的 .sock、或 .in 與 .out（兩個都是FIFO）；或旁邊有 <名字>.sock、<名字>.in 與 <名字>.out。
            只看型態與執行權，不執行、不連線、不寫入；只能讀的普通檔不算。
              所以 .sock 檔還在、程式已經死了，也判成收請求；停的那一方要照請求規範第3條收拾乾淨。
            "." 是target這一夾自己。讓它跑得動或收請求的那幾個名字（.exec、.sock、.in、.out、<名字>.sock…）都算被點到。
            A這一層也有那一格時，兩邊都要過。
            「真的叫一次看看」這版不認。
      先判完這一層「缺的、種類不對的、不准有的、跑不動也不收請求的」，全部列出；都沒有，才跑檢查程式與 "others" 的介面。
      帶入口的資料夾只跑入口，它指的meta不生效（提醒一行）。
      只讀介面這邊的 .aosm 與meta；target的 .aosm 寫什麼都不影響判斷。
      不合的原因一行一個：
        T/x: missing
        T/x: not allowed (not in the interface)
        T/x: not callable (want an executable file, or a folder with .exec, .sock, or .in and .out)
      介面寫錯，答 error:、返回碼2：
        介面這邊的 .aosm 不是JSON物件；"meta" 不是物件，或 "iface" 不是字串；
        meta不在、不是普通檔、不是JSON物件，或有不認得的鍵；"layout" 不是物件，或有不認得的鍵；"all_optional" 不是true、false；
        名單不是字串陣列、名字空的、含 /、是 ..、同一張裡重複；同一個名字在 "optional" 與 "required"；"." 寫在 "optional" 或 "required"；
        "others" 不是true、false、字串；介面路徑不在。
      .aosm 裡會改變判斷結果的，只有 "meta" 底下的 "iface"；其他鍵照舊只讀、只列。
