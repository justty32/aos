#!/usr/bin/env bash
# check-policy.sh: dry run of the three policy files (repo-aos, alt, guanyu) against the live kernels; sends nothing and changes nothing.
D=$(dirname "$(realpath "$0")")
R=/home/guanyu/aos/run/root
T=$(mktemp -d)
look() {   # look KERNEL POLICY: one pass without --act, with a state file of its own
  env -i HOME="$HOME" PATH="$PATH" AOS_HOME="$HOME/aos/home" "$HOME/aos/home/bin/aos-watch" "$R/kernel/procs/$1" "$2" --state "$T/s" </dev/null
  echo "exit $?"
}
look repo-aos "$D/repo-aos.json"
look repo-aos "$D/alt.json"
look guanyu "$D/../watch-agents-1223/guanyu.json"
rmdir "$T"
