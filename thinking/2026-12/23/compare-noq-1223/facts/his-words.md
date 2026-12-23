His own words on comparing with or without quantifying, best first (collected 12-23 for his question 「是否可以不量化就去比對呢？介面能提供支援嗎？」).

Verdict: I found no quote where he asks to compare without numbers, or asks a judge which of two is better. Nearest: §496 (pass/fail function), §755 (.bigger separate from numbers), 12-23 rulings (not fixed; not only numbers).
Paths relative to repo root; rulings = thinking/2026-12/23/direction-1223/rulings.md; other files under thinking/quotes/aos-原話/ . §768–778 are voice transcripts, errors kept.

1. §496, 12-12, 第457段起.md:16
   「就是一個固定樣本，預期是寫一個函數，只要傳回true，那就代表符合。權重和優先級就是這個的。我也在想是否可以傳回數字，然後可以多比對幾個。」
   reading: Closest thing to non-numeric comparison: a true/false 'fits or not' function first; numbers only a maybe, for ranking several.
2. §758, 12-21, 第758段起.md:4
   「2.剛剛說可以用文字檔去描述，實在太自由太空泛了，所以說要有一些基本的結構，首先是有些可以量化的東西，不然你if/else沒得用，再來是你要可以引用其他類似的東西(include)，不然全部都要重造實在麻煩，還有你要能夠在檔案內產生新定義，並且要能夠定義結構體，最後是你能定義函數。」
   reading: The 12-21 line: quantifiable things are needed so if/else has something to work on (full sentence).
3. §761, 12-21, 第758段起.md:7
   「然後那五個基本結構，其實就是說說，不會有一個lint檢查器來嚴格檢查，就是想遵守就遵守，不遵守也沒差的可選項...只是說若遵守了這些，會更好用。」
   reading: Same day he made those five structures, quantifiability included, optional.
4. §755, 12-21, 第749段起.md:10
   「要提供的包括比大小的方式，濃縮成數值的方式，與其他成本合並或轉換成別的成本格式的方式，于是kernel面對這些東西的時候，就可以用一些簡單的演算法，去處理這些了，比如比大小，kernel不需要實作那些，反正就是跑相關的.bigger之類」
   reading: Compare (.bigger) and reduce-to-a-number are listed as separate operations; the kernel only runs them.
5. §756, 12-21, 第749段起.md:11
   「要比或計算，就是盡量先收斂到這邊再來做。換算匯率就自由一點，反正如果不服氣，那就自己弄自己的。」
   reading: But across cost kinds he prefers converging to money/time before comparing; rates are each user's own.
6. §757, 12-21, 第749段起.md:12
   「麻煩在於這些計算函數，可能本身就是會隨時間和環境變化的」
   reading: Comparison functions depend on context; no fixed scale.
7. §512, 12-12, 第502段起.md:11
   「一個很重要的點在於state它可以是任何東西，在傳統CS中就是那些cpu/mem之類的，但在aos這邊，他可以是token額度/人類注意力/文章流暢度等，對於這種自由，我們就是用界面去達成共識」
   reading: Unnumbered qualities (prose fluency) count as state; agreement comes via interface, incl. the difference (add()-like).
8. ruling Q4, 12-23, rulings:14
   「丁 不訂死」
   reading: Which version wins: he ticked 'do not fix it' (option label written by the window, chosen by him).
9. ruling, 12-23, rulings:21
   「成本是效果的一種。不用分那麼細。kernel或其他東西在決策時都可能會看，就是看它的影響(效果)。分這個幹嘛，不要訂死。」
   reading: Deciders look at effect; he does not want its form fixed.
10. ruling, 12-23, rulings:22
   「不要只限制數字。或者說可以限制，但要說清楚你要限制啥」
   reading: Limits need not be numbers, as long as what is limited is stated.
11. §772, 12-23 (voice, simplified), 第769段起.md:7
   「或是单单位的呃某些单位之内，不管是单位时间或单位金钱或单位的使用者注意力，它能达到效果多少？所以它的达造成影响多少？对，这是它的测量。」
   reading: His newest measuring idea: effect per unit of time/money/attention.
12. §774, 12-23, 第774段起.md:4
   「就是先写一个叙述式，那这个叙述式不合你的意思，你再去扩充这个叙述式」
   reading: Judging by 'not what you meant', no score: the node is grown if unsatisfying.
13. §771, 12-23, 第769段起.md:6
   「你搞不好什么城市码耦合度，啊，什么城市码干净的程度」
   reading: Code coupling / cleanliness named as manageable costs (城市码 = 程式碼), phrased as 'degree'.
14. §722, 12-17, 第722段起.md:4
   「確定性的測算就是多跑幾次，記錄幾次符合要求。」
   reading: Turns yes/no judgements into a measure by counting passes.
15. ruling Q5, 12-23, rulings:15
   「要我做決定，就是丟一串描述給我、丟幾個選項給我。描述要盡量簡單讓我能看懂(並且要考量到是否有概念是我陌生的)、選項這塊最好是勾選，不然我還要花時間打字。」
   reading: If he is the judge: short description plus tick-box options; his time is the cost.
16. §585, 12-13, 第555段起.md:12
   「"給我挑"<-這會消耗我的注意力，這是成本，盡量不要。或許應該有一個審查部門來做這件事」
   reading: Asking him to pick is itself a cost; prefer a reviewer to choose.
17. ruling Q3, 12-23, rulings:13
   「自由。應該說這也算是一種cost，如果他持有"使用者信任度"這個資源，那就消耗這個資源。消耗太多就必須去尋求使用者認證，直到使用者願意給他這個資源。」
   reading: Accepting changes without his check spends 'trust'; bears on who may judge.

## Not found / not read
- No 「哪個比較好」-type request from him about comparing outputs; no 主觀評分 / vote / rank-by-preference words. His 主觀 quotes (§386, §389, §722) are about viewpoint and control, not scoring. 品質/code clean: only §771.
- Searched by keyword, not read end to end: aos-原話, 濃縮版, wf/progress, thinking/2026-12/21–23. Read in full only §749–778 files (768–778 partly skimmed for this) and rulings.
- Not searched: chat logs, thinking/quotes/user-advice beyond keywords, thinking before 12-21.
