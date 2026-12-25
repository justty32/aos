# extdom.py: ext on its own, apart from agents: one level's list of what the level under it carries (ext ls, add, rm, help).
# "ext" in aos-spec/base/ext. Every level may have an ext: X ext (the domains on X side by side: agent, eca, kernel),
# X agent ext (goal, compact, ...), X eca ext (eca-a2a). Here: ExtList = ExtBase (extdomlist.py: the list, add, rm) + the
# words and the socket. The register (meta.json a level) is extdomreg.py, a source folder's list extdomsrc.py; the names
# moved there are re-imported so callers still reach them as extdom.<name>. It knows nothing of agents; the plain kernel uses it too.
import os

import aos_lib as L
from extdomlist import ExtBase
from extdomreg import KEYS, carried, enlist, first_doc, meta_path, names_of, offer, read_meta, unknown, write_json, write_meta   # moved to extdomreg
from extdomsrc import DEFAULT, read_ext      # moved to extdomsrc

USAGE = ('ext ls | ext add <name> | ext rm <name>   (what the level under it carries; add takes one on now and registers it, '
         'rm takes one off now and registers that)')
HELP = [('ls', 'what this level carries, one a line'), ('add <name>', 'take one on now and register it'),
        ('rm <name>', 'take one off now and register that'), L.HELP_ROW]      # "help" in aos-spec/base/call


class ExtList(ExtBase):
    """One level's list: ExtBase (its parameters are described there) with the words ls, add, rm, help and a socket."""

    def help_rows(self):
        """HELP; where no name can be taken on (a kernel's list) the same rows, saying that nothing goes on or off there."""
        if self.known:
            return HELP
        no = f'nothing can be taken on or off here: this level carries {", ".join(self.names()) or "nothing"} and nothing else'
        return [(u, no if u.split()[0] in ('add', 'rm') else s) for u, s in HELP]

    def call(self, argv, out):
        """ls | add <name> | rm <name> (argv after "ext")."""
        try:
            if argv == ['ls']:
                out.write(''.join(n + '\n' for n in self.names()))
                return 0
            rc = L.help_at(argv, self.help_rows(), out, 'ext')      # "help" in aos-spec/base/call
            if rc is not None:
                return rc
            if len(argv) == 2 and argv[0] in ('add', 'rm'):
                rc, text = (self.add if argv[0] == 'add' else self.rm)(argv[1])
                out.write(L.err_text(text) if rc else text + '\n')
                return rc
            raise L.UsageError(f'usage: {self.level + " " if self.level != "X" else ""}{USAGE}')
        finally:
            if self.after:
                self.after()

    def serve(self, root, name):
        """root/ext/.sock (argv after "ext"), so "X/ext ls" is a cut too ("Each level manages its own" in aos-spec/base/ext). -> the server."""
        d = os.path.join(root, 'ext')
        os.makedirs(d, exist_ok=True)
        return L.serve(os.path.join(d, '.sock'), lambda argv, stdin, out: self.call(argv, out), name)
