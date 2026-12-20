This file is the mechanical size and first-line audit of proto9 program files (item 5, part 1): every file over a limit in `proto9/spec/impl`, the near-limit list, and first lines that are not one English sentence.

# 05 quality: sizes and first lines

Rules: `proto9/spec/impl/main.md:37` "Code files over 300 lines or 8 KB should be split. Every file changed must end within 300 lines and 8 KB; split an already oversized file in the same change"; `:41` "Keep every line within 200 characters"; `:130` (Comments) "Start every file with one sentence describing it (after `#!` in scripts)".

Method (script `/tmp/aud5/sizes.py`, python3 -I, read-only): walked `proto9/{lib,tool,src,install,test,aos}`, skipping `__pycache__`, `experiments`, `blueprints`, `example` and symlinks. A program file is a `.py/.sh/.lua/.zsh` file, any file starting with `#!`, or an `install/` step. 363 files. Lines = `\n`-split count; bytes = file size; width = longest line in characters (not bytes). Limits: 300 lines, 8192 bytes, 200 characters. Data files (`.json`, `.md`, `.txt`, `.tsv`, `.exec` stubs under `tool/base/*` are shebang files and counted, all small) are not measured.

## Totals

- Over at least one limit: **81 of 363** program files.
- Over 300 lines: **1** (`tool/lualib/aos.lua`, 702). Over 8192 bytes: **77**. Over 200 characters wide: **10**.
- The line limit is nearly never what binds: 8192 B / 300 lines is 27 characters a line on average, so a file that is full by lines (many sit at 280-300) is at 50-60 characters a line and is 2x over the byte limit. In practice the 8 KB rule is the one broken; 76 files are over 8 KB while at 300 lines or fewer.
- Sum of bytes in the 81 files: 951,815 (about 930 KB); they are the bulk of the code.

## Findings

### MED  `tool/lualib/aos.lua` is 702 lines / 32,444 bytes: 2.3x the line limit, 4x the byte limit
Rule `impl/main.md:37`. The worst by far (next worst: `agentmail.py` 17,566 B = 2.1x). Confidence: verified by `wc`.

### MED  `tool/quotes/lib/aosquotes/append.py` has lines of 417 characters; `check.py` 344; `indexline.py` 303
Rule `impl/main.md:41` "Keep every line within 200 characters". Ten files break the width rule: `append.py` (417), `check.py` (344), `indexline.py` (303), `tree.py` (273), `tool.py` (256), `p9ft` (251), `disk.py` (246), `aos-mount` (230), `aos-lua` (229), `llmkpick.py` (222); the last column of the table gives the number of such lines. Mostly docstrings and comments written as one long line, so each is a reflow, not a refactor. Confidence: verified by script.

### LOW  13 files of `tool/lib/aostool/` have a Chinese, multi-line, work-round first line
Files: `mdpath, refpath, writefile, readfile, listdir, index, indexmd, jsondoc, mail, indexline, toolio, mdblock, fsguard` (`.py`, first line is `"""name：…` and the docstring goes on for several lines). Rules: `impl/main.md:130` one sentence; `impl/main.md` `impl/main.md:84` "Use English for all output: messages, usage, logs, and text written to files"; "Comments say why ... not who requested it, when, or in which work round" (`impl/main.md:132`). Concrete: `mdblock.py:1` starts `mdblock（12-10 從 mdpath.py 拆出來，程式沒改）-`, `index.py:1` names `12-09 從 proto8/py/aos/index.py 抄來` and later quotes the user's 11-12 words; `writefile.py:1` cites `使用者 12-10 第 359 段`. These are exactly "who, when, which round". The `.exec` stubs of `tool/base/*` also carry Chinese trailing comments (`sys.dont_write_bytecode = True  # 不在工具夾…`, 10 files). `__init__.py` of `aostool` is also Chinese. Confidence: verified by reading.

