"""aostool: the old name of aos_tool (aosxxx became aos_xxx on 12-22), kept only for programs outside aos that import aostool; aos's own code imports aos_tool."""
import os

__path__ = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'aos_tool')]      # aostool.<m> is aos_tool/<m>.py
