# mv_args.sh: part of mv.sh: option values that are empty, start with "-" or make no sense are refused before anything is touched.
for o in --root --outside --also --staging-name; do
  refused "empty$o" "$o got \"\"" M "$o" '' --stop "$P/d" "$N/d3"
  refused "dash$o" "$o got \"--dry\"" M "$o=--dry" --stop "$P/d" "$N/d3"
done
refused env-empty 'has no "="' M --env '' --stop "$P/d" "$N/d3"
for v in nan inf -1; do
  refused "margin-$v" '--timer-margin got' M "--timer-margin=$v" --stop "$P/d" "$N/d3"
  refused "wait-$v" '--wait got' M "--wait=$v" --stop "$P/d" "$N/d3"
done
for v in AOS_HOME AOS_REFS AOS_REFS_ROOT AOS_REFS_OUTSIDE; do
  refused "env-$v" "$v is set but empty" env "$v=" bash -c '"$@" 2>&1' x "$MV" --stop "$P/d" "$N/d3"
done
refused root-missing 'aos-refs refuses: .*no tree at' M --root "$W/nowhere" --stop "$P/d" "$N/d3"
