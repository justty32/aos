這份是 aos agent 的擴充 as-kernel 的現在全文：帶了它的 agent 也是一個 kernel，它起的子 agent 掛在它自己底下；從 agent・執行中的本體第27條整條搬出來的（名字 as-kernel、eca agent 先不帶它，兩樣都是暫定），UA 哪條到這裡哪條看 [../map/agent.md](../map/agent.md)。

aos agent 擴充 as-kernel 0.1.0（需要 agent・執行中的本體 ≥ 0.3.0、kernel ≥ 0.2.0、proc ≥ 0.2.0；在agent・執行中的本體第21、53條的停與再起順序裡各加一步（第2條）；第27條那句講的是沒帶這個擴充的agent，不換）：
    1.執行中的本體也合kernel規範：X kernel <子指令>、X/kernel <子指令>、X/kernel/<子指令> 三種切法都叫得到。
        它起的子agent（或任何proc）掛在 X/kernel/procs/<proc id>（也就是 $AOS_AGENT_SELF/kernel/procs/<proc id>）。
        它起的proc拿到的 AOS_KERNEL（kernel 第4條）就是它自己的根基。
      agent停時，它起的一起停（就是kernel 第24條的「kernel停時」：還在跑的收掉、記sleeping，agent再起時叫醒）。
    2.停與再起的順序（agent・執行中的本體第21、53條）多一步：
        agent停時（ctl stop、被kernel kill、被sleep）先停timer，再照第1條停它起的proc；整個停照proc 第5條、kernel 第3條（最多5秒）。
        再起時（agent・執行中的本體第26條）的順序：能收話、叫醒它起的proc（第1條）、發started（agent・執行中的本體第21條）、開timer。所以started在它起的proc叫醒之後才發。
