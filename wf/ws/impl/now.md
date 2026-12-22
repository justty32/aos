What ws/impl has in hand now; overwritten by whoever works here, never appended.

# ws/impl: now

Nothing in hand. Last: 12-20 line shared-limit-1220, item 3 of the shared helpers (after shared-util-1220 did `aos_file.py`, `aos_time.py`):

- `proto9/lib/base/aos_limit.py`: `Broken`, `num`, `to_num`, `fmt`, `write_atomic`, `keys_why`, and `LimitTable` (raw, table, snapshot, ls_text, set_max). The eca and llm kernels' `Limits` subclass it and keep their own `row_why` and a few wordings (`NO_LIMIT`, `NOT_OBJ`, `RUN_ONE`). `llmkbase.num`/`to_num` are re-exported from it. `llmklimit.py` split: ledger readings moved to `llmkused.py` (`UsedMixin`).
- One behavior change: the eca kernel now rejects an int too big for a float as a `max` (as the llm kernel already did).

Open:
- Item 4, usage/argument parsing in 8 files onto `aos_args.py`: not started.
- `attention_limit.py` not merged: its table falls back to a shipped one, `who` is a root, no `limit set`, wait is refuse, `Broken` is shared with `standard.json`, and its messages use repr. Its `over_text` prints numbers with `:g` (1000213 -> `1.00021e+06`), unlike the spec example in `impl/std/limit` ("used 1000213"); left for the window to decide.
- Left on purpose: `llm/userstate.py`, `llm/human-llm` (no base/ on sys.path), special writes (kernreg, ecasteps, aosdeclfile, agentmedia, put_event, rotations), `tool/` copies.
- Oversized files seen but not touched: `ecaclaudellm.py` 10 KB, `wcllmtext.py` 12 KB.
