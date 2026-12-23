"""control team: the three nodes of ~/aos/scratch/live-steps-1223/blueprint/trial.py under the ids notes, lead and clerk, with the letter reworded to ask what texts/team.md asks."""
from aos_blueprint import blueprint, proc, ref, var

WORK = var('working_folder')
JOB = f"""List every line in today's READMEs that says something was not done.
The READMEs are the files in {var('today_s_readmes')}.
Answer this letter with mail_send (re = this letter's number)."""

blueprint({
    'notes': proc(var('kernel'), cwd=WORK, procs={
        'lead': proc(var('person_without_a_model'), cwd=WORK),
        'clerk': proc(var('cheap_text_agent'), cwd=WORK,
                      mail=[{'from': ref('notes/lead'), 'title': 'List what was not done', 'text': JOB}]),
    }),
})
