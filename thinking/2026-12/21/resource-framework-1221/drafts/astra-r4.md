astra's round-4 check of design.md, its reply saved verbatim by the lead (astra has no file-writing tool).

- **§4, `design.md:64` — Counter decrease.** Settled point 2 rejects the snapshot pair when a counter decreases. The draft returns a partial diff with `null` only for that field. These are different contracts.
- **§4, `design.md:66` — Retention and continuity.** Storage rotation preserves the epoch only if it preserves counting history. If a retained total starts at 100, loses 20 through deletion and gains 30 through new use, the same-epoch diff reports 10 instead of 30. The decrease check cannot detect this. Removing previously counted records breaks continuity under §3.
