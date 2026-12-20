What ws/impl has in hand now; overwritten by whoever works here, never appended.

# ws/impl: now

Nothing in hand. Last: 12-20 line shared-util-1220 gathered copied helpers into `proto9/lib/base/`:

- `aosfile.py` (`write_file`, `write_json`, `read_json`): a file written whole (temp `.<name>.tmp` beside it, then rename). 18 files, 23 places switched; the oversized files touched were split by job (procown, extdomlist/reg/src, kerntop, agentbaseconst/check/text, attention_core/help, timerclock, butlerleavestate, butlersail, wcllmrecord, ecaopts, ecascreen, ecaa2aevents/set/wire, ecaclaudebase/list). Moved names are re-imported in the old module; callers unchanged.
- `aostime.py` (`UTC`, `utc_iso`): the UTC time string; 12 copies switched. `aoslog.py` split (`aoslogfind.py`), `llmksend.py` split (`llmkledger.py`).

Open:
- Item 3, the limit module (`ecaklimit.py` + `llmklimit.py`, 15.6 KB, plus `attention_limit.py`): not started.
- Item 4, usage/argument parsing in 8 files onto `aosargs.py`: not started.
- Left on purpose: `llm/userstate.py` and `llm/human-llm` (run without base/ on sys.path), special writes (kernreg 0600/O_EXCL, ecasteps, aosdeclfile, agentmedia, put_event append, rotations), `tool/` copies (peerfile, llm-setup, peerconf).
- Oversized files seen but not touched: `ecaclaudellm.py` 10 KB, `wcllmtext.py` 12 KB, and the callers of the moved names.
