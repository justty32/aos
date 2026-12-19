# ecakhelp.py: the words of the eca kernel's help -- its rows (help prints them, the declaration K/.decl/ is made of them).
# "help" in aos-spec/base/call; the take entry's fields (stdout, exit, changes, cost) as "The source folder and command" in
# aos-spec/agent/eca/kernel/impl; the fields help does not print ride in each row's 4th element (aoshelp, aosdeclw).
from aoshelp import HELP_ROW
from ecaklimit import HELP_ROWS

SPEC = 'aos-spec/agent/eca/kernel'
FROM_ROW = ('--from <name>', 'who asks: X\'s root (kept in queue, the log and the ledger; a limit\'s "who" matches it)')
NUMBER = ('<number>', 'its number in queue')
SLOT_OUT = {'type': 'text', 'last': 'slot <number> <key>, written when the slot is given'}
HOLD = ('stdin', 'after the slot line: one line "scope <cgroup path>", the scope its CLI runs in, where it is measured')

HELP = [
    ('take <cli> [--nowait] [--again] [--how turn|screen] [--from <name>]',
     'hold one slot for a CLI of this kind until the connection closes', [
         ('<cli>', 'the kind of CLI: claude, codex, pi, agy (one lowercase word; a limit\'s "cli" matches it)'),
         ('--nowait', 'when it would have to wait, answer 1 at once instead'),
         ('--again', 'its CLI runs already (the eca kernel started again): always given, even over a limit'),
         ('--how turn|screen', 'a turn off screen (the default) or a screen'), FROM_ROW, HOLD],
     {'stdout': SLOT_OUT, 'exit': {'1': 'no slot now (--nowait), stopping, or a broken table',
                                   '5': 'blocked by a limit, or dropped'},
      'changes': True, 'cost': {'sec': None}, 'spec': f'"take" in {SPEC}'}),
    ('adopt <number> <key>', 'hold a slot another connection took; that connection then ends (0) without returning it', [
        NUMBER, ('<key>', 'the key take answered with that number'), HOLD],
     {'stdout': SLOT_OUT, 'exit': {'1': 'no such slot held, a wrong key, or stopping'}, 'changes': True,
      'spec': f'"adopt" in {SPEC}'}),
    ('queue', 'list the slots held and the callers waiting: number, state (held, orphan, waiting), seconds, cli, how, '
              'from, memory bytes, cpu seconds; the first line the totals', (), {'changes': False}),
    ('status', 'the eca kernel\'s own status: idle, busy, stopping', (), {'changes': False}),
    ('limit', 'the limit table (limits.json): ls, set'),
    ('move_to <number> [<position>] [--from <name>]', 'move a waiting caller to that place among the waiting', [
        NUMBER, ('<position>', '0 (the default) first, 1 second, ...; -1 last, -2 the one before; out of range: the '
                               'nearest end'), FROM_ROW]),
    ('drop <number> [<reason>...] [--from <name>]', 'drop one waiting caller: it gets 5 with the reason (a held slot is '
                                                    'not dropped: it is returned when its CLI ends)', [
        NUMBER, ('<reason>', 'one short sentence; its caller reads it'), FROM_ROW]),
    HELP_ROW]
LIMIT_HELP = [HELP_ROWS[0], (HELP_ROWS[1][0] + ' [--from <name>]', HELP_ROWS[1][1], [FROM_ROW]), HELP_ROW]
# the levels help walks down from "eca-kernel"; help and the declaration (aos-spec/base/decl) read this one table
LEVELS = {('eca-kernel',): HELP, ('eca-kernel', 'limit'): LIMIT_HELP}
USAGE = ('usage: eca-kernel take <cli> [--nowait] [--again] [--how turn|screen] [--from <name>] | adopt <number> <key> | '
         'queue | status | limit ls | limit set <number> <max> [--from <name>] | move_to <number> [<position>] '
         '[--from <name>] | drop <number> [<reason>...] [--from <name>] | help')
