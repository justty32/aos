已搬到 proto9/spec-new/base/home，這裡凍結。這份是 aos 安裝佈局（$AOS_HOME）現在的全文。

aos安裝佈局（$AOS_HOME）0.6.0（需要 kernel ≥ 0.2.0、tooldef ≥ 0.2.0；照sudo apt裝完的樣子；不是基礎操作或請求上的規範）：

## env

    1.AOS_HOME要在env裡（絕對路徑，不能有空白），程式不猜。kernel exec照env往下傳，它起的每一隻都拿得到。

## 各夾放什麼

    2.$AOS_HOME/bin/：人會打的指令，例如 aos，也包括 iface-check 這類檢查器。
    3.$AOS_HOME/lib/：程式庫。
        工具、介面檔要用的程式庫放 $AOS_HOME/lib/<名>/；怎麼找是實作。
    4.$AOS_HOME/src/：出廠的原始碼（定義），例如 src/agent。
    5.$AOS_HOME/tool/：出廠的工具包，一包一個夾：tool/<包>/<工具>/（每支合tooldef介面）。
    6.$AOS_HOME/iface/：介面定義，就是 aos 各領域規範的全文：第一層一個節點介面一夾（例如 iface/agent），其餘在 iface/other（例如 iface/other/tooldef）；不帶每一條的出處。
    7.$AOS_HOME/doc/：文件。
    8.$AOS_HOME/bin/ 只放人會打的指令，可以是連結；程式本身與程式庫放 lib/。
    9.kernel是指令，放bin/；src/放能被kernel exec起的原始碼夾，例如 src/agent。
    10.proto8的packs這個名字退場：出廠工具包就叫tool。

## 不放在 $AOS_HOME 的

    11.執行中的東西（跑起來的kernel、agent的本體、log）不放$AOS_HOME，放別處（例如 ~/.aos/）。
    12.$AOS_HOME裡全是裝進去的東西，aos的程式不往裡寫：整棵可以整個換掉、整個刪掉。
        程式自己要記住的東西（例如介面檢查程式改過的timeout、readonly），存到$AOS_HOME外面；放哪是實作。
    13.金鑰與每台機器自己的設定也不放$AOS_HOME。

## 安裝

    14.安裝時目的夾不是空的就拒絕，什麼都不動；要換新的，整棵刪掉再裝（第12條）。
        換版就是這樣：停掉用它的kernel，整棵刪掉，裝回同一個路徑，再起。不留上一版、不並排裝；要退回，拿舊版照樣再裝一次。
        安裝不收每台機器自己的選項（第13條），也不查有沒有東西正在用$AOS_HOME。
    15.跑起來的樹會記著指進$AOS_HOME的絕對路徑（bin/<指令>、src/<名>、tool/<包>/<工具>、lib/裡被連到的檔）。這些路徑算介面：改名或拿掉，用到它的樹就得重做；路徑不變，換版後樹原樣接得回來。

## 照名字找節點介面的定義

    16.要照名字找節點介面<名>的定義時，先依序找AOS_IFACE_DEFS列的夾，再找$AOS_HOME/iface/（第6條）；先找到的算數。
        AOS_IFACE_DEFS可以不設：值是一串夾，用逗號分開，每個都是絕對路徑（路徑裡不能有逗號）。沒設、空字串、空的項都不算；不是絕對路徑的項算寫錯；不在的夾跳過。
        每個夾照第6條的樣子擺：只看第一層，<名>/ 或 <名>.md 就是節點介面<名>的定義（連結照跟；兩個都在時取夾）；README、map、other不是節點介面的名字。
        $AOS_HOME/iface/ 不在也跳過。
        找到之後怎麼用，由找的那支程式自己寫（例如aos-mount只當名單）。
