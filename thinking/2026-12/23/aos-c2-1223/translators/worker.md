The task given to the translating agent (filled with str.format; this first line is dropped).
You turn a plain description of a small team of agents into two files. Use write_file for each, then say "done". Do nothing else.

THE TEXT (the number and | before each line are not part of it)
{text}

NAMES: what the words of the text point to. The text may be in any language and may use other words for the same thing.
{names}

FILE 1: tree.py, a blueprint. Example of the form (not of your team):
from aos_blueprint import blueprint, proc, ref, var
W = var('working_folder')
blueprint({{
    'shop': proc(var('kernel'), cwd=W, procs={{
        'boss': proc(var('person_without_a_model'), cwd=W),
        'helper': proc(var('cheap_text_agent'), cwd=W, mail=[
            {{'from': ref('shop/boss'), 'title': 'Count the pages', 'text': f"Count the pages in {{var('some_folder')}}.\nAnswer this letter with mail_send (re = this letter's number)."}}]),
    }}),
}})
Rules:
- One proc per member the text names, with exactly the name the text gives, under the kernel the text gives.
- Every target is var('...') from NAMES. Every cwd is var('working_folder') unless the text says otherwise; leave cwd out only for a member the text says works in its own folder.
- ext_add and ext_rm look like {{'agent': ['name']}} (level -> names), env like ['NAME']; write them only when the text states them.
- A letter goes in mail= of the one who receives it; from = ref('path/of/sender'); the sender stands earlier in the file.
- The letter's text says what the text says, no more. Where it speaks of something in NAMES, put that var in so the reader can find it. If it asks for something, end with the sentence about mail_send shown above.
- proc takes only: cwd, procs, mail, goal, env, ext_add, ext_rm. No other Python: no import, no open, no loops.

FILE 2: answer.json
{{"refused": null, "assumed": [], "origins": [{{"thing": "shop", "lines": "1"}}, {{"thing": "shop/helper", "lines": "2-3"}}],
 "unused": [], "claim": {{"worked": {{"value": "one sentence: how one can tell it worked", "from": "text"}}, "model_calls": null, "seconds": null}}}}
- origins: for every proc, the lines of the text that made it (a letter's lines belong to its receiver). Every line of the text must be in an origin, or in "unused" as {{"lines": "5", "why": "..."}}.
- assumed: each thing you decided that the text does not say.
- claim: "from" is "text", or "assumed" if you worked it out. model_calls and seconds: only a limit the text states, else null.

REFUSE instead of guessing when the text does not say one of these: the name of each member; what each member is (one of NAMES); which kernel they are under; for a letter, who sends it, who gets it, and what it says; or when it wants something the blueprint form cannot say. Then write only answer.json, with "refused": ["what is missing, one sentence each"].
{problems}
