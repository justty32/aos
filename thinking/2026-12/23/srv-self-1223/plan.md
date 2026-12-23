Plan of srv-self-1223: steps, files and the tests that must pass, one commit each.

# Plan

← [README](README.md)｜[design](design.md)

1. **Default tree**: reproduce (fake HOME), then `wf/tools/aos_refs_scan.py`, tests in `proto9/test/tidy/refs_args.sh`.
2. **Kernel**: `kernsrv.py`; hooks in `kernlib.py` (launch, mark_ended, watch, load), `kerncalls.py` (`srv`, `rm --kill`, `ls -j`, help), `kernrename.py`, `kernreg.py` (kept key, check); `aos_srv.py` (`ROLES`, `top_of`). Test `proto9/test/misc/p-srv-self.sh`, each case asserting the link on disk and `ls -j`:
   call on a running proc; on a stopped one; kill; start; sleep/wake; `ctl stop`; kill -9 of the service; kill -9 of the kernel with the service alive (link stays, taken back) and with it dead (link gone once the kernel is up); nested kernel and its service both killed with the nested one left stopped, then the top restarted; the nested kernel killed, its service killed a while later, nothing restarted (link gone in 5 s, by T); a proc dying right after its start; a role held by a stopped proc of another kernel; a bad `$AOS_SRV`, an unwritable folder (start and end still work); unapproved name; hand-made link elsewhere, to the same proc, leading nowhere; not a link; registry off; rename; `rm --kill`; a root inside an instance stays its own top; no role, no link touched; orderly stop and start of the whole tree.
3. **Spec**: `srv.md`, `test/srv.{json,sh}`, the pages of 3edc6da7a, handbook `kernel.md`.
4. **Tools**: `aos-srv`, `aos-mv`, messages of `aos-top -q` and `spec-zh`, recipes (`install/docs/05-eca-kernel`, `tool/llm`), `dev-env/09`; tests in `proto9/test/tidy/`.
5. **runbook.md** for alt; cold read; fixes.
