# timerusage.py: the words of timer as plain tables -- its usage lines and the help rows of "agent timer" (aos-spec/agent/timer).
# TIMER_ROW is the "timer" row of the agent level; TIMER_ROWS one row a word of the timer level, in the order help prints
# them: (usage, sentence, [(argument usage, sentence), ...]). USAGE maps each word to its usage line (timercmds prints it).
TIMER_ROW = ('timer', 'calls run at set times: add, rm, ls')
TIMER_ROWS = [
    ('add [--name N] [-t S] [--missed once|skip] (--every D | --after D | --at T [--every D]) -- <target> [argv...]',
     'a new timer; prints its name', [
         ('--name N', 'its name (letters, digits, _ and -); else t1, t2, ...'),
         ('-t S', 'a run may take at most S seconds (60); then it is ended and counts as failed'),
         ('--missed once|skip', 'runs missed while the agent was stopped: made up once (the default), or not'),
         ('--every D', 'every D from now on: seconds, or with s, m, h, d (90, 10m, 1d)'),
         ('--after D', 'once, D from now'),
         ('--at T', 'once at T (09:00, or ISO 8601 with no blanks); with --every D, every D from T on'),
         ('-- <target> [argv...]', 'what is run: an absolute path or a $AOS_X word, then its arguments'),
         ('stdin', 'read to its end, kept and given to each run (none: < /dev/null)')]),
    ('rm <name>', "take a timer out (one of the source's stays out at later starts)"),
    ('ls [-j]', 'the timers, one a line')]
USAGE = {row[0].split()[0]: row[0] for row in TIMER_ROWS}      # word -> its usage line, in the order written
