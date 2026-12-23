Fixed policies in kernel/proc/base/webchat/peer (spec and code), read from the 12-23 working tree (kernel files and aos-watch are uncommitted, being edited by other lines).

Paths are under proto9/; K=spec/proc/kernel. "def?"=does the text say it is only a default / ours. Kind P/F/S/?.

|id|path:line|quote|today|change?|def?|kind|
|--|--|--|--|--|--|--|
|1|K/main.md:78; lib/proc/kernel/kernlib.py:22|"Kill it by force only if it has not ended after 5 seconds"; KILL_WAIT = 5|one stop grace for every proc (also sleep, shutdown, rm --kill)|not at all (no flag, env, registry field)|no: a spec rule in main|P|
|2|kernlib.py:23; K/impl.md:20|KERNEL_WAIT = 20; "has a `kernel/` folder … gets 20 seconds"|a sub-kernel gets 20 s whatever its depth or size|edit code|impl.md yes; spec says "up to the implementation"|P|
|3|K/main.md:41; kernlib.py:302|"The reply must finish within one second"; time.time() + 0.8|exec/start/wake answer in 1 s; "started" = alive then, .sock not guaranteed (main-detail.md:38)|not at all; no "wait until ready" option|no (0.8 is in impl.md:11)|P|
|4|K/main-restart.md:84-85|"kills all procs still running and records `sleeping`"; "automatically wakes those"|kernel stop kills all children; next start wakes all|per proc: kill before stopping. Else only registry off, which forgets every proc|no|P|
|5|K/exec.md:30; K/log.md:24; spec/proc/ns/kernel.md:15|"It cannot be changed after start."|env, --log, the set of --ns files fixed for a proc's life|new proc (exec --stopped --like, rename); list file contents reread|no|P|
|6|spec/proc/ns/kernel.md:33|"A proc shut in cannot see its managing kernel … whatever the list says"|a boxed proc cannot ask its kernel to start/list anything|give it the kernel domain, or outsider asks (:40)|no|S|
|7|spec/proc/ns/kernel.md:86|"Anyone reaching X's sock can request a proc that is not shut in"|who may ask = who can reach the sock; all verbs alike (kill, rm, exec); no caller check or hook|only by hiding the sock (ns) or own kernel|no|S/P|
|8|spec/proc/log.md:49-50; K/log.md:31; lib/base/aos_log.py:13|"exceeds 1 MiB, keep the last 64 KiB"; LOG_MAX, LOG_KEEP = 1 << 20, 64 << 10|one size; trimmed only before a start; older text dropped, no rotation|not at all (no log = the choice)|no|P|
|9|spec/proc/log.md:66; lib/base/aos_logfind.py:6|"last 20 lines … only the last 1 KiB"|`X log` output size; no argument|read the file|no|P|
|10|spec/proc/hook/main.md:94|"cannot run, let the action through"|fail-open for every blocking hook|not at all|no|P|
|11|spec/proc/hook/main.md:80-81|"A hook crash or timeout also counts as a block"; only `before_`|fail-closed on timeout; block only before|timeout: -t|no|P|
|12|spec/proc/hook/main-detail.md:28|"notify hooks of the same R form one queue"|one slow notify hook delays all later ones|-t only|no|P|
|13|lib/proc/hook/prochook.py:14; spec/proc/hook/impl.md:11|HOOK_TIMEOUT = 60|default hook timeout|-t per hook|yes|P|
|14|spec/webchat/main-send.md:116,122,74|"`send` never returns 3"; disconnect → "press stop on the page"; -t expiry → stop|a webchat call is synchronous: no submit-and-fetch-later; caller leaving or timing out stops a sent answer|-t length; .in/.out cannot cancel|no|P|
|15|spec/webchat/main-send.md:44-45; main-stage.md:22-34|"make the new conversation current only after an answer … delete the previous"|named caller = delete old, unnamed = keep|--keep per call|no|P|
|16|lib/webchat/wcbase.py:63-64|'limit': 300000, 'running': 1, 'timeout': 240, 'max_sessions': 8, 'gone': 10|webchat caps|conf file (queue.md:13,42: "configurable")|yes for queue/sessions|P|
|17|K/main-detail.md:25,27|"wait at most 10 seconds"; "do not kill it by force"|stop of an added proc (kernlib.py:420)|not at all|no|P|
|18|K/main-detail.md:45|"the proc does not count as started, and its instance (P, including the log) is not kept"|a failed exec erases its evidence (20 log lines returned, kernlib.py:26 TAIL)|use exec --stopped then start|no|P|
|19|lib/proc/kernel/aos-boot:36; aos-shutdown:37,166|WAIT = 15; WAIT = 30; ctl stop timeout=5|how long a tree may take up/down ("not killed", exit 1), same for any tree size (compare #2)|no option or env|no|P|
|20|lib/proc/watch/watchact.py:22-29|WAIT 5.0, MAIL_WAIT 30, RESEND_WAIT 600, KILL_WAIT 30.0, MAX_STARTS 8, TIMING, BUDGET|watch timing and restart budget|TIMING/BUDGET: policy file; tries capped at 8; other four: code|TIMING/BUDGET yes|P|
|21|lib/proc/watch/aos-watch:36-37,69-74,8|RESTART = ('on-failure', 'always', 'never'); not_woken "never started here"|three restart policies; restart "on-failure" default; only letters for hung/overdue/stalled/parked|per proc in policy; not_woken: not at all|yes (defaults)|P|
|22|K/main-detail-restart.md:27|"do not start a second one or kill the old one"|leftover process blocks start/kill/rm until a person stops it|not at all|no|S|
|23|spec/proc/updatable/main.md:22,16,51|"X does not start"; "A merge is never done by itself"; "There is no mask"|unreadable kept file = no start, no conversion; defaults follow only by hand|not at all|no|S (:22); P (:16,:51)|
|24|K/rename.md:17; K/srv.md:17|"only `stopped` and `sleeping`"; "Only one proc in the tree holds a role"|move needs a stop; no replicas of a service|staging entry may repeat a role|no|S / F|
|25|lib/base/aos_srv.py:6; K/impl.md:42|ROLES = ('eca-kernel', 'api-proxy', 'api-local')|a role name outside the three is refused|edit code (AOS_SRV moves only the folder)|srv.md:26 yes|P|
|26|lib/proc/ns/nsinner.py:11-15; spec/proc/ns/impl.md:15|NPROC = 256, FSIZE = 1 << 30, OOM_ADJ = 1000; "no network"|inner box of the model's shell tool: no net, one writable folder, these limits|not at all|impl.md: not required|P (limits, net) / S|
|27|spec/base/decl.md:131|"Each require and each executable check has 2000 ms"; SIGTERM, 0.5 s, SIGKILL|slow object "does not fit"|timeout_ms, stdin way only|no|P|
|28|spec/spec/writing-decl.md:63|"finishes within 10 s. It never names a model"|every spec test|no|no (author rule)|P|
|29|spec/other/peer/main.md:73,116,89,92|"The ship does not wait for an answer"; "cannot stop one letter"; hold ends at a limit; port agent cannot replace another's hold|send unless held; hold all or nothing; no approve-first|wait, hold_max (impl.md:53-54); per letter: not at all|numbers yes; rules no|P|
|30|lib/base/req/aos_serve.py:75-76,169|LINE_MAX = 4 << 20, LINE_WAIT = 60; s.listen(64)|server limits on a request's first line|SockLimits per socket in code; no setting|"ours"|?: safety cap, numbers free|
|31|lib/base/cmd/aos_quick.py:9; aos_data.py:115|WAIT = 2.0; timeout=10|how long help-type runs and tooldef reads may take|code|no|P|
|32|spec/proc/log.md:60|"What stays out of the log … conversation content"|no debug log with content, also webchat/main.md:44|not at all|no|?: privacy vs. diagnosis|

Related: any unsupported key stops the start (spec/proc/ns/main.md:133-141), and a bad shared ns.json stops every start (ns/kernel.md:77) (S). kernel `--env` refuses `~` values (exec.md:29) (P, small).

Already done well:
- spec/proc/kernel/impl.md:7 "another kernel may choose other signals, numbers, and checks" (also hook/impl.md:7)
- K/main-detail.md:44 "The kernel decides how soon an exit counts as exiting right after start."
- K/main.md:62 "Each kernel decides whether to accept a target that is not a unix path"; :84 subcommands "may take extra arguments"
- spec/base/req/main.md:100 "Whoever wants different behavior supports it and says so."
- lib/proc/watch/watchact.py:77 `{**TIMING, **timing}, {**BUDGET, **budget}`: named defaults, policy file overrides, restart is outside the kernel
- spec/webchat/main-queue.md:50 "by default, there is no limit"; main-send.md:71 "W's default, chosen by the implementation"
- spec/proc/log.md:41-43 "By default, open no log … Only if whoever requests startup asks"
- spec/spec/structure-impl.md:11,17: tuning defaults belong in impl, not in the spec blocks

Not read / [U]: most of spec/base and spec/spec (grep only); spec/proc/portable details, ns/impl.md beyond the grep; lib/proc/ns (except nsinner head), hook/prochook.py body, procview/aos-top, webchat code and userscript beyond constants, tool/peer code beyond constants. #12, #14 behaviour is from spec, code not checked [U].
