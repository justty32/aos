#!/usr/bin/env python3
# ecaclaudehook.py: the Claude Code hook of an eca carrying claude -- three CLI events become aos events (hook.md).
# `ecaclaudehook.py X [a2a]`, the hook's JSON on stdin. SessionStart emits eca_session {"session", "source"} (+ "lost" when
# eca-llm or eca open marked that conversation as replacing a lost one, session.md). Stop and StopFailure mark the
# conversation as saved (X/eca/claude/said.json) and emit eca_stop (+ "error": true for StopFailure), except in a screen
# with eca-a2a (a2a: eca-a2a-hook emits it there). PostCompact emits eca_compacted {"trigger"}, keeps the summary while an
# X agent compact waits for it (compact.md details), and lets the next start record system anew (memory.md details).
# Every event carries "event" and "agent": X. Prints nothing and always exits 0 (a hook must never break the CLI); an
# event that cannot be emitted is dropped.
import json
import os
import sys

_L = os.path.dirname(os.path.realpath(__file__))      # up to the folder holding base/aospath.py (lib/; from the repo's experiments/: proto9/lib)
while _L != '/' and not os.path.isfile(os.path.join(_L, 'base', 'aospath.py')):
    _L = os.path.join(_L, 'lib') if os.path.isfile(os.path.join(_L, 'lib', 'base', 'aospath.py')) else os.path.dirname(_L)
sys.path.insert(0, os.path.join(_L, 'base'))
import aospath  # noqa: E402,F401


def main(argv):
    if not argv or not argv[0].startswith('/') or argv[1:] not in ([], ['a2a']):
        return
    root, a2a = argv[0], argv[1:] == ['a2a']
    p = json.loads(sys.stdin.read() or '{}')
    if not isinstance(p, dict):
        return
    ev, sid = p.get('hook_event_name'), p.get('session_id')
    import ecaclaude as C
    import ecaclaudellm as CL
    data = {'agent': root}
    if ev == 'SessionStart':
        data.update(session=sid, source=p.get('source'))
        lost = CL.mark(root, CL.LOST)
        if lost and lost.get('session') == sid:
            data['lost'] = lost.get('lost')
            C.drop(C.path(root, CL.LOST))
        name = 'eca_session'
    elif ev in ('Stop', 'StopFailure'):
        if isinstance(sid, str) and sid:
            C.write_json(C.path(root, CL.SAID), {'session': sid})
        if a2a:
            return
        if ev == 'StopFailure':
            data['error'] = True
        name = 'eca_stop'
    elif ev == 'PostCompact':
        data['trigger'] = p.get('trigger')
        if os.path.exists(C.path(root, CL.WAIT)):
            s = p.get('compact_summary')
            C.write_json(C.path(root, CL.COMPACTED), {'trigger': p.get('trigger'), 'summary': s if isinstance(s, str) else ''})
        C.drop(C.path(root, CL.SYSTEM))
        name = 'eca_compacted'
    else:
        return
    C.emit(root, name, dict(event=name, **data))


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except Exception:      # noqa: BLE001 -- the CLI must not see a failing hook
        pass
    sys.exit(0)
