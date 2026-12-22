# aos_lib.py: the shared pieces of the agent programs under one name: it only passes on the names of the modules
# below, so `import aos_lib as L` and L.<name> work everywhere.
from aos_path import AOS_DIR, AOS_BIN, HomeUnset, home_fold, home_unfold
from aos_args import *     # argparse that raises, words, the first line, error text (the last two from aos_wire)
from aos_log import *     # a proc's log
from aos_wire import *     # the first line, the closing frame, error text
from aos_wire import _JSON, _quoted
from aos_req import is_sock, is_fifo, unix_addr, addr_once
from aos_mt import exec_target, exec_env, cannot_run_why, find_mt, runnable, MtppError
from aos_caller import *     # run_capture, req_capture, req_stream
from aos_serve import *     # the server side of .sock
from aos_help import HELP, HELP_ROW, help_text, word_of, unknown_word, answer_help, action_help, help_at, source_row     # `help` at a level, and a word it does not know
from aos_data import *     # find-a-file, role JSON, JSON Schema subset, tooldef
from aos_data import _type_ok
