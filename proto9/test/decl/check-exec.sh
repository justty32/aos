# check-exec.sh tests executable checks in decl places: one required check per executable, folders walked in byte order, links, --test untouched.
fl() { printf 'fail\t%s\texit %s\t~\t%s' "$1" "$2" "$3"; }
t exec-file-pass 0 "$(ok decl)
$(sum fits y-xfile '1 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-xfile"
t exec-file-fail 1 "$(fl decl 5 why)
$(sum 'does not fit' y-xfail '0 passed, 1 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-xfail"
# folder: json read as json (even with x bit), c.txt not executable, dot-names skipped, subfolders in byte order, a failing exec stops no one
t exec-folder 1 "$(ok decl/a.json#/requires/0)
$(ok decl/b)
$(fl decl/bad 3 bad)
$(ok decl/d.json#/requires/0)
$(ok decl/sub/deeper/g)
$(ok decl/sub/e.json#/requires/0)
$(ok decl/sub/f)
$(ok decl.json#/requires/0)
$(sum 'does not fit' y-xdir '7 passed, 1 failed, 0 optional failed, 8 files, 0 bad')" '' K "$X" --spec "$F/y-xdir"
t exec-nonexec-ignored 1 "fail	-	bad file: no decl in $F/y-xnon
$(sum 'does not fit' y-xnon '0 passed, 0 failed, 0 optional failed, 0 files, 1 bad')" '' K "$X" --spec "$F/y-xnon"
t exec-timeout 1 "$(printf 'fail\tdecl\ttimeout 2000ms\t~\t')
$(sum 'does not fit' y-xtime '0 passed, 1 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-xtime"
t exec-no-start 1 "$(printf 'fail\tdecl\tnot run\t~\tcould not start')
$(sum 'does not fit' y-xstart '0 passed, 1 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-xstart"
t exec-all-places 0 "$(ok decl)
$(ok decl.json#/requires/0)
$(ok .decl/sub/y.json#/requires/0)
$(ok .decl/x)
$(ok .decl.json#/requires/0)
$(sum fits y-xall '5 passed, 0 failed, 0 optional failed, 5 files, 0 bad')" '' K "$X" --spec "$F/y-xall"
t exec-hidden-file 0 "$(ok .decl)
$(sum fits y-xhid '1 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-xhid"
# links: a link to an executable runs under its own name; a link to a folder and a dangling link are skipped; decl itself may link to a folder
t exec-links 0 "$(ok decl/lnk)
$(sum fits y-xlink '1 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-xlink"
t exec-decl-link 0 "$(ok decl/run)
$(sum fits y-xlink2 '1 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-xlink2"
# --test: only test/*.json at the top; executables and subfolders of test/ are not run
t exec-test-flag 0 "$(ok test/t.json#/requires/0)
$(sum fits y-xtest '1 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-xtest" --test
t exec-verbose-no-sent 0 "$(ok decl)
$(sum fits y-xfile '1 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-xfile" -v
