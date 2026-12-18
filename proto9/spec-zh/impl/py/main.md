這份是實作規範 Python 部分的主線：入口與模組、import、錯誤、行程與檔案、寫法、檢查。

# py：主線

← [py](readme.md)

入口、模組與各語言共通的規矩見 aos規範/impl；返回碼、請求見 aos規範/base/req。

## 入口與模組

### 入口沒有副檔名，模組是 .py

入口是可執行的檔，檔名就是指令名，不加 `.py`（指令開頭的 `aos-` 可以不寫：`aos-kernel` 的入口叫 `kernel`），第一行是 `#!/usr/bin/env python3`（`kernel`、`eca-usage`）。模組是 `<名>.py`：小寫英文字母與數字，不用 `-`，才 import 得進來。同一家的模組用同一個前綴：`kernlib.py`、`kernreg.py`、`kernenv.py`。

### 入口照自己的真實路徑找模組

`$AOS_HOME/bin/` 裡的指令可以是連到 `lib/` 裡那支程式的連結（見 aos規範/base/home 的「bin/ 只放指令」）。所以入口把自己真正所在的夾加進搜尋路徑，不靠 cwd，也不靠 `PYTHONPATH`。

```python
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
```

模組分在 `lib/` 的好幾個夾時，入口從自己真正所在的夾往上找，找到底下有 `base/aospath.py` 的那一夾，把那個 `base/` 加進搜尋路徑，再 `import aospath`：它是唯一知道每個夾在哪的模組，由它把其餘的夾加進路徑。

### 入口的樣子

```python
def main(argv):
    ...
    return 0          # the exit code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
```

`main` 回返回碼。`main` 以下的程式碼都不叫 `sys.exit`。

### import 模組不做任何事

import 一個模組只定義名字，不讀 argv、不開檔、不起執行緒、不印東西。這樣任何一個模組都能單獨 import 進來檢查。

### 一家模組可以做成套件

一家模組可以做成套件 `lib/<名>/`，裡面有 `__init__.py`；入口留在套件外面。例：`proto9/tool/speccheck` 有入口 `speccheck` 與套件 `lib/aosspeccheck/`。

## import

### 用機器上裝好的 python3 就能跑

程式用機器上的 `python3` 就能跑：不用虛擬環境，不用 `pip install`。第三方模組照 aos規範/impl 的「先用標準庫」。

### 寫清楚名字從哪來

寫 `import kernreg` 或 `from aoswire import argv_line`。不寫 `from m import *`：讀的人看不出名字從哪來，`m` 新增一個名字還可能蓋掉別的名字而沒人發現。例外是只負責把名字轉出去、讓別人用一個名字拿到的模組，例如 `aoslib.py`。

## 錯誤

### 料得到的失敗有兩種報法

一個模組用下面其中一種，並在 docstring 寫是哪一種：

- 用回傳值：成功回 `(值, '')`，失敗回 `(None, why)`，`why` 是英文說明。適合叫的人馬上就要回話的檢查。例：`kernenv.parse`。
- 丟模組自己的例外類別：失敗要穿過好幾層呼叫時用。例：`kernreg.Unreadable`。

入口，或回請求的那段程式碼，把這兩種都轉成說明與返回碼。

### 只接你料到的類別

接 `OSError`、`json.JSONDecodeError`，或你自己的類別。不寫沒有類別的 `except:`，也不寫接了就繼續跑的 `except Exception:`：那會讓 bug 看起來像料得到的失敗。bug 要一路傳到最上面，在 log 裡留下 trace。

### 回請求的程式碼不退出

回請求的程式碼不叫 `sys.exit`，也不讓程式庫替它退出。例：`argparse` 遇到參數寫錯會退出；`aosargs.py` 的類別 `AP` 改成丟 `UsageError`，由叫的人轉成回覆。

## 行程與檔案

### 用 argv 清單跑程式

跑別的程式用清單：`subprocess.run([prog, arg])`。不拼 shell 字串，不傳 `shell=True`。每次都看返回碼。對方可能永遠不回時，給 `timeout`。

### 文字是 UTF-8，而且寫出來

開文字檔寫 `encoding='utf-8'`。從 sock 或 pipe 來的資料維持 `bytes`，直到它的格式說它是文字。

### 用 os.replace 換檔

aos規範/impl 的「換掉整個檔，不在原地改寫」在 Python 就是 `os.replace(tmp, path)`，`tmp` 跟 `path` 在同一個夾。

## 寫法

### 名字照 PEP 8

函式與變數是 `snake_case`，類別是 `CapWords`，常數是 `UPPER_CASE`。`_` 開頭的名字只給模組自己用。

### docstring 寫清楚約定

給別的模組叫的函式要有 docstring：收什麼、回什麼、失敗長什麼樣。例：`-> (dict name -> value, '') or (None, why in English)`。

### 常數要有名字

有意思的數字或字串，在模組最上面給它一個名字，註解寫單位或原因：

```python
WAIT = 15.0         # seconds to wait for the panel after Enter
```

## 檢查

### 先編譯，再跑

你改過的每個檔都跑 `python3 -m py_compile <檔>`：沒跑到的那些路徑裡的語法錯，它抓得到。然後照 aos規範/impl 的「交出去之前先跑過」。