### LOW  first sentence wraps onto the second line in 19 files
The first line is a fragment and the sentence ends on line 2 or later, so the first line alone is not a sentence: `lib/proc/kernel/kernel`, `lib/agent/agenthist.py`, `lib/agent/compact/compact_auto`, `lib/llm/oaicli.py`, `lib/llm/openai-text`, `lib/llm/openai-image`, `lib/llm/oaimask.py`, `lib/llm/oaimedia.py`, `lib/llm/oailib.py`, `lib/llm/kernel/llmksend.py`, `lib/llm/kernel/llm-kernel`, `lib/llm/kernel/llmkbase.py`, `lib/base/aoslib.py`, `lib/base/req/aoslater.py`, `lib/base/req/aoskill.py`, `lib/base/req/aoscaller.py`, `tool/quotes/quotes-same`, `tool/quotes/quotes-committed`, `install/install`. Example `lib/agent/agenthist.py:1` ends at `a mixin of agent.Agent. On an eca,`. Not a broken file; the rule is "one sentence ... within 200 characters" and the sentence is allowed on one line only. Confidence: verified by script, each line checked to end without `.`/`:`/`;` while line 2 is a comment.

### LOW  a line carries several statements: `tool/quotes/quotes-same:10`, also `quotes-put`
`print("usage: ...", file=sys.stderr); return 2` on one line. Rule `impl/main.md:41` "Do not evade the line limit by joining statements". Confidence: verified by reading (two spots; not scripted across the tree).

No program file lacks a leading comment: all 363 begin (after any shebang) with `#`, `--` or a docstring.

## Table 1: files over a limit, worst first

Columns: lines, bytes, widest line (chars), count of lines over 200 chars, which limits broke (L lines, B bytes, W width). Worst = largest of lines/300, bytes/8192, width/200.

