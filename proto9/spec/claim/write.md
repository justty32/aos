This page defines how a variable states the way concurrent writers share it.

# claim: how a variable is written

← [claim](readme.md)

A variable is an object at a path (aos-spec/base ref.md). When several writers may write it at the same time, the variable states how in its own claim. The writers do not choose.

This spec does not define the form of a version, how a loan is granted or ended, how a merge rule is named, rules for readers, or any check that writers keep to the mode.

## Write mode

The optional key `write_mode` in a variable's self-claim is `owner`, `compare`, or `merge`. An absent key means `owner`. One variable has one mode.

## Mode owner

One owner writes. Another writer writes only on a loan from the owner, which works as a lock. A loan has a time limit.

Each write carries the version given with the loan. A write whose version is older than the variable's current version is refused, so a writer whose loan runs out cannot overwrite a newer value.

## Mode compare

A writer names the version it read. The write takes effect only if that version is still current. Otherwise the writer reads again and decides again. This is compare-and-swap.

## Mode merge

Writers write apart. Their results are merged by the rule the variable names. What cannot be merged is handed up to the caller, as an `incomparable` answer is (aos-spec/cost/type).
