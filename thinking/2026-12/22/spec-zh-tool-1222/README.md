線 spec-zh-tool-1222 的入口：修了 spec-zh 與規範檢查器的三個工具問題，check 與 gen 一致、sol 的用量照實記、行內程式碼的判斷只剩一份。

# spec-zh-tool-1222

← [2026-12-22](../README.md)

- 起因：[spec-zh-fill-1222](../spec-zh-fill-1222/README.md)「還沒做」第 1～3 條；他 12-22「都派出去」。
- 改檔由 sol2 做，diff 逐行審過；sol2 順手改的 `spec-zh` 說明換行、`cmd_prompt`、`spec_zh_call.py` 檔頭說明已退回。

## 1. check 和 gen 用同一條規則

- 原本 `spec_zh_page.check()` 要求英文裡引號包住的標題，中文必須寫成對照表當下的 「譯名」。對照表是從整棵中文樹算出來的，頁面做好之後還會變（別頁後來才做、或同時做），所以 gen 當時過的頁，事後 check 會不過。
- 怎麼定：工具自己的說法是「listed translation」，系統提示（`spec_zh_system.md`）也只說「用列給你的譯名」，也就是 gen 當下訊息裡列出的那份；事後的 check 無從知道當時列了什麼。文件沒說要事後跨頁一致，所以照 gen 的做法。
- 改法：拿掉 `check()` 裡那一段，gen、adopt、check 三處本來就共用這個函式，所以規則只有一份。對照表仍會列在送給模型的訊息裡，當作指引；引號裡留英文標題照樣擋（`spec_zh_words.word_reasons`）。
- 數字：改前 210 頁裡 94 頁過、116 頁不過，不過的原因全是這條，共 358 處（340 處引的是別頁標題，18 處引的是自己這頁）；改後 210 頁全過。
- 代價（要他知道）：這 116 頁裡的引用標題，和被引那頁現在的中文標題不一定一樣（例：`butler.md` 寫「轉交信件」，`as-attention.md` 的標題是「信會轉過去」）。現在沒有任何檢查抓這種不一致。要不要另做一個只報告、不擋的跨頁對照，等他定。
- `word_reasons` 的 `kept`（兩種語言都一樣的標題）也是從對照表來的，理論上也會隨時間變；它只會放寬，這次沒動。

## 2. sol 的用量

- llm 的回覆用的是 `"usage": {"in", "out", "cached"/"cache_read"}`（aos-spec/llm/kernel/tokens；`proto9/lib/llm/oailib.py` 的 `from_reply`），舊程式讀的是 `input_tokens` 那一組，所以永遠是 0。
- 改成讀 `in`、`out`、`cache_read`（沒有就讀 `cached`）。回覆沒有 usage 時記 `None`，印成 `unknown`。llm-proxy 的回覆本來就沒有花費，所以花費一律是 `cost unknown`，不再寫 `$0`；`--via` 那條路也一樣。走 Claude CLI 的照舊是真的數字。
- 加總與印法放在 `spec_zh_call.py` 的 `add_usage`、`format_cost`、`format_tokens`；只要有一項不知道，總數就是不知道。
- 驗：用假的 `aos`（`AOS_HOME` 指到暫存夾）跑 `call_proxy`，有 usage 印 `cost unknown, in 7+2c out 3`，沒有印 `in unknown out unknown`。沒有叫真模型。

## 3. 行內程式碼的判斷只剩一份

- `proto9/spec/spec/specread.py` 的 `CODE_RE` 改成 CommonMark 的反引號配對（N 個反引號開頭，到下一串剛好 N 個才結束），名字不變。
- `spec_zh_page.SPAN_RE`、`spec_zh_words.SPAN` 改成直接用 `specread.CODE_RE`，不再各抄一份。`spec_zh_fix.fix_name` 原本用舊式子切行，改成用同一個式子找出要跳過的段。`speccheck.py` 第 68 行的 `findall` 改 `finditer`（新式子有分組，`findall` 會回 tuple）。
- 前後比對：整棵 `proto9/spec` 與 `proto9/spec-zh` 用新舊式子各算一次，差別只有 3 行（`agent/wca/impl.md` 第 30、37 行、`spec/writing.md` 第 72 行，兩棵樹各 3 行），都是多個反引號包住的段，新式子才切對；連結一個都沒變。
- 規範檢查器：`.exec proto9/spec` 改前改後都是 `ok`；`.exec proto9/spec-zh --same-as proto9/spec` 改前改後都只有同一條（`readme.md` 沒列 `.gen`，跟這次無關）。fit 的三格（spec-folder、spec-broken、spec-self）照 `proto9/test/fit/tree-cmd.sh` 在暫存夾重做，全過；整套 `proto9/test/run` 沒跑。

## 還沒做

- 上面第 1 條的跨頁標題一致，要不要另做報告，等他定。
- [spec-zh-fill-1222](../spec-zh-fill-1222/README.md) 的「還沒做」第 1～3 條已在這裡做掉，那篇沒改。

## 怎麼驗

- `wf/tools/spec-zh check proto9/spec-zh <全部英文頁>`：210 頁全 `ok`
- `proto9/spec/spec/.exec proto9/spec`：`ok`
- `git diff wf/tools/ proto9/spec/spec/`
