`mail_translate` 的規則：翻譯員在哪、什麼情形不叫模型、怎麼問、怎麼檢查、帳怎麼記。

## mail_translate 的規則

- 只收一個整數。其餘都是程式讀的：內文與原寄件人取自抄本（`orig` 是 `mail_copy` 寫的），不取執事說的。
- 翻譯員在哪：`<執事>/translate.json` 的 `"translator"`，沒有就是執事旁邊那一隻 `<起執事的節點>/kernel/procs/translator`（不跟著 `user` 變）。同一個檔還可以給 `"max_chars"`（預設 6000）、`"timeout"`（一次問幾秒，預設 120）、`"model"`（只是記進帳的名字）、`"user"`（翻誰的抄本，預設是起執事的那個節點）、`"from"`（`tree` 是預設，只翻這棵樹裡的人寫的，已經結束的也算；`any` 誰的都翻，只給沒有工具的翻譯員用，程式不檢查）、`"lang"`（翻成哪個語言）。
- 不叫模型的：那一封不是使用者那個節點寄來的抄本；原寄件人不在這棵樹裡（`from` 是 `any` 就不看）；已經是那個語言（算法是 `attention_lang.is_lang`，六成）；翻過了（印上次存的）。
- 翻成哪個語言：`translate.json` 的 `lang`，沒寫就看使用者的 `attention/standard.json` 的 `lang.need`，再沒有就是 `zh`。認得的語言是那份標準的 `langs`；不認得就不翻，印出認得哪幾個。標準檔壞了也不翻，印出原因。換語言之前翻好存著的不重翻。
- 出廠的執事提示寫死條子用繁體中文；要別的語言，執事的 `agent/system.md` 與 `butler-words.json` 也要改。12-24 之前就在的執事，`agent/system.md` 還寫「不是這棵樹裡跑著的」算可疑，結束了的幫手的信會被它當可疑：改成新版 `install/eca-butler-system.md` 那一格（`src merge` 或手改）。
- 超過 `max_chars`：只送標題與開頭一段，回的第一行寫明。
- 問法：對翻譯員 `agent ask --queue -t <秒>`，原文夾在兩行固定的記號中間。它收了沒答（退 3）就把那一輪 `ctl cancel` 掉，不讓它跟著下一封一起送。
- 檢查譯文（`translatecheck.py`）：那個語言佔六成以上；原文裡反引號的、路徑、數字，譯文裡原樣找得到。不過就再問一次，再不過算失敗。
- 存 `<執事>/translated/<原信號碼>.md`，第一行是 `butler-words.json` 的那一句（執事的夾裡有同名的檔就一鍵一鍵蓋過出廠的）；帳在同一夾的 `ledger.jsonl`，每問一次一行（失敗也記）：

```json
{"at": "…Z", "orig": 7, "copy": 3, "from": "<原寄件人>", "chars_in": 131, "chars_out": 70, "sec": 2.1, "model": null, "ok": true, "tokens": null}
```

- `tokens` 取翻譯員 `eca/usage.jsonl` 裡這次呼叫起訖之間、`kind` 是 `round` 的那一行的 usage；沒有或不只一行就是 `null`。
- 退 0：第一行說做了什麼，後面是譯文。退 1：第一行說為什麼沒翻（執事照提示寫「〔未譯〕」的條子）。
