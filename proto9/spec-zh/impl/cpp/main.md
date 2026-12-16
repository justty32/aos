這份是實作規範 C++ 部分的主線：專案的擺法、標頭與原始檔、建置、錯誤、誰擁有、行程、寫法、檢查。

# cpp：主線

← [cpp](readme.md)

入口、模組與各語言共通的規矩見 aos規範/impl；返回碼見 aos規範/base/req。下面的「專案」是建出一個程式庫或一支程式的一個夾。

## 擺法

### 一個專案一個夾

```
<名>/
├── README.md
├── include/aos/<名>.hpp      別的專案可以 include 的；沒有要給別人用的就沒有這夾
└── src/
    ├── main.cpp              入口：把各塊接起來，自己不做事
    ├── <塊>.hpp              一塊宣告的東西
    └── <塊>.cpp              它定義的東西
```

一塊就是 C++ 裡的模組：同名的一個 `.hpp` 與一個 `.cpp`，做一件事。300 行的上限每個檔各自算。

### 別的專案只看得到 include/

一個專案 include 另一個專案 `include/aos/…` 的標頭、連結它的程式庫。不 include 另一個專案 `src/` 裡的檔。

### 一個專案一個 namespace

專案裡的東西都在 `aos::<名>`。只給一個 `.cpp` 用的小工具函式，放在那個檔的匿名 namespace。

## 標頭與原始檔

### 標頭宣告，原始檔定義

標頭放宣告與型別，加上非放標頭不可的：模板、`inline` 與 `constexpr` 函式。其他函式的本體放 `.cpp`。標頭第一行是 `#pragma once`，檔案層級不寫 `using namespace`。

### 標頭用到什麼就 include 什麼

每個標頭單獨編得過：用到的標頭都 include，沒用到的不 include。要保持這一點，`.cpp` 第一個 include 自己的標頭。只需要指標或參考的地方，宣告型別就好（`class Table;`），不 include 它的標頭。

## 建置

### C++20，一份 Makefile

程式碼是 C++20（`-std=c++20`）。最上層一份 Makefile 建全部專案，不需要別的建置工具。第三方程式庫是收進 repo、放在 `third_party/` 的單一檔，並照 aos規範/impl 的「先用標準庫」。

### 警告要修掉

用 `-Wall -Wextra` 建。警告要修掉，不是關掉。真的修不了時，關掉它的那一行要有註解說為什麼。

### 建出來的東西不放進原始碼

目的檔與程式放進 `build/` 夾，這夾不交進 git。

## 錯誤

### 一種錯誤型別，在 main 接

料得到的失敗用同一種帶著說明的型別丟出來，例如 `Error{code, message}`。`main` 接住，印出說明，回返回碼。`main` 也接 `std::exception` 與 `...`，不讓任何東西以 abort 離開程式。

- `main` 以下不叫 `exit()`：解構子不會跑。
- 不從解構子丟例外，不讓例外穿過 C 介面，也不從 signal handler 丟。

### 每個系統呼叫都檢查

每個系統呼叫的結果都檢查（`open`、`read`、`write`、`fork`、`rename`）。說明要寫是哪個呼叫、哪個路徑，與 `strerror(errno)`。因為 `EINTR` 失敗的呼叫再叫一次。`read` 或 `write` 搬的位元組比要求的少時，接著做完，不當成已經做完。

## 誰擁有

### 先用值

東西用值拿著：當區域變數、當成員、放在 `std::vector` 與 `std::string` 裡。回傳也用值。程式碼裡沒有 `new`，也沒有 `delete`。

### 型別說出誰擁有

| 型別 | 它說的是 |
|---|---|
| `T`、`std::unique_ptr<T>` | 擁有；跟著擁有者一起消失 |
| `T&`、`const T&`、`T*`、`std::string_view`、`std::span<T>` | 借用；不能活得比擁有者久 |
| `std::shared_ptr<T>` | 好幾個擁有者，壽命互不相干；註解寫為什麼 |

拿到 `std::string_view` 或 `std::span` 的那次呼叫回去之後，不再留著它。

### 資源由解構子釋放

檔案描述符、鎖、子行程、暫存檔：各由一個小類別拿著，在解構子裡釋放；這個類別可以搬移、不能複製。程式碼的任何一條路都不用記得叫 `close`。

## 行程

### fork 到 exec 之間

`fork` 之後、`execve` 之前，只叫 async-signal-safe 的函式：不配置記憶體，不 `setenv`，不組字串。argv、envp 與路徑在 `fork` 之前準備好。

## 寫法

### 平實的程式碼

好懂先於巧妙，巧妙先於快。用普通函式、普通 struct、`if` 與 `for`；一個函式做一件事。不用模板技巧、藏住流程的巨集、超過一層的繼承。每個 `if` 都加 `{}`。

### C++ 的名字

型別是 `CapWords`。函式、變數、檔名是 `snake_case`。成員變數以 `_` 結尾。非用不可的巨集是 `AOS_UPPER_CASE`。

### 用型別把話說清楚

- 不會變的都加 `const`。
- 只收一個參數的建構子加 `explicit`。
- 覆寫的函式都加 `override`。
- 用 `enum class`，不用單純的 `enum`；用 `nullptr`，不用 `0`。

## 檢查

### 建置沒有警告，再跑

建置沒有警告。改到記憶體或行程的程式碼之後，再用 `-fsanitize=address,undefined` 建一次，跑同樣的呼叫。然後照 aos規範/impl 的「交出去之前先跑過」。
