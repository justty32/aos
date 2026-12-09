aos proc 第1～8條（ctl stop、state、src；ctl pause、ctl resume 與 cwd（proto8的三對裡，pause／resume、stop歸proc））。
← [入口 proc.md](../proc.md)｜下一份 [02-log與歸proc](02-log與歸proc.md)

## ctl stop、state、src

    1.ctl stop：讓自身停止。返回碼0表示成功。
    2.state：X/state是一個可讀檔案，直接讀取，內容即爲目前的狀態。照基礎通用規範・呼叫第4條，X state 呼叫也就是印出它。
      第一行是 running、stopping 其中一個（開始停之後是stopping）；後面怎麼寫不管。
      status視同state，兩個名字是同一個東西，用哪個都可以。
      X本身爲檔案時沒有X/state可讀，改用 X state 呼叫，stdout即爲狀態。
      proc結束了（停完、被收掉）就拿掉自己的X/state，不留一個寫著stopping的舊檔；所以對結束了的proc叫 X state 叫不到（返回碼非0）。
        來不及拿的（例如被SIGKILL收掉），由起它的kernel收拾（kernel 第30條）；沒有人起它的（最上層的kernel），留下的照舊留著。
    3.src：stdout的最後一行爲啓動此proc所用的原始碼或原始定義位置。不限於unix路徑，也可爲空值。此項爲可選，未實現即代表沒有原始碼。
    4.X本身叫得動的proc（有.sock、.exec，或.in/.out），自己也要收 state（status）與 log 兩個呼叫：X state 的stdout就是 X/state 的內容，X log 的照第16條。
        沒有X/log（第9條：不提供）時，X log 返回碼非0，stdout用英文說明。
        基礎通用規範・呼叫第4條叫不動的可讀檔最後才算：X本身叫得動，X state 就交給X，走不到「印出X/state」；第2條的「照基礎通用規範・呼叫第4條，X state 呼叫也就是印出它」，對這種proc要靠這條才成立。
    5.ctl stop（或被kernel kill讓它自己停時，kernel 第3條）：停之前先回完手上的呼叫，每個都送完收尾（基礎通用規範・呼叫第6條），不讓發起端拿到沒收尾的125。
        還在等、一時答不了的呼叫（例如agent的listen），照各領域的說法馬上回一個結果再停（例如agent回 agent stopped、返回碼1，見agent・執行中的本體第43條）。
        開始停之後不收新的呼叫；各領域的規範另有說的照它（例如llm kernel 第4條）。回完要多久是實作；kernel kill最多給5秒。
    6.不認得的呼叫（含不帶argv，與自己沒做的可選項）：返回碼非0，stdout用英文說明，不做任何事。
        所以別人可以對已知是proc的X，叫別的領域的唯讀呼叫（例如 X agent status、X kernel ls）問它是不是那個領域的：不是的，照這條不做事。

## ctl pause、ctl resume 與 cwd（proto8的三對裡，pause／resume、stop歸proc）

    7.ctl pause、ctl resume（可選）：pause＝做完手上這一步就停住，行程還在；resume＝從停住的地方接著做。返回碼0表示成功。
        跟第1條的ctl stop（讓自身停止）不同。把停掉的再起來歸kernel（kernel 第22條的start；sleep／wake也歸kernel）。
        agent規範的 X agent ctl pause／resume 照舊，跟這兩個各管各的。
    8.cwd（可選）：stdout爲它目前的cwd（絕對路徑）。
      cwd set <絕對路徑>：換掉；之後它自己執行的東西在新的cwd底下跑。只收絕對路徑（照kernel 第9條認）；不存在或不是資料夾，返回碼非0，stdout用英文說明。
        起來時的cwd照kernel 第5條（exec --cwd，沒給是本體夾）；各領域規範可以再定。
