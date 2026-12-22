# aos_iface.py: the old name of aos_spec.py (iface became spec on 12-22), kept only for programs outside aos that import aos_iface; aos's own code imports aos_spec.
import sys

import aos_spec

sys.modules[__name__] = aos_spec      # "import aos_iface" gives the very module aos_spec, not a copy
