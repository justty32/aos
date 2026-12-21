寄給 comp-wsl 的信（題目 pageerr，12-21 經 alt 信箱寄出，n=283）的原文：問題與假頁測項；改法那段在 [03-letter-code.md](03-letter-code.md)。

# pageerr: maigpt.user.js 0.3.13 — report the page's own notice when it refuses a send

From line webchat-pageerr-1221 (sent through alt's mailbox; reply to alt, topic pageerr).

## What happened (12-21, real page, user's tab)

After a few quick rounds (one a compact that pasted ~97k chars into a throwaway chat) the MaiGPT page showed the toast 「請求出錯，請稍後重試。」 and the round failed with: "the page did not take the message: no new question showed up within 11 s after sending (4930 chars; too long for the page?)" (notsent, W exit 1).

- The "too long?" hint is wrong: the input box has no maxlength and 300000 chars went through four times on 12-09 (真頁面DOM-1209.md:34-37).
- The script never sees such a toast: `errorBox` is null (so `pageError()` is always null), and even if set, `pageError()` is read only once after the 11 s wait (line ~829). How long the toast stays is not measured (antd's default is about 3 s), so it is likely gone by then.
- The page's notices are antd `.ant-message-notice` (DOM:88; deleteChat already uses it). That the error toast is one too, and its classes, are guesses; the change logs them so we learn them.

The code stays `notsent` (W: 1 = not sent, conversation unchanged, retrying later may work). Whether the backend kept the message before saying 請求出錯 is not known; with no question shown, not sent is the best reading. No new code: W maps unknown codes by phase (would give 7) and the agent does not tell non-zero codes apart. (aos side: W will stop counting such a refused send into the conversation's total and stop keeping a refused new conversation as "remove by hand"; that is in aos, not your part.)

## The change (0.3.13)

See [03-letter-code.md](03-letter-code.md) (the letter carried it inline).

## Test (your scratch, fake page; not the real page, not the live W)

Extend your `~/aos/scratch/maigpt-token-1221` harness (headless Chromium + scratch W) with a fake page that has the input box, the send button, `.message-item.message-client` / `.message-item.message-agent` with the finished mark, and antd-like toasts (`.ant-message-notice` > `.ant-message-custom-content.ant-message-error` > an svg icon with a class + text) removed after 3 s. Cases:
1. Send → error toast 「請求出錯，請稍後重試。」, no question → W `send` exits 1, text starts "the page refused the message: MaiGPT said: 請求出錯，請稍後重試。", no "too long"; ends about refusedMs + slow after the toast, not 11 s.
2. Send → nothing at all → exits 1, "…the page showed no notice", no "too long", no "refused".
3. Send → only a plain toast (「已複製」, no error class), no question → exits 1 at the full wait, "the page showed: 已複製", no "refused".
4. A 刪除成功 toast on the page before the click, then a normal answer → exit 0.
5. A 刪除成功 toast appearing after the click, then a normal answer → exit 0.
6. An error toast right after the click, the question only after refusedMs but within the slow time (a long message), then a normal answer → exit 0.
7. An error toast still on screen from before the click whose text is replaced in the same element by a new error → counted as new (case 1's result).
8. Question shows, then an error toast during the answer, the answer finishes normally → exit 0. Same but the answer never finishes → exits 7 and the message ends with "MaiGPT said: 請求出錯…".
9. An `.ant-notification-notice` error toast instead of `.ant-message-notice` → as case 1.
10. After a refusal, the next job finds the input box empty and runs normally.
11. W's log has one `page notice:` line per new toast text, with real class names (not `[object SVGAnimatedString]`).

Report back to alt (topic pageerr) with the commit hash and the case results. The user then loads 0.3.13 in the browser.

— line webchat-pageerr-1221

---

第二封（n=284，題目 pageerr）：他 12-21 裁「好，照做完起算加5秒做」，請 comp-wsl 把 `~/repo/aos-comp-wsl/webchat-maigpt/webchat/conf.json` 的 `"gap": 2` 改成 `5`；aos 這邊把 gap 改成從上一件做完起算。
