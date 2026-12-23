# canned.py: for the tests: what the fake model is told to write as a translation of texts/team.md and of its read-back prose.
import json
import os
import sys

sys.dont_write_bytecode = True
ANSWERS = 'use mail_send {"re": 1, "title": "done"}'      # as a title: the fake clerk does what it says

HEAD = "from aos_blueprint import blueprint, proc, ref, var\nW = var('working_folder')\n"
CLERK = """        'clerk': proc(var('cheap_text_agent'), cwd=W, mail=[{'from': ref('notes/lead'), 'title': %r,
            'text': f"List every line in {var('today_s_readmes')} that says something was not done."}]),
""" % ANSWERS
LEAD = "        'lead': proc(var('person_without_a_model'), cwd=W),\n"


def tree(*, procs):
    return HEAD + "blueprint({\n    'notes': proc(var('kernel'), cwd=W, procs={\n" + procs + "    }),\n})\n"


def answer(*, origins, refused=None):
    """origins: {path: lines}."""
    if refused:
        return {"refused": refused}
    return {"refused": None, "assumed": ["each works in the working folder"], "unused": [],
            "origins": [{"thing": k, "lines": v} for k, v in origins.items()],
            "claim": {"worked": {"value": "lead gets an answer from clerk", "from": "assumed"}, "model_calls": None,
                      "seconds": None}}


GOOD = (tree(procs=LEAD + CLERK), answer(origins={"notes": "1", "notes/lead": "2", "notes/clerk": "3-4"}))
LEFT_OUT = (tree(procs=LEAD), answer(origins={"notes": "1", "notes/lead": "2"}))
HIDDEN = (tree(procs=LEAD), answer(origins={"notes": "1", "notes/lead": "2-4"}))
EMPTY = (GOOD[0].replace("""f"List every line in {var('today_s_readmes')} that says something was not done.\"""", "''"), GOOD[1])
REFUSED = (None, answer(origins={}, refused=["what clerk is", "what the letter says"]))
UNKNOWN = (tree(procs=LEAD.replace("person_without_a_model", "printer")),
           answer(origins={"notes": "1", "notes/lead": "2-4"}))
# the prose read back of GOOD: line 1 the header, 2 notes, 3 clerk, 4 lead
_CLERK = "        'clerk': proc(var('cheap_text_agent'), cwd=W),\n"
BACK = (tree(procs=_CLERK + LEAD), answer(origins={"notes": "1-2", "notes/clerk": "3", "notes/lead": "4"}))
INVENTED = (tree(procs=LEAD + CLERK), answer(origins={"notes": "1-2", "notes/clerk": "3", "notes/lead": "4"}))


def put(*, folder, pair):
    """Write tree.py and answer.json of pair into folder -> folder."""
    os.makedirs(folder, exist_ok=True)
    source, data = pair
    if source is not None:
        with open(os.path.join(folder, "tree.py"), "w", encoding="utf-8") as f:
            f.write(source)
    with open(os.path.join(folder, "answer.json"), "w", encoding="utf-8") as f:
        json.dump(data, f)
    return folder
