astra's round-1 draft for user-web-1222 (it could not write in the repo, so it answered in text; copied here by the lead, with its two notes relayed by alt).

# draft-astra

**Q1. Location and name**

Adopt the frame: `proto9/src/me-web`, proc `me-web`, domain `meweb`, implementation beside `me`. One `proclib.Proc`, with U from `AOS_KERNEL`. `meweb status` reports the actual URL. Default 7311; allow port 0. Fail visibly on a fixed-port collision rather than silently moving the bookmark.

**Q2. Showing the queue**

Poll read-only counts and previously shown asks. Do not display queued documents automatically: that bypasses the batch and attention budget. An explicit "Take next batch" sends `next --via web -j`; offer `--more` separately. Display low-note counts, missed notes and previously shown asks. Item detail uses `get`, never `next`.

Keep the returned batch visible through polls. A shown notification ends immediately, so rebuilding the screen solely from open items would erase it before the user finished reading.

**Q3. Authentication**

Accept loopback without a login only if local processes are trusted. Require exact Host including port, same-origin POST with the custom header, no CORS and no state-changing GET. Reject framing with CSP `frame-ancestors 'none'`. Render all item content as text, not HTML; disable caching.

A token served inside the public page does not authenticate local processes. If those are outside the trust boundary, require a separately distributed secret instead.

**Q4. Command coverage**

Include afk/back with note, later, drop with reason, leave time and clear. Disable leave with an explanation when no butler is configured.

Include recommended answers. Replace the global `--all` button with a preview of eligible recommendations and confirmation of explicit IDs. Otherwise another tab can add an unseen question between preview and submission. Preserve the exclusion of marked asks.

**Q5. Failure and concurrency**

- Always submit answers with the adopted atomic `--once`. On conflict, refresh the item and require explicit confirmation before correcting an answered or proxied ask. Never silently retry.
- An answer can be recorded even when delivery fails. Show the delivery result, not merely HTTP success or exit zero.
- Bound request time and concurrency. Distinguish HTTP unreachable from U unavailable. Show last successful refresh; retain unsent drafts, disable actions until refreshed, and never replay mutations after reconnect.
- A lost `next` response may already have consumed a batch. Offer read-only recovery of recently shown items, not another automatic `next`.
- Extend the scratch harness with two simultaneous clients, CLI interference, lost responses, failed delivery, U restart and rejected cross-origin requests.

## Notes relayed by alt (mail 397, 398)

- Must fix: main-user.md "answer" lets an answered ask be answered again (a correction), so a stale page would correct silently. attention should check the expected state atomically on submit; a conflict needs an explicit confirm. (Adopted: `answer --once`.)
- `--all` would also take recommendations just shown on another page: the page sends only the explicit ids it previewed. (Adopted.)
