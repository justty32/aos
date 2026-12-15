// maigpt-loader.user.js: the loader (載入殼) of the MaiGPT tab's script -- pasted into Tampermonkey once in place of the whole script; it holds no code: Tampermonkey loads the script itself, maigpt.user.js, from the Windows copy of the private repo aos-maigpt (@require file:///, read again at each page load; the extension's "allow access to file URLs" must be on). What the script may reach (@match, @grant, @connect) is fixed here, not in the script: a new one means pasting this again. The host is a stand-in (MAIGPT-HOST-FILL-ME) in every repo; the one pasted has it filled. Same @name and @namespace as the whole script, so Tampermonkey keeps its stored values (the chats it opened). Line p9-wca-1215, 20 and its review 21.
// ==UserScript==
// @name         aos webchat MaiGPT
// @namespace    aos-maigpt-1209
// @version      1
// @description  Loader: loads the aos webchat script for the MaiGPT tab from C:\code\mine\aos-maigpt\maigpt.user.js (no code of its own).
// @match        https://MAIGPT-HOST-FILL-ME/maigpt*
// @require      file:///C:/code/mine/aos-maigpt/maigpt.user.js
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @connect      127.0.0.1
// @connect      localhost
// @run-at       document-start
// @noframes
// ==/UserScript==
