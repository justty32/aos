這份是 argon 對 12-18 幾場深聊的獨立思考，只攤出結構、邊緣狀況與選項給使用者判斷，不做裁決。

# think-1219：argon 的想法

結論先講：12-18 四場深聊都在摸同一件事——把「物件的形狀與視角」從「Unix 怎麼跑它」抽開，讓 `.decl` 成為介面與呼叫慣例的骨架，進階能力改成自願遵守的介面，規範退回只講語意與不變量。

## 一、我看到他在摸的方向

- **基底是可替換的外殼。**`why-unix-plan9` 說選 Unix 加 Plan 9 是求快。最底只留極少原語，把 `req` 與未來慣例用 `.decl` 疊上去，以後換基底只動底層，上層介面多半能留。
- **視角與信任要有機器讀得懂的落腳處。**在 `proc-river` 裡，一直跑的 proc 像大河，切視窗、算狀態差、反覆測試量穩定度，本質都是介面。把 `.decl`（自稱形狀）、一致性測試（實測行為）與他觀記錄（快取）接成一條線，蒸餾成程式才有依據。
- **核心保持薄，能力靠介面選配。**`portable`、`updatable` 與觀測視角都不硬塞核心：要被搬或升級就自己宣稱並遵守，不守照樣能跑。

## 二、.decl 的具體樣子與規範怎麼縮

現行 `decl: 1` 只有 `calls`、鍵只認 `exec`/`req`。要同時扛標頭檔、介面與慣例分層，頂層補到四段即可：`implements`、`consts`、`types`、`calls`。不用另開 `vars`，檔案讀寫直接寫 `read <路徑>`、`write <路徑>`；只給 `read` 就是唯讀，加 `"volatile": true` 表示活狀態不可快取。

以 `proto9/spec/agent/timer/` 為例，介面檔 `iface/agent-timer@1.decl` 可寫成：

```json
{
  "decl": 2, "kind": "iface", "id": "aos-spec/agent/timer@1",
  "consts": {"TIMEOUT": 60},
  "types": {"Duration": {"type": "string"}, "Missed": {"enum": ["once", "skip"]}},
  "calls": {
    "req agent timer add": {
      "args": [
        {"name": "timeout", "flag": "-t", "type": "integer", "default": {"$const": "TIMEOUT"}},
        {"name": "missed", "flag": "--missed", "type": {"$ref": "#/types/Missed"}, "default": "once"},
        {"name": "every", "flag": "--every", "type": {"$ref": "#/types/Duration"}},
        {"name": "target", "dashdash": true, "required": true, "many": true}
      ],
      "stdin": {"type": "bytes"}, "stdout": {"type": "text", "last": "timer name"}
    },
    "req agent timer rm": {"args": [{"name": "name", "required": true}]},
    "req agent timer ls": {"args": [{"name": "json", "flag": "-j", "type": "bool"}]}
  }
}
```

活的 agent 在 `X/.decl/timer.json` 寫 `"implements": ["aos-spec/agent/timer@1"]` 與版號即可繼承；`req` 這類慣例本身也是物件，它的 `.decl` 寫明目標帶 `.sock`、底層用 `write` 加 `read`，真正做事仍是對應程式。

**規範怎麼縮：**
- **搬進 `.decl`（約縮掉 `agent/`、`proc/`、`llm/`、`webchat/` 細節三到五成）：**指令表、旗標預設、JSON 結構、自訂返回碼與重複的 `tooldef.json`，並省掉 `spec`/`spec-zh` 雙語同步簽名表。
- **留在文字規範：**生命週期順序（如先停 timer 再停 agent）、重試上限、重疊跳過、權限邊界與理由；`base/` 的 metatable 與找法也留文字。
- **刻意不硬塞：**跨旗標互斥（如 `--every`/`--after`/`--at` 或 `--to`/`--re` 擇一），硬塞會變厚重 IDL，留給文字與測試。

## 三、portable／updatable：大介面還是小介面

