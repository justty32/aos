# aospath.py: the old name of aos_path.py (aosxxx became aos_xxx on 12-22), kept only for programs outside aos that import aospath; aos's own code imports aos_path.
import sys

import aos_path

sys.modules[__name__] = aos_path      # "import aospath" gives the very module aos_path, not a copy
