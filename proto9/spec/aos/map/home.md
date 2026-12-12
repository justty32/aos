這份是 [home.md](../home.md) 的出處：每一條（以現行條號為鍵）出自 UA 哪版哪條、之後照哪段改、檔頭的需要、還開著的拿不準。
← [home.md](../home.md)｜[map/](README.md)

## 現行版本

版號與「需要」只寫在 [home.md](../home.md) 檔頭，這裡不抄。

## 每條的出處

UA＝[proto9/user-advice/20261207-aos呼叫格式.md](../../../user-advice/20261207-aos呼叫格式.md) 條文區（安裝佈局在第 757～773 行）。

| 條 | 來自 UA 哪版哪條 | 之後照哪段改、備註 |
|---|---|---|
| 檔頭 | v0.1.0 版頭（照sudo apt裝完的樣子；不是呼叫格式上的規範）；v0.1.1 版頭（同v0.1.0，加上以下；不是呼叫格式上的規範） | 原字照留；v0.1.1 的「同v0.1.0，加上以下」是接話的字，拿掉。之後照第 386 段（有一個 `aos` 指令）、第 389 段（呼叫那套改名、aoscall 拿掉）、第 394 段①甲（請求規範），「不是呼叫格式上的規範」改成「不是基礎操作或請求上的規範」：「呼叫格式」這個名字拆成基礎操作與請求規範，措辭跟著改、意思沒變（線 p9-root-1211 設計 2.6 home、3.8） |
| 第1條 | v0.1.1 第1條 AOS_HOME要在env裡 | |
| 第2條 | v0.1.0 $AOS_HOME/bin/ | 例子只剩 iface-check：使用者第 342 段③甲（只留 iface-check，iface-ls、iface-test、schema-check 送 archive、規範拿掉那三個名字），照線 p9-iface-redo-1210 第三筆 `4d8656f1e`（`install` 只裝 iface-check）。例子加 aos：第 386 段；`aos` 裝在 `$AOS_HOME/bin/aos`（線 p9-root-1211 設計 2.6 home、3.8） |
| 第3條 | v0.1.0 $AOS_HOME/lib/ | 第二行（lib/<名>/）是使用者第 250 段（洞 160、162） |
| 第4條 | v0.1.0 $AOS_HOME/src/ | 例子照 v0.1.1 第3條改（拿掉 src/kernel） |
| 第5條 | v0.1.0 $AOS_HOME/tool/ | |
| 第6條 | v0.1.0 $AOS_HOME/iface/ | 例子跟著第 342 段③甲：`iface/tool` 靠的程式庫照③甲進了 archive，`iface/tool` 一起搬到 `proto9/archive/iface/`（`4d8656f1e`）；例子換成還在的 `iface/tooldef`、`iface/tools` |
| 第7條 | v0.1.0 $AOS_HOME/doc/ | |
| 第8條 | v0.1.1 第2條 bin/ 只放人會打的指令 | |
| 第9條 | v0.1.1 第3條 kernel是指令，放bin/ | 最後一句不搬，意思改進第4條 |
| 第10條 | v0.1.0 proto8的packs這個名字退場 | |
| 第11條 | v0.1.0 執行中的東西不放$AOS_HOME | |
| 第12條 | v0.1.1 第4條 aos的程式不往裡寫 | |
| 第13條 | v0.1.1 第5條 金鑰與每台機器自己的設定 | |
| 第14條（「安裝」節） | — | 使用者第 250 段（洞 160） |

### 檔頭的需要

- 列了誰、因為哪一條（兩個都拿不準、偏列）：
  - tooldef：第5條「$AOS_HOME/tool/：出廠的工具包，一包一個夾：tool/<包>/<工具>/（每支合tooldef介面）」。
  - kernel：第9條「src/放能被kernel exec起的原始碼夾」；第1條「kernel exec照env往下傳」。
- 沒列的引用：沒有別的。第2、6條提到的 iface-check、iface/tooldef、iface/tools 是指令名、夾名的例子。
- 拿不準：這份自己寫「不是呼叫格式上的規範」（0.3.2 起寫成「不是基礎操作或請求上的規範」），講的是裝完的佈局；第5、9條是「放什麼」的要求，要照 tooldef、kernel 才判得出一個東西該不該放進那個夾，所以照「偏列」列了。把這兩條當成說明、照舊不列，也說得通。

## 還開著的

### 拿不準的

1. **proto9/home 沒動**：UA 結論區記著 `proto9/home` 退場只是決定、還沒動手；這次只寫規範檔，不碰那個夾。

## 歷史

以前以 UA 版號為軸的對照表與「新檔每一條的來處（倒查用）」搬到 [history/home.md](history/home.md)。
