這份是 aos 安裝佈局（$AOS_HOME）現在的全文。

aos安裝佈局（$AOS_HOME）0.3.0（需要 kernel ≥ 0.2.0、tooldef ≥ 0.2.0；照sudo apt裝完的樣子；不是呼叫格式上的規範）：

## env

    1.AOS_HOME要在env裡（絕對路徑，不能有空白），程式不猜。kernel exec照env往下傳，它起的每一隻都拿得到。

## 各夾放什麼

    2.$AOS_HOME/bin/：人會打的指令，包括 schema-check、iface-check、iface-ls、iface-test 這類檢查器。
    3.$AOS_HOME/lib/：程式庫。
        工具、介面檔要用的程式庫放 $AOS_HOME/lib/<名>/；怎麼找是實作。
    4.$AOS_HOME/src/：出廠的原始碼（定義），例如 src/agent。
    5.$AOS_HOME/tool/：出廠的工具包，一包一個夾：tool/<包>/<工具>/（每支合tooldef介面）。
    6.$AOS_HOME/iface/：介面定義（例如 iface/tool、iface/tools）。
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
