這份記 12-18 晚談的：宣告（.decl）與實作對不上時，C、C++、Go 各怎麼處理，放到 aos 上可以參考什麼；他說「先記下來，我等等統一思考」，都沒裁。

# decl-version-1218 宣告與實作對不上

← [12-18](README.md)｜前情：[call-abi-1218](call-abi-1218/README.md)（`.decl`）、[old-ideas-1217 04](../17/old-ideas-1217/04-他挑的與他說的.md)（視角、信任）

## 起點（他的話）

- 誠信不用多討論：「我們平常使用別人的C庫，就是看別人給的include。要是別人給的include/*.h有問題，那我們當然就不敢用。」給出有問題的 .h 不多見，C 綁定這種寫法、這樣做也沒好處。
- 常見的是：「lib/*.a的版本和include的版本對不上，不管是平臺差異還是更新沒完全。想想看這些情況的處理方式」。
- 接著：「假如是C++的.h的話？因爲他那邊有virtual class等class宣告，用於表示這個物件的身份。還有golang的interface那種。」
- 對照：12-18 晚他說 `.decl` 像 C 函數宣告（exec、req 最基礎）；宣稱符合哪些介面像 C++ 繼承 virtual class。

## C：.h 與 .a 對不上

| 招 | 做法 | aos 對應 |
|---|---|---|
| 1 連結時擋 | 宣告有、實作沒有 → undefined symbol；C++ 把型別編進符號名 | 叫到不認得的字回明確錯誤（現在是否每個 root 都做到，沒查） |
| 2 執行時握手 | zlib 的 `deflateInit` 偷傳 `ZLIB_VERSION`、`sizeof(z_stream)`；`cbSize` | 港口連線兩台互報版本，對不上不擋、說清楚 |
| 3 大版本號 | `libfoo.so.1`／`.so.2`；glibc 每個符號帶版本 | 有人用舊版又要不相容改動時再說 |
| 4 一起出貨 | `libfoo-dev` 綁同版 `libfoo1`；pkg-config `.pc` | 安裝記下 commit |
| 5 不信、去探 | autoconf `check_function_exists`、`#ifdef HAVE_X` | 已有：不確定就 `aos help`、`ext ls` 問活的 root |
| 6 比對工具 | abi-compliance-checker、libabigail | 已有 `aos decl --check`；裝完自動跑一次 |

窗口建議便宜先做的：4＋6（併進 install-sync）、2、1。今晚的 llm-setup 沒進安裝，就是「更新沒完全」那一種。

## C++：class 宣告當身份

- **身份是自己宣稱的（nominal）**：`class Foo : public IRenderer`。編譯器只查形狀：純虛函數沒實作就不能實例化；不查意思。執行時 `dynamic_cast` 問「你是不是 IRenderer」，答的是物件自己的型別資訊。
- **對不上的樣子**：脆弱基底類。vtable 的排法跟著 .h 裡虛函數的順序，基底類中間加一個虛函數，照舊 .h 編的子類全部錯位。libstdc++ 的雙 ABI（`std::string` 舊新兩種排法，用 `__cxx11` 標籤區分）是同名兩版並存。
- **COM 的解法**：介面一發布就不再改；要加功能就開新介面 `IFoo2`。執行時用 `QueryInterface(IID)` 問「你支不支援這個介面」，每個介面有自己的唯一 ID。Qt 用 d-pointer 把會變的藏到後面，讓 .h 的形狀不動。

## Go：interface 是看的人定的

- **身份是別人看出來的（structural）**：型別不宣告自己實作了什麼，方法齊了就算。介面通常定義在**用的那一方**（「accept interfaces, return structs」），同一個型別在不同使用者眼中是不同的介面——這就是視角。
- **想表明意圖**時，實作方寫 `var _ io.Reader = (*T)(nil)`：一句編譯期的自我宣稱，被編譯器驗過。
- **風險**：形狀對、意思不對（剛好也有 `Read` 方法）。Go 靠介面小（`io.Reader` 一個方法）壓低，另外附**一致性測試**：`testing/fstest.TestFS`、`io/iotest` 拿去跑任何宣稱是 fs.FS 的東西。

## 放到 aos 上（窗口的想法，沒裁）

1. **自己宣稱（C++ 那層）**：`.decl` 列出宣稱符合的介面，帶介面版本（例如 `agent@N`）。
2. **形狀檢查（編譯器那層）**：`aos decl --check` 順著宣稱查該介面要求的字都在；只查形狀，不查意思。
3. **發布就不改（COM）**：一個介面版本發布後不改，要改就出新版本；問「你支不支援 X@N」就是 `ext ls`／`aos help` 的延伸。
4. **別人看出來的（Go 那層）**：看的那方在自己的 `other_decl/` 記「我驗過它符合 X@N」，帶時間與對方的安裝版本。這就是 old-ideas 的他觀宣告與信任。
5. **一致性測試**：每個介面附一份測試，誰宣稱符合就能拿去跑；跑的結果就是第 4 點記的東西。他 12-17 的關鍵字「確定性的測算就是多跑幾次，記錄幾次符合要求」就是這個動作；old-ideas 04 攤的「他觀是貴的測量的快取、會過期、要不要帶什麼時候看的」也在這裡落地。

自己宣稱是便宜的提示，形狀檢查擋掉明顯的錯，一致性測試加他觀記錄才是信任的依據；三層並存、各自可省。

## .decl 同時擔 exec／req／interface（他 12-18 晚）

他說：「我會覺的.decl可以同時承擔exec/req/interface的職責」。窗口的想法（沒裁）：

- 現況已經一半在：夾形式裡每個領域一份 `a.json`，帶 `from`、`version`、`spec`，讀起來就像「我帶著 a 這個領域、照 aos-spec/a、版本多少」；差在 `spec` 現在只是「規範在哪」，不是「我宣稱符合」。
- 介面本身也寫成一份 `.decl` 格式的檔（只有 calls、沒人實作，像純虛 class 的 .h），放在規範或安裝的 iface 裡、每版發布後不改。
- 宣稱＝在自己的宣告寫一個鍵（例如 `"implements": ["aos-spec/agent@3"]`），可以順著它把介面的 calls 繼承進來，自己只寫多的或改的。
- `aos decl --check` 查：宣稱的介面要求的鍵，自己都有、也真叫得到（形狀）。
- 要分清兩個版本：實作自己的 `version`（.a 的版）與宣稱的介面版（.h 的版），兩個都在 `.decl` 裡，對不上就看得出來。
- 要補一條：兩個介面給了同一個鍵、內容一樣，不算衝突（現在的規則是兩份宣告同鍵就算沒宣告）。
- 同一個格式三種用：自己的宣告（`.decl`）、介面的定義（iface 裡）、看的人的記錄（`other_decl/`）。寫的人與放的地方不同，格式一份。
