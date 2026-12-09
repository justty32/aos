# aoslib.py: the shared pieces of the agent-1207 prototype under one name -- since 12-09 (the 300-line limit) it only passes on the names of the seven modules below, so `import aoslib as L` and L.<name> work as before.
from aosargs import *     # argparse that raises, words, rule 3a's line, error text
from aosargs import _JSON, _quoted
from aoslog import *     # a proc's log
from aosfind import *     # rules 2-5: which way a root is called, rule 4 lookup
from aosfind import _name_ok, _there
from aostrail import *     # rule 6 trailer, .in/.out
from aostrail import _read1, _read_file
from aoscaller import *     # call_stream, call_capture
from aosserve import *     # the server side of .sock
from aosdata import *     # find-a-file, role JSON, JSON Schema subset, tooldef
from aosdata import _type_ok
