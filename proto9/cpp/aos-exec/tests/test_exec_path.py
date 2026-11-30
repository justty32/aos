# Check the path aos-exec execs an executable entry by (second review 11-30): scripts get the absolute given path as $0 (as before eed3eecd5), ELF argv[0] stays ./NAME, and ./NAME is only the fallback when the given path does not lead to the same file.
import os
from pathlib import Path
import resource
import shutil
import subprocess
import sys

from common import BIN, ENV, TmpCase

# $0 and whether it still opens the same file after a cd elsewhere
ZERO = '#!/bin/sh\ncd /; echo "self=$0"; cat "$0" >/dev/null 2>&1 && echo reread-ok || echo reread-bad\n# zero\n'


class ScriptPath(TmpCase):
    """M-new (review 2, 11-30): #! and no-#! scripts get the absolute entry path, not ./NAME."""
    prefix = 'aos-exec-execpath-'

    def test_shell_dollar0_is_absolute(self):
        self.put('e/_entry', '#!/bin/sh\necho "self=$0" "dir=$(dirname "$0")"\n', True)
        self.assertEqual(self.run_('e'), (0, 'self=%s/e/_entry dir=%s/e' % (self.d, self.d), ''))

    def test_no_shebang_script_dollar0_is_absolute(self):
        self.put('e/_entry', 'echo "self=$0"\n', True)   # +x, not JSON, no #!: execvp falls back to /bin/sh FILE
        self.assertEqual(self.run_('e'), (0, 'self=%s/e/_entry' % self.d, ''))

    def test_python_argv0_is_absolute(self):
        self.put('e/py', '#!%s\nimport sys\nprint("argv0", sys.argv[0])\n' % sys.executable, True)
        self.assertEqual(self.run_('e/py'), (0, 'argv0 %s/e/py' % self.d, ''))

    def test_cmdline_names_the_entry(self):
        self.put('e/ps', '#!/bin/sh\ntr "\\0" " " < /proc/$$/cmdline\n', True)
        code, out, err = self.run_('e/ps', 'x')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out, '/bin/sh %s/e/ps x' % self.d)

    def test_script_that_cds_then_rereads_itself(self):
        self.put('e/_entry', ZERO, True)
        self.assertEqual(self.run_('e'), (0, 'self=%s/e/_entry\nreread-ok' % self.d, ''))

    def test_relative_xxx_gets_absolute_dollar0(self):
        self.put('e/_entry', ZERO, True)
        self.assertEqual(self.run_('./e/../e'), (0, 'self=%s/e/_entry\nreread-ok' % self.d, ''))

    def test_symlinked_entry_gets_the_link_path(self):
        # the rule since eed3eecd5: the link's folder, the link's path (before eed3eecd5: the target's real path)
        self.put('real/t', ZERO, True)
        (self.d / 'p').mkdir()
        (self.d / 'p' / '_entry').symlink_to(self.d / 'real' / 't')
        self.assertEqual(self.run_('p'), (0, 'self=%s/p/_entry\nreread-ok' % self.d, ''))

    def test_elf_argv0_stays_dot_slash_name(self):
        sh = os.path.realpath('/bin/sh')
        with open(sh, 'rb') as f:
            if f.read(4) != b'\x7fELF':
                self.skipTest('/bin/sh is not ELF')
        (self.d / 'e').mkdir()
        shutil.copy(sh, self.d / 'e' / '_entry')
        code, out, err = self.run_('e', '-c', 'tr "\\0" " " < /proc/$$/cmdline')
        self.assertEqual((code, err), (0, ''))
        self.assertTrue(out.startswith('./_entry -c '), out)

    def test_own_proc_self_cwd_falls_back_to_dot_slash(self):
        # /proc/self/cwd/p/_entry means p/p/_entry once aos-exec is in p: not the same file, so ./_entry
        self.put('p/_entry', ZERO + '# outer\n', True)
        self.put('p/p/_entry', '#!/bin/sh\necho NESTED\n', True)
        self.assertEqual(self.run_('/proc/self/cwd/p'), (0, 'self=./_entry\nreread-bad', ''))
        # reread-bad: ./_entry after cd / is gone; the entry has to use $AOS_CD or not cd (documented)

    def test_args_and_argv_arrays_unchanged(self):
        self.put('tools/stamp/_entry', '#!/bin/sh\necho "stamp=$0" "$@"\n', True)
        self.put('a.json', ['tools/stamp', 'q'])   # argv[0] with / that is a folder: aos-exec inserted, found on PATH
        self.assertEqual(self.run_('a.json', 'r'), (0, 'stamp=%s/tools/stamp/_entry q r' % self.d, ''))
        self.put('tools/s.sh', '#!/bin/sh\necho "s=$0" "$@"\n', True)
        self.put('b.json', ['tools/s.sh', 'q'])     # argv arrays exec argv[0] as written (relative to the entry's folder)
        self.assertEqual(self.run_('b.json'), (0, 's=tools/s.sh q', ''))


def _nofile(n):
    return lambda: resource.setrlimit(resource.RLIMIT_NOFILE, (n, n))


class FewFds(TmpCase):
    """L-a (review 2): folder fds no longer needed are closed, so a low ulimit -n does not cap the depth."""
    prefix = 'aos-exec-fds-'

    def run_lim(self, n, *argv):
        p = subprocess.run([BIN, *argv], cwd=self.d, env=ENV, capture_output=True, text=True, timeout=30,
                           preexec_fn=_nofile(n))
        return p.returncode, p.stdout.strip(), p.stderr.strip()

    def test_deep_folders_at_low_ulimit(self):
        d = self.d / 'top'
        for _ in range(120):   # each _entry is a folder: walk 120 levels down
            d = d / '_entry'
        d.mkdir(parents=True)
        (d / '_entry').write_text('#!/bin/sh\necho deep\n')
        (d / '_entry').chmod(0o755)
        self.assertEqual(self.run_lim(32, 'top'), (0, 'deep', ''))

    def test_many_redirects_at_low_ulimit(self):
        for i in range(60):
            self.put('r%d/_entry' % i, '"../r%d"' % (i + 1))
        self.put('r60/_entry', ['echo', 'end'])
        self.assertEqual(self.run_lim(24, 'r0'), (0, 'end', ''))

    def test_open_error_reports_errno(self):
        (self.d / 'priv').mkdir()
        (self.d / 'priv' / 'in').mkdir()
        (self.d / 'priv').chmod(0)
        self.addCleanup((self.d / 'priv').chmod, 0o755)
        code, out, err = self.run_('priv/in')
        self.assertEqual((code, out), (1, ''))
        self.assertIn('EntryMissing', err)
        self.assertIn('Permission denied', err)