- **甲、兩個大介面（`proc/portable`、`proc/updatable`）。**人與弱模型最省腦。代價是全有全無：不寫死路徑卻沒自起檔就不能宣稱可搬；改一小塊得整包升版。
- **乙、只拆單一職責小介面。**拆成可搬動（`$AOS_HOME` 入口）、可自起（啟動說明與 env 名）、列外部依賴、留合併底、會轉狀態（`code_change`）、版本握手。工具只驗要的那條，介面穩；代價是名字多，人判斷整棵樹能不能搬得對清單，且小介面間有隱性相依。
- **丙、小介面打底＋組合別名。**規則寫在小介面，`proc/portable@1` 只是 `.decl` 裡包幾個小介面的別名（如 Go 的 `io.ReadWriter`）。工具看小的，人與藍圖說大的，半套實作也能宣稱；代價是 `.decl` 要加 `extends`，底層升版時別名是否跟著升得先定。

## 四、邊緣狀況與會踩到的坑

- **兩套「介面」搶名字。**現行 `base/iface` 用五條規則（檢查器、比對夾結構）定義介面，新想法把 `.decl` 當介面。不收口（如介面夾同放 `.decl` 管形狀、`.iface` 管行為測試）會長出兩套平行體系。
- **繼承與覆寫撞壞現行規則。**`decl.md` 兩檔同鍵就算沒宣告。引進 `implements` 後，菱形繼承與實作加旗標都會衝突；加可選旗標相容、加必填旗標破壞相容，`--check` 要分清。
- **`$lua` 讀時跑會破防。**讀 `.decl` 本是純讀檔；讀時跑 `$lua` 會把讀不受信任物件變成執行任意碼，也違背 `base/main.md`「不需直譯器」。改在安裝或重啟時展開成靜態 JSON，則跨機搬移後舊展開會過期，須搬完重算。
- **原語數對不上與慣例成環。**12-18 談 `read`/`write`/`exec` 三個，但 `base/main.md` 定了七個（9P 六個加 `exec`），其餘四個進不進宣告要對齊。慣例疊層須防成環，並處理跨機慣例不一致。
- **活 proc 邊跑邊改自己，讓 `other_decl/` 說謊。**照 `proc-river`，agent 運行中會改提示、加工具卻不升版本號。他觀記錄若只綁 `version` 不綁內容雜湊或世代號，過期快取會靜靜誤導。
- **`.exec` 小程式與三方合併的暗礁。**`.exec` 讀 `$AOS_HOME` 時，從別棵樹或測試殼呼叫易因殘留 env 跑到錯版本；經 `aos-mount` 執行若靠自身路徑推相對位置可能解到掛載點而非 `@real`。三方合併對 JSON 與資料夾易假衝突；`code_change` 失敗若無舊狀態快照，本體會卡在壞狀態。
- **`.decl` 綁死 Unix CLI。**把 `--`、旗標、exit code、stdout 最後一行寫進核心，和 `why-unix-plan9` 未來換基底有張力；現在硬拆兩層又怕過度設計。

## 五、留給他裁的題目

1. **`.decl` 介面和現行 `base/iface` 怎麼合？**
   甲：合為介面夾，`.decl` 管形狀、`.iface` 管行為測試。｜乙：分開，`base/iface` 退成純檢查器。｜丙：先並排，試做完再定。
2. **`$lua` 何時跑？**
   甲：寫出或重啟時展開成靜態 JSON，讀時不跑程式。｜乙：允許讀時跑，限無副作用與逾時。｜丙：先不做，用靜態 JSON 加 `$ref`。
3. **底層原語收 3 個還是 7 個？慣例疊層現在做嗎？**
   甲：底層收 `read`/`write`/`exec`，其餘 9P 不進宣告，新慣例放 `$AOS_HOME`。｜乙：七個全進。｜丙：先加 `read`/`write` 試跑，自訂慣例等出現第三種再做。
4. **`portable`／`updatable` 採哪種粒度？**
   甲：只做小介面。｜乙：小介面打底＋兩個組合別名。｜丙：維持兩個大介面，省認知負擔。
5. **`.decl` 要不要切開邏輯簽名與 Unix CLI 綁定？**
   甲：先不切，貼著現行 CLI 求快。｜乙：微切，CLI 旗標與返回碼集中放子區塊，替換基底留路。
6. **規範精簡先拿哪個領域試刀？**
   甲：`agent/timer`（小且形狀語意分明）。｜乙：`llm` 或 `webchat`（外掛型，順驗多實作）。｜丙：先不縮，等介面繼承跑順再動。
