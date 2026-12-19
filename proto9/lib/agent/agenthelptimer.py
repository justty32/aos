# agenthelptimer.py: the timer's help rows: the "timer" row of the agent level, the rows of the agent timer level, and its add flags.
# "agent timer" in aos-spec/agent/timer. agenthelpagent puts TIMER_ROW and TIMER_ROWS in their places in the agent
# domain's table, so help prints them where it always has.
TIMER_FLAGS = [('--name N', 'its name (letters, digits, _ and -); else t1, t2, ...'),
               ('-t S', 'a run may take at most S seconds (60); then it is ended and counts as failed'),
               ('--missed once|skip', 'runs missed while the agent was stopped: made up once (the default), or not'),
               ('--every D', 'every D from now on: seconds, or with s, m, h, d (90, 10m, 1d)'),
               ('--after D', 'once, D from now'),
               ('--at T', 'once at T (09:00, or ISO 8601 with no blanks); with --every D, every D from T on'),
               ('-- <target> [argv...]', 'what is run: an absolute path or a $AOS_X word, then its arguments'),
               ('stdin', 'kept and given to each run')]
TIMER_ROW = ('timer', 'calls run at set times: add, rm, ls')      # its row in the agent level
TIMER_ROWS = [('add [--name N] [-t S] [--missed once|skip] (--every D | --after D | --at T [--every D]) -- <target> '
               '[argv...]', 'a new timer; prints its name', TIMER_FLAGS),
              ('rm <name>', 'take a timer out'),
              ('ls [-j]', 'the timers, one a line')]      # the agent timer level
