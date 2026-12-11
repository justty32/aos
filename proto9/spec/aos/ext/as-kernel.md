這份是 aos 的 as-kernel 的現在全文：X 這一級多帶一個 kernel 領域（X ext add kernel），帶了的 agent 也是一個 kernel，它起的子 agent 掛在它自己底下；不算 agent 的擴充；UA 哪條到這裡哪條看 [../map/agent.md](../map/agent.md)。

aos as-kernel 0.2.1（X這一級多帶的平級領域kernel；需要 請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.1.0、agent・執行中的本體 ≥ 0.3.0、kernel ≥ 0.2.0、proc ≥ 0.2.0；在agent・執行中的本體第21、53條的停與再起順序裡各加一步（第2條）；第27條那句講的是沒帶kernel領域的agent，不換）：
    1.帶法：kernel是X這一級的平級領域（擴充通用規範第1條），不是agent的擴充。原始碼夾的最上層meta列了kernel（擴充通用規範第5條）就一開始帶；跑著時 X ext add kernel 當場帶上（擴充通用規範第3條），不重起。
      帶了kernel的agent，執行中的本體也合kernel規範，收請求的路徑跟kernel一樣：X（字以kernel開頭）、X/kernel（字去掉kernel）、X/kernel/<子指令>（只有kernel那八個子指令：exec、kill、add、rm、ls、start、sleep、wake）。
        它起的子agent（或任何proc）掛在 X/kernel/procs/<proc id>（也就是 $AOS_AGENT_SELF/kernel/procs/<proc id>）。
        它起的proc拿到的 AOS_KERNEL（kernel 第4條）就是它自己的根基。
      agent停時，它起的一起停（就是kernel 第24條的「kernel停時」：還在跑的收掉、記sleeping，agent再起時叫醒）。
    2.停與再起的順序（agent・執行中的本體第21、53條）多一步：
        agent停時（ctl stop、被kernel kill、被sleep）先停timer，再照第1條停它起的proc；整個停照proc 第5條、kernel 第3條（最多5秒）。
        再起時（agent・執行中的本體第26條）的順序：能收話、叫醒它起的proc（第1條）、發started（agent・執行中的本體第21條）、開timer。所以started在它起的proc叫醒之後才發。
