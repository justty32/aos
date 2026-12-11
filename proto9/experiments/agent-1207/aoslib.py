# aoslib.py: the shared pieces of the agent-1207 prototype under one name -- since 12-09 (the 300-line limit) it only passes on the names of the modules below, so `import aoslib as L` and L.<name> work as before.
from aospath import AOS_DIR, AOS_BIN
from aosargs import *     # argparse that raises, words, rule 3a's line, error text (the last two from aoswire)
from aoslog import *     # a proc's log
from aoswire import *     # rule 3a's line, rule 6 trailer, error text
from aoswire import _JSON, _quoted
from aosreq import is_sock, is_fifo, unix_addr, addr_once
from aosmt import exec_target, exec_env, cannot_run_why, find_mt, runnable, MtppError
from aoscaller import *     # run_capture, req_capture, req_stream
from aosserve import *     # the server side of .sock
from aosdata import *     # find-a-file, role JSON, JSON Schema subset, tooldef
from aosdata import _type_ok
