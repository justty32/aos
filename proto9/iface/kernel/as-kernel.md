這份是 aos 的 as-kernel 的現在全文：X 這一級多帶一個 kernel 領域（X ext add kernel 帶上、X ext rm kernel 拿掉），帶了的 agent 也是一個 kernel，它起的子 agent 掛在它自己底下；不算 agent 的擴充；UA 哪條到這裡哪條看 [../map/agent.md](../agent/map/README.md)。

aos as-kernel 0.3.1（X這一級多帶的平級領域kernel；需要 請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.10.0、agent・執行中的本體 ≥ 0.3.0、kernel ≥ 0.11.0、proc ≥ 0.2.0；在agent・執行中的本體第21、53條的停與再起順序裡各加一步（第2條）；第27條那句講的是沒帶kernel領域的agent，不換）：
    1.帶法：kernel是X這一級的平級領域（擴充通用規範第1條），不是agent的擴充。原始碼夾的最上層meta列了kernel（擴充通用規範第5條）就一開始帶；跑著時 X ext add kernel 當場帶上（擴充通用規範第3條），不重起。
      帶了kernel的agent，執行中的本體也合kernel規範，收請求的路徑跟kernel一樣：X（字以kernel開頭）、X/kernel（字去掉kernel）、X/kernel/<子指令>（只有kernel那八個子指令：exec、kill、add、rm、ls、start、sleep、wake）。
        它起的子agent（或任何proc）掛在 X/kernel/procs/<proc id>（也就是 $AOS_AGENT_SELF/kernel/procs/<proc id>）。
        它起的proc拿到的 AOS_KERNEL（kernel 第4條）就是它自己的根基。
      agent停時，它起的一起停（就是kernel 第24條的「kernel停時」：還在跑的收掉、記sleeping，agent再起時叫醒）。
      關掉時（它的名單存檔關掉，kernel 第39條，X/kernel/conf.json 寫 {"registry": "off"}）：agent再起後不認得它以前起的proc，一隻也不叫醒；它們的本體夾照留在 X/kernel/procs/ 底下。
    2.停與再起的順序（agent・執行中的本體第21、53條）多一步：
        agent停時（ctl stop、被kernel kill、被sleep）先停timer，再照第1條停它起的proc；整個停照proc 第5條、kernel 第3條（最多5秒）。
        再起時（agent・執行中的本體第26條）的順序：能收話、叫醒它起的proc（第1條）、發started（agent・執行中的本體第21條）、開timer。所以started在它起的proc叫醒之後才發。
    3.拿掉：跑著時 X ext rm kernel 當場拿掉（擴充通用規範第4條），不重起，agent照跑。
        做的就是kernel 第24條的「kernel停時」：不再收kernel的請求（第1條那三種路徑）；它起的、還在跑的proc一起收掉、記sleeping（收法照kernel 第3條，所以rm最多要等5秒多）。
        X/kernel/（名單與每隻proc的本體）留著不刪；add進來的proc不受影響。
        之後它叫工具，拿到的 AOS_KERNEL 回到管它的那個kernel（它起來時拿到的，kernel 第4條），沒有就不給。
        再 X ext add kernel 帶回來，就是kernel 第24條的「kernel再起」：名單照舊，記sleeping的自動叫醒，stopped的照舊停著。
        拿掉之後停了再起：沒帶kernel，X/kernel/ 照樣留著，裡面的不叫醒；哪一次再帶上kernel才叫醒。
        關掉時（kernel 第39條）：同一次跑著時 rm 再 add 回來，名單在記憶體裡照舊，記sleeping的照樣叫醒；拿掉之後agent停了再起，再帶上kernel時名單是空的，以前的一隻也不叫醒。
