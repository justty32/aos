# aospath.py: finds the aos folder (proto9/aos) that sits next to this prototype and puts it on sys.path; imports nothing of ours.
import os, sys

_HERE = os.path.dirname(os.path.realpath(__file__))
AOS_DIR = None
for _rel in ('../aos', '../../aos'):
    _d = os.path.abspath(os.path.join(_HERE, _rel))
    if os.path.isfile(os.path.join(_d, 'aoswire.py')):
        AOS_DIR = _d
        break
if AOS_DIR is None:
    raise ImportError('aospath: no aos folder next to this prototype (../aos or ../../aos)')
if AOS_DIR not in sys.path:
    sys.path.insert(1, AOS_DIR)
AOS_BIN = os.path.join(AOS_DIR, 'aos')
