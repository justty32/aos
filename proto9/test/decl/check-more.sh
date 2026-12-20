# check-more.sh: the second half of check.sh (sourced by it): cycle, time limit, signal, --test, -v, usage errors, the reserved names, aos-inst on its own.
t cycle 0 "$(ok decl.json#/requires/0)
$(sum fits y-cyc/a '1 passed, 0 failed, 1 files, 0 bad')" '' C "$X" --spec "$F/y-cyc/a"
t timeout 1 "$(printf 'fail\tdecl.json#/requires/0\ttimeout 2000ms\t~\t')
$(sum 'does not fit' y-time '0 passed, 1 failed, 1 files, 0 bad')" '' C "$X" --spec "$F/y-time"
t signal-death 1 "$(printf 'fail\tdecl.json#/requires/0\texit 137\t~\t')
$(sum 'does not fit' y-kill '0 passed, 1 failed, 1 files, 0 bad')" '' C "$X" --spec "$F/y-kill"
# --test reads only test/*.json (not dot-files, not the four places); no test/ = no decl
t test-only 0 "$(ok test/t.json#/requires/0)
$(ok test/t.json#/requires/1)
$(sum fits y-test '2 passed, 0 failed, 1 files, 0 bad')" '' C "$X" --spec "$F/y-test" --test
t test-off 1 "$(printf 'fail\tdecl.json#/requires/0\texit 1\t~\t')
$(sum 'does not fit' y-test '0 passed, 1 failed, 1 files, 0 bad')" '' C "$X" --spec "$F/y-test"
t test-none 1 "fail	-	bad file: no decl in $F/y-pass
$(sum 'does not fit' y-pass '0 passed, 0 failed, 0 files, 1 bad')" '' C "$X" --spec "$F/y-pass" --test
# -v: the line sent, before its result
t verbose-shell 0 "sent	decl.json#/requires/0	\"true\"
$(ok decl.json#/requires/0)
sent	decl.json#/requires/1	\"echo \\\"q\\\";\"
$(ok decl.json#/requires/1)
$(sum fits y-v '2 passed, 0 failed, 1 files, 0 bad')" '' C "$X" --spec "$F/y-v" -v
t verbose-inst 0 "sent	decl.json#/requires/0	[\"true\",{\"\$env\":\"AOS_OBJ\"}]
$(ok decl.json#/requires/0)
sent	decl.json#/requires/1	{\"argv\":[\"true\"],\"timeout_ms\":10}
$(ok decl.json#/requires/1)
$(sum fits y-vinst '2 passed, 0 failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-vinst" -v
# exit code 2: usage errors, nothing on stdout
U='aos: usage: aos decl --check X --spec Y [--test] [-v]'
t usage-aos-decl-x 2 '' "$U" C "$X"
t usage-no-spec 2 '' "$U" C "$X" --spec
t usage-no-spec-opt 2 '' "$U" aos decl --check "$X"
t usage-two-x 2 '' "$U" C "$X" "$X" --spec "$F/y-pass"
t usage-no-check 2 '' "$U" aos decl "$X" --spec "$F/y-pass"
t usage-bad-option 2 '' "$U" C "$X" --spec "$F/y-pass" --bogus
t usage-program-no-spec 2 '' "aos-decl-check: --spec Y is required
usage: aos-decl-check X --spec Y [--test] [-v]" K "$X"
t usage-program-two-x 2 '' "aos-decl-check: need exactly one X
usage: aos-decl-check X --spec Y [--test] [-v]" K "$X" "$X" --spec "$F/y-pass"
# AOS_DECL_CHECKER and AOS_DECL_BUSY are set by the checker whatever the file's envs and the inst's envs say
t reserved-names 0 "$(ok decl/inst.json#/requires/0)
$(ok decl.json#/requires/0)
$(ok decl.json#/requires/1)
$(sum fits y-res '3 passed, 0 failed, 2 files, 0 bad')" '' C "$X" --spec "$F/y-res"
# aos-inst on its own: the code of the command passes through; 127 not found, 1 bad inst
inst() { printf '%s' "$1" | aos-inst; }
t inst-ok 0 '' '' inst '["true"]'
t inst-code 7 '' '' inst '["sh","-c","exit 7"]'
t inst-signal 137 '' '' inst '["sh","-c","kill -9 $$"]'
t inst-127 127 '' 'aos-inst: command not found: nosuchcmd-zz' inst '["nosuchcmd-zz"]'
t inst-bad 1 '' 'aos-inst: inst: argv must be a non-empty array' inst '{"argv":[]}'
t inst-not-json 1 '' 'aos-inst: bad JSON: Expecting value: line 1 column 1 (char 0)' inst 'nope'
t inst-env-path 0 '/q/sub/f' '' env Q=/q bash -c 'printf %s "{\"argv\":[\"printf\",\"%s\",{\"\$env\":\"Q\",\"\$path\":\"sub/f\"}]}" | aos-inst'
t inst-envs-join 0 'ab' '' inst '{"argv":["sh","-c","printf %s \"$K\""],"envs":{"K":["a","b"]}}'
t inst-stdin-null 0 '' '' bash -c 'printf %s "[\"sh\",\"-c\",\"test -z \\\"\$(cat)\\\"\"]" | aos-inst'
