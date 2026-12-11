這份是 aos 擴充通用規範的現在全文：一個跑著的東西每一級實際帶了哪些平級領域或擴充、怎麼看、怎麼當場帶上、原始碼夾裡怎麼寫；出處看 [map/ext-common.md](map/ext-common.md)。

aos 擴充通用規範 0.9.0（需要 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0；跟介面通用規範同一類：哪一級要用，就在那一級的規範檔頭聲明需要本規範）：
    基礎通用規範・版本號第3條講的是一份規範怎麼寫擴充（短名字、版號、開頭寫需要什麼）；本規範講的是一個跑著的東西實際帶了哪些、怎麼看、怎麼帶上。

## 每一級各管自己底下的

    1.ext：每一級都可以有的一個請求，管的是那一級底下帶了什麼。一級只管自己底下的，不替別級列、不替別級帶。
        X ext …：X這個根基身上帶了哪些平級的領域（例如agent、kernel：兩個是平級的，都吃上一級的ext）。
        X agent ext …：agent領域裡面帶了哪些擴充（例如goal）；X eca ext …：eca那一級的擴充。別的領域要用，照這個樣子接在自己的領域名後面（X <領域> ext …）。
    2.ls：列出這一級帶了哪些。
    3.add <名字>：當場帶上，不重起。帶上之後記進本體裡的清單（第6條），停了再起還在；不回寫原始碼夾。
        哪些能當場帶上、帶不上時怎樣，由用到本規範的那一級自己的規範寫。
        本體裡那一級的meta.json被改壞（讀不成）時，不覆寫它，這次照原始碼夾那一級的清單（第5條）跑並警告；這時add只在這次有效，停了就沒了。
    4.拿掉（rm）這版沒有。

## 原始碼夾裡怎麼寫

    5.一開始帶哪些，寫在原始碼夾S的meta裡（meta的位置由.aosm的 "meta" 指出，見下面）。一級一份，每一級只寫自己底下那一層有什麼，不把下面幾層的都寫在最上層：
        X這一級：S/.aosm指出最上層那份meta，寫這一級有哪些領域（例如agent、kernel；agent也寫）——也就是起來時要帶哪些。
        任何一個子領域那一級：那一級自己的.aosm指出那一級的meta（例如 S/agent/.aosm 指出 agent 那一級的 meta.json），寫那一級有哪些（例如agent那一級寫compact、goal）。子領域不限agent、eca。
        .aosm只用來找這一層的meta在哪：上一層的.aosm不替下面各級指路。.aosm用 "meta" 這個鍵指路，例如最上層 S/.aosm 是 {"meta": "meta.json"}、S/meta.json 是 {"ext": ["agent", "kernel"]}，S/agent/.aosm 是 {"meta": "meta.json"}、S/agent/meta.json 是 {"ext": ["compact", "goal"]}。
        meta是一個JSON物件，"ext" 是一串名字。列了的才帶，沒列的不帶。清單不直接寫在.aosm裡。

## 本體裡的清單

    6.每一級的清單在跑起來的本體裡也有一份meta.json，一個檔四個鍵（不另外存在別的檔）：
        "ext"：現在有的全部。
        "ext-original"：一開始有的；第一次起來時從原始碼夾那份（第5條，那邊的鍵照舊叫 "ext"）抄進來（「從原始碼夾那份抄」這半句暫定，洞 253）。本體裡還沒有這份meta.json，就是第一次起來。
        "ext-added"：後來add帶上的（第3條）；原本就在"ext-original"裡的不算。
        "ext-deleted"：被移除掉的。
      起來之後（含停了再起）只看本體這份，不回寫原始碼夾。
      起來時以"ext"為準，另外三個是記錄；寫檔時四個一致（"ext"＝"ext-original"加"ext-added"、減掉"ext-deleted"）；add把名字記進"ext"與"ext-added"（原本就在"ext-original"裡的只記進"ext"）、當場寫檔，名字原本在"ext-deleted"裡的先從那裡拿掉；
        停著時手改"ext"，下次起來照改的帶；另外三個不替他補齊，跟"ext"對不上時以"ext"為準。
      放在本體的哪裡：X這一級是 X/meta.json；任何一個子領域那一級都是 X/<領域>/meta.json（例如 X/agent/meta.json、X/eca/meta.json），子領域不限這幾個。
        那一級在才有那一級的檔：例如是eca才寫 X/eca/meta.json，不是eca的本體沒有eca/夾。本體也跟原始碼夾一樣，每一級自己有.aosm，用 "meta" 指自己那一層的meta.json（例如 X/.aosm 指 X/meta.json、X/agent/.aosm 指 X/agent/meta.json）。

## 清單是登記

    7.一個物件具備哪些領域，不是純看meta.json：meta.json是結果，先有了領域，才去meta.json登記。物件可以有某個領域卻沒登記（例如悄悄變成kernel）。
        程式可以靠meta.json，但要自己承擔這個風險。
      所以：原始碼夾的清單（第5條）是「起來時要帶哪些」；本體的清單（第6條）是登記，先帶上、成功了才登記；有沒有某個領域以實際為準。
        例如是不是eca以實際為準：llm是eca-llm（CLI轉接）、原始碼夾最上層清單沒寫eca的agent，也算有eca，起來後照實際登記；清單寫了eca、llm卻不是eca-llm的，不算eca、不登記（eca 第9條）。