| file | lines | bytes | width | n>200 | broke |
|---|---|---|---|---|---|
| tool/lualib/aos.lua | 702 | 32444 | 194 |  | LB |
| lib/agent/mail/agentmail.py | 296 | 17566 | 160 |  | B |
| tool/quotes/lib/aosquotes/append.py | 218 | 11983 | 417 | 4 | BW |
| lib/proc/hook/prochook.py | 300 | 16727 | 153 |  | B |
| lib/proc/kernel/kernlib.py | 281 | 16330 | 177 |  | B |
| lib/llm/kernel/llmkline.py | 295 | 16327 | 180 |  | B |
| lib/agent/agentcalls.py | 251 | 15966 | 164 |  | B |
| lib/agent/agentext.py | 262 | 15861 | 154 |  | B |
| lib/agent/agentround.py | 265 | 15668 | 174 |  | B |
| lib/llm/kernel/llmkconf.py | 270 | 15635 | 172 |  | B |
| lib/llm/oaicli.py | 296 | 15455 | 125 |  | B |
| lib/agent/agenttools.py | 277 | 15229 | 156 |  | B |
| lib/agent/mail/mailspool.py | 298 | 15081 | 161 |  | B |
| tool/peer/peer-setup | 279 | 14976 | 144 |  | B |
| lib/llm/kernel/llmkpart.py | 278 | 14868 | 170 |  | B |
| lib/agent/eca/guard/ecaguard.py | 297 | 14859 | 160 |  | B |
| tool/p9ft/aos-mount | 300 | 14709 | 230 | 1 | BW |
| lib/agent/attention/attention_fwd.py | 274 | 14556 | 136 |  | B |
| tool/blueprint/aos_blueprint_run.py | 297 | 14327 | 125 |  | B |
| tool/blueprint/aos_blueprint.py | 292 | 14248 | 128 |  | B |
| tool/quotes/lib/aosquotes/check.py | 108 | 5590 | 344 | 1 | W |
| tool/p9ft/tree.py | 264 | 14054 | 273 | 1 | BW |
| lib/agent/eca/steps/ecastepsmask.py | 252 | 13947 | 138 |  | B |
| lib/webchat/wcsend.py | 253 | 13729 | 138 |  | B |
| lib/webchat/wcpage.py | 289 | 13702 | 126 |  | B |
| lib/llm/kernel/llmkwatch.py | 257 | 13489 | 182 |  | B |
| lib/webchat/wcsession.py | 260 | 13208 | 143 |  | B |
| tool/llm/llm-setup | 262 | 13132 | 192 |  | B |
| lib/agent/mail/mailput.py | 242 | 12971 | 155 |  | B |
| lib/agent/image/agentmedia.py | 271 | 12919 | 149 |  | B |
| lib/base/req/aosserve.py | 291 | 12675 | 157 |  | B |
| lib/agent/wca/wcllmtext.py | 222 | 12490 | 161 |  | B |
| tool/lib/aostool/indexline.py | 98 | 5790 | 303 | 1 | W |
| lib/proc/kernel/kerncalls.py | 232 | 12252 | 181 |  | B |
| lib/agent/compact/agentcompact.py | 194 | 12178 | 174 |  | B |
| tool/lib/aostool/index.py | 205 | 12103 | 169 |  | B |
| lib/llm/kernel/llmkpick.py | 184 | 11821 | 222 | 1 | BW |
| lib/agent/attention/attention_calls.py | 265 | 11750 | 146 |  | B |
| lib/agent/eca/steps/eca-steps-hook | 271 | 11587 | 137 |  | B |
| tool/p9ft/fuselow.py | 244 | 11534 | 196 |  | B |
| lib/agent/eca/steps/ecastepsrun.py | 254 | 11333 | 137 |  | B |
| lib/agent/eca/guard/ecaguardscan.py | 245 | 11203 | 123 |  | B |
| lib/agent/eca/agentscreen.py | 210 | 11141 | 155 |  | B |
| lib/agent/attention/attention_user.py | 218 | 11080 | 143 |  | B |
| lib/agent/eca/steps/ecastepsbash.py | 252 | 11057 | 138 |  | B |
| lib/agent/mail/maildoor.py | 192 | 11000 | 162 |  | B |
| lib/agent/eca/steps/ecashellparse.py | 262 | 10837 | 118 |  | B |
| lib/agent/eca/steps/ecasteps.py | 209 | 10647 | 122 |  | B |
| tool/quotes/lib/aosquotes/tool.py | 98 | 4141 | 256 | 1 | W |
| lib/agent/agent_state.py | 153 | 10316 | 175 |  | B |
| tool/p9ft/p9ft | 194 | 9908 | 251 | 1 | BW |
| tool/blueprint/aos_blueprint_src.py | 232 | 10194 | 126 |  | B |
| lib/base/cmd/aosops.py | 288 | 10151 | 116 |  | B |
| lib/agent/eca/claude/ecaclaudellm.py | 188 | 10145 | 130 |  | B |
| lib/proc/kernel/aos-boot | 205 | 10121 | 164 |  | B |
| lib/base/req/aosreq.py | 259 | 10111 | 141 |  | B |
| lib/base/req/aoswire.py | 189 | 10105 | 166 |  | B |
| tool/p9ft/disk.py | 172 | 8271 | 246 | 1 | BW |
| lib/agent/attention/attention_item.py | 180 | 10009 | 135 |  | B |
| lib/agent/agenthook.py | 206 | 10005 | 181 |  | B |
| lib/agent/agentsrc.py | 203 | 9933 | 154 |  | B |
| lib/proc/kernel/kernreg.py | 194 | 9758 | 177 |  | B |
| tool/quotes/lib/aosquotes/store.py | 225 | 9721 | 182 |  | B |
| lib/agent/agent.py | 143 | 9703 | 193 |  | B |
| lib/agent/eca/guard/eca-guard-hook | 223 | 9676 | 129 |  | B |
| lib/proc/kernel/kernold.py | 218 | 9585 | 126 |  | B |
| lib/agent/eca/steps/ecashell.py | 191 | 9583 | 124 |  | B |
| tool/p9ft/aos-unmount | 232 | 9476 | 177 |  | B |
| lib/llm/kernel/llmkwords.py | 179 | 9441 | 173 |  | B |
| tool/lualib/aos-lua | 36 | 1767 | 229 | 1 | W |
| tool/lib/aostool/writefile.py | 198 | 9368 | 133 |  | B |
| lib/webchat/webchat | 202 | 9350 | 131 |  | B |
| lib/agent/aos-mcp/aos-mcp | 211 | 9305 | 143 |  | B |
| tool/lib/aostool/jsondoc.py | 217 | 9221 | 132 |  | B |
| lib/base/aosmt.py | 286 | 9141 | 145 |  | B |
| lib/llm/fake-llm | 158 | 8994 | 177 |  | B |
| tool/lib/aostool/mdpath.py | 199 | 8815 | 156 |  | B |
| lib/agent/agentctl.py | 142 | 8479 | 197 |  | B |
| tool/peer/peersync.py | 185 | 8385 | 149 |  | B |
| lib/proc/ns/nslist.py | 194 | 8368 | 126 |  | B |
| lib/agent/mail/mailgatefree.py | 208 | 8235 | 134 |  | B |

