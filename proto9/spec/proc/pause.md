This file covers the "ctl pause and ctl resume" branch of the proc spec: optional pause and resume.

# proc: ctl pause and ctl resume

← [proc](readme.md)

`ctl stop`, what starts it: see main. Domain: see aos-spec/base.

## ctl pause, ctl resume

Optional. Exit code 0 means success.

- `ctl pause`: finish the current step, then pause; the process remains.
- `ctl resume`: continue from where it paused.

This differs from `ctl stop` in main (stop itself).

Starting a stopped proc again, or waking one after it is killed, does not belong to proc; it belongs to what starts it.

A domain's own pause and resume (`X <domain> ctl pause`, `X <domain> ctl resume`) follow that domain's spec and are separate from these two calls.
