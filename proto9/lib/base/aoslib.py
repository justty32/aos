# aoslib.py: the shared pieces of the agent programs under one name: it only passes on the names of the modules
# below, so `import aoslib as L` and L.<name> work everywhere.
from aospath import AOS_DIR, AOS_BIN, HomeUnset, home_fold, home_unfold
from aosargs import *     # argparse that raises, words, the first line, error text (the last two from aoswire)
from aoslog import *     # a proc's log
from aoswire import *     # the first line, the closing frame, error text
from aoswire import _JSON, _quoted
from aosreq import is_sock, is_fifo, unix_addr, addr_once
from aosmt import exec_target, exec_env, cannot_run_why, find_mt, runnable, MtppError
from aoscaller import *     # run_capture, req_capture, req_stream
from aosserve import *     # the server side of .sock
from aoshelp import HELP, HELP_ROW, help_text, word_of, unknown_word, answer_help, action_help, help_at, source_row     # `help` at a level, and a word it does not know
from aosdata import *     # find-a-file, role JSON, JSON Schema subset, tooldef
from aosdata import _type_ok
