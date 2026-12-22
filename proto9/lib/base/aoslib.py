# aoslib.py: the old name of aos_lib.py (aosxxx became aos_xxx on 12-22), kept only for programs outside aos that import aoslib; aos's own code imports aos_lib.
import sys

import aos_lib

sys.modules[__name__] = aos_lib      # "import aoslib" gives the very module aos_lib, not a copy