## Table 2: within 10% of a limit (not over): over 270 lines, 7,373 bytes, or 180 chars wide

| file | lines | bytes | width |
|---|---|---|---|
| lib/proc/ns/nsbwrap.py | 153 | 8182 | 150 |
| lib/llm/kernel/llmknote.py | 169 | 8141 | 154 |
| lib/llm/kernel/llmknmix.py | 102 | 4421 | 197 |
| lib/agent/eca/ecaagy.py | 170 | 8024 | 132 |
| tool/blueprint/aos_blueprint_read.py | 156 | 7975 | 121 |
| lib/agent/eca/eca-a2a/ecaa2arun.py | 143 | 7959 | 140 |
| lib/agent/agentextllm.py | 176 | 7957 | 168 |
| lib/agent/agenthelp.py | 84 | 4828 | 194 |
| lib/agent/eca/kernel/ecakturn.py | 77 | 4263 | 194 |
| lib/base/aosdata.py | 148 | 6551 | 194 |
| lib/agent/eca/kernel/ecaktake.py | 161 | 7925 | 168 |
| lib/agent/butler/mailtranslate.py | 144 | 7920 | 149 |
| lib/agent/timer/agenttimer.py | 143 | 6941 | 193 |
| lib/proc/kernel/aos-shutdown | 168 | 7882 | 162 |
| tool/p9ft/p9ft.sh | 64 | 3857 | 192 |
| lib/agent/eca/ecaopts.py | 102 | 5261 | 191 |
| lib/base/cmd/aoshelpatt.py | 55 | 2069 | 191 |
| lib/base/aoslimit.py | 162 | 6985 | 190 |
| lib/base/cmd/aos-shell.zsh | 50 | 2179 | 190 |
| test/decl/check-build.sh | 52 | 4161 | 190 |
| test/ns/sock.sh | 61 | 3051 | 189 |
| lib/agent/timer/timercmds.py | 146 | 7643 | 149 |
| lib/agent/eca/agentclaude.py | 48 | 3049 | 186 |
| lib/agent/eca/eca-a2a/eca-a2a-hook | 131 | 7215 | 186 |
| test/decl/check.sh | 79 | 4647 | 186 |
| lib/llm/kernel/llmkhold.py | 152 | 7607 | 145 |
| lib/llm/kernel/llmklimit.py | 127 | 7589 | 159 |
| lib/base/cmd/aossubcmd.py | 25 | 2202 | 185 |
| lib/agent/eca/steps/ecastepsgit.py | 140 | 7553 | 123 |
| lib/agent/wca/wcllmsession.py | 130 | 7501 | 155 |
| lib/agent/eca/kernel/ecakpart.py | 94 | 4072 | 183 |
| lib/base/req/aossock.py | 113 | 4167 | 183 |
| test/ns/exec-link.sh | 39 | 2015 | 183 |
| lib/base/ext/extdomlist.py | 115 | 7408 | 149 |

(`lib/proc/hook/prochook.py` is at exactly 300 lines: legal, but at 16,727 bytes it is in table 1 for bytes.)
