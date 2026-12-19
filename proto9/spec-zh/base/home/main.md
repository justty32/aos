這份是安裝佈局的主線：`$AOS_HOME` 裡各夾放什麼、什麼不放進去、怎麼安裝、指進來的路徑算介面、照名字找節點介面的定義。

# home：主線

← [home](readme.md)

`AOS_HOME` 這個環境變數見 aos規範/base 的「AOS_HOME」；介面見 aos規範/base 的「介面」。

## 各夾放什麼

### bin/

`$AOS_HOME/bin/`：人會打的指令。裡面的名字是 `aos`，或以 `aos-` 開頭。

### bin/ 只放指令

`$AOS_HOME/bin/` 只放人會打的指令，可以是符號連結，例如指到 `lib/` 裡的程式。程式本身與程式庫放 `lib/`。

### kernel 是指令

kernel 是指令，放 `bin/`，叫 `aos-kernel`。`src/` 放能被 kernel exec 起的原始碼夾。

### lib/

`$AOS_HOME/lib/`：程式庫。

### src/

`$AOS_HOME/src/`：出廠的原始碼（定義）。

### tool/

`$AOS_HOME/tool/`：出廠的工具包，一包一個夾：`tool/<包>/<工具>/`。每支合 tooldef 介面。

### 工具包叫 tool

出廠的工具包就叫 tool，不用別的名字。

### iface/

`$AOS_HOME/iface/`：aos 的規範，原樣裝進來：英文正本整棵樹，夾與檔名都一樣。

- 節點介面的定義就是它那份規範的夾，在樹裡哪一層都算。例：eca 是 `iface/agent/eca/`，kernel 是 `iface/proc/kernel/`。
- 裝的時候不搬位置、不改名字。

### 照名字找節點介面的定義

要照名字找節點介面 `<名>` 的定義時，先依序找 `AOS_IFACE_DEFS` 列的夾，再找 `$AOS_HOME/iface/`（見「iface/」）。先找到的算數。

每一處都是整棵樹找，不只看第一層：名字是 `<名>` 的那個夾就是定義。例：`eca` 找到 `agent/eca/`。

同一棵樹裡有好幾個夾叫這個名字時，不替人挑：找不成，叫的人改寫從樹最上面算起的路徑。例：`kernel` 有 `proc/kernel/`、`llm/kernel/`、`agent/eca/kernel/` 三個，要寫 `proc/kernel`。

### doc/

`$AOS_HOME/doc/`：文件。

## 不放進去的

### 執行中的東西不放

執行中的東西（跑著的東西的本體、log）不放 `$AOS_HOME`，放別處，例如 `~/aos/run/`。

### 程式不往裡寫

`$AOS_HOME` 裡全是裝進去的東西，aos 的程式不往裡寫。整棵可以整個換掉、整個刪掉。

### 金鑰與機器的設定不放

金鑰與每台機器自己的設定也不放 `$AOS_HOME`。

## 安裝與換版

### 安裝

安裝時目的夾不是空的就拒絕，什麼都不動。要換新的，整棵刪掉再裝（見「程式不往裡寫」）。

### 指進來的路徑算介面

跑起來的樹會記著指進 `$AOS_HOME` 的絕對路徑：`bin/<指令>`、`src/<名>`、`tool/<包>/<工具>`、`lib/` 裡被連到的檔。

這些路徑算介面：

- 改名或拿掉，用到它的樹就得重做。
- 路徑不變，換版後樹原樣接得回來。
