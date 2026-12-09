# Check that aos-exec opens, cds into and execs the entry by the path it was given (no realpath, 11-30): /proc/<pid>/cwd/... of a process in another mount namespace, symlinked folders, and loop detection through aliases.
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

from common import BIN as BIN_, ENV as ENV_, TmpCase

SHOW = '#!/bin/sh\necho "$(cat ./marker)" "$@" "CF=$AOS_CF" "CD=$AOS_CD"\n'

# The helper: a new user+mount namespace with a tmpfs over MNT; it makes MNT/k, cds there and sleeps.
# From outside, /proc/<pid>/cwd reaches MNT/k inside the tmpfs, while readlink gives MNT/k, which outside is the
# plain (empty, or decoy) folder under the tmpfs.
HELPER = 'set -e; mount -t tmpfs none "$1"; mkdir "$1/k"; cd "$1/k"; echo ready; exec sleep 600'


def can_unshare():
    if shutil.which('unshare') is None:
        return False
    p = subprocess.run(['unshare', '-Urm', 'true'], capture_output=True)
    return p.returncode == 0


@unittest.skipUnless(can_unshare(), 'needs unshare -Urm (unprivileged user namespaces)')
class ProcCwd(TmpCase):
    """The entry sits in another process's mount namespace and is reached through /proc/<pid>/cwd."""
    prefix = 'aos-exec-proccwd-'
    decoy = False   # True = the caller has its own files at the same path (the readlink'd one)

    def setUp(self):
        super().setUp()
        mnt = self.d / 'inner'
        mnt.mkdir()
        if self.decoy:   # what the old realpath rule ran instead (kernel-exec-1129 check 3c)
            self.put('inner/k/prog/_entry', '#!/bin/sh\necho DECOY "$@"\n', True)
            self.put('inner/k/prog/marker', 'DECOY')
        self.helper = subprocess.Popen(['unshare', '-Urm', 'sh', '-c', HELPER, 'sh', str(mnt)],
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(self.stop)
        line = self.helper.stdout.readline().strip()
        if line != 'ready':
            self.fail('helper did not start: %r %r' % (line, self.helper.stderr.read()))
        self.k = '/proc/%d/cwd' % self.helper.pid
        self.inner_path = os.readlink(self.k)
        self.assertEqual(self.inner_path, str(mnt / 'k'))
        self.inside('prog/_entry', SHOW, True)
        self.inside('prog/marker', 'inner')
        self.inside('json/_entry', ['/bin/sh', {'$ref': '#/3'}, {'$ref': 'cmd.json#/c'}, '-c'])
        self.inside('json/cmd.json', {'c': 'echo "$(cat ./marker)" "$@" "CF=$AOS_CF" "CD=$AOS_CD"'})
        self.inside('json/marker', 'inner-json')
        self.inside('redir/_entry', '"../prog"')
        # $0 test (review 2): prints $0 and whether $0 still opens this very file from the entry's cwd
        self.inside('zero/_entry', '#!/bin/sh\necho "self=$0"; grep -q inner-zero "$0" && echo reread-ok || echo reread-bad\n# inner-zero\n', True)
        if self.decoy:
            self.put('inner/k/zero/_entry', '#!/bin/sh\necho DECOY\n# decoy-zero\n', True)

    def stop(self):
        self.helper.kill()   # our own child only
        self.helper.wait()
        self.helper.stdout.close()
        self.helper.stderr.close()

    def inside(self, name, text, x=False):
        """Write a file into the helper's folder (through /proc/<pid>/cwd)."""
        p = Path(self.k) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text if isinstance(text, str) else json.dumps(text))
        p.chmod(0o755 if x else 0o644)

    def test_folder(self):
        code, out, err = self.run_(self.k + '/prog', 'a')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out, 'inner a CF=%s/prog/_entry CD=%s/prog' % (self.k, self.k))

    def test_file(self):
        code, out, err = self.run_(self.k + '/prog/_entry', 'b')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out, 'inner b CF=%s/prog/_entry CD=%s/prog' % (self.k, self.k))

    def test_relative_from_the_magic_link(self):
        # relative XXX counts from the caller's cwd; the caller stands in a host folder that has a link to /proc/<pid>/cwd
        os.symlink(self.k, self.d / 'here')
        code, out, err = self.run_('here/prog', 'c')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out, 'inner c CF=%s/here/prog/_entry CD=%s/here/prog' % (self.d, self.d))

    def test_json_argv_with_refs(self):
        code, out, err = self.run_(self.k + '/json', 'd')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out, 'inner-json d CF=%s/json/_entry CD=%s/json' % (self.k, self.k))

    def test_redirect_up_and_back(self):
        code, out, err = self.run_(self.k + '/redir', 'e')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out, 'inner e CF=%s/prog/_entry CD=%s/prog' % (self.k, self.k))

    def test_relative_xxx_from_a_cwd_inside(self):
        # M2 (review 11-30): the caller stands in the helper's folder (cd /proc/<pid>/cwd); getcwd() there gives the
        # helper's path string, which on this side is the empty or decoy folder. The lookup must go through the real cwd.
        # AOS_CF/AOS_CD are the getcwd string joined (display only, documented).
        for spec in ('prog', './prog/_entry'):
            with self.subTest(spec=spec):
                code, out, err = self.run_(spec, 'g', cwd=self.k)
                self.assertEqual((code, err), (0, ''))
                self.assertEqual(out, 'inner g CF=%s/prog/_entry CD=%s/prog' % (self.inner_path, self.inner_path))

    def test_relative_redirect_from_a_cwd_inside(self):
        # AOS_WS given: the default workspace (the caller's cwd) is the getcwd string too, which the next hop
        # checks again and which on this side is the empty or decoy folder (not fixed, see README)
        code, out, err = self.run_('redir', 'h', cwd=self.k, extra={'AOS_WS': str(self.d)})
        self.assertEqual((code, err), (0, ''))
        self.assertTrue(out.startswith('inner h CF='), out)

    def test_dollar0_through_the_magic_link(self):
        # review 2 (11-30): given /proc/<pid>/cwd/... the string leads to the same file from here: $0 is that string
        self.assertEqual(self.run_(self.k + '/zero'), (0, 'self=%s/zero/_entry\nreread-ok' % self.k, ''))
        # standing inside (M2): the getcwd string is not the same file from here, so ./_entry; either way the right
        # file runs and $0 opens it from the entry's cwd
        self.assertEqual(self.run_('zero', cwd=self.k), (0, 'self=./_entry\nreread-ok', ''))

    def test_relative_redirect_from_a_cwd_inside_default_ws(self):
        # L-b (review 2): no AOS_WS; the default workspace (the caller's cwd) was checked again by the next hop through
        # its getcwd string (WsMissing here, or a decoy). Now it is checked through the cwd itself; the exported
        # AOS_WS is still the getcwd string (cannot name the other namespace's folder from here; README)
        code, out, err = self.run_('redir', 'h', cwd=self.k)
        self.assertEqual((code, err), (0, ''))
        self.assertTrue(out.startswith('inner h CF='), out)

    def test_ref_dotdot_right_below_the_magic_link(self):
        # {"$ref": "../x"} in a file right below /proc/<pid>/cwd: .. is the parent inside the helper's namespace
        # (until this fix the $ref text was folded to /proc/<pid>/x.json)
        Path(self.k, '..', 'top.json').write_text(json.dumps({'c': 'echo top "$(cat ./marker)"'}))
        if self.decoy:
            self.put('top.json', {'c': 'echo DECOY'})
            self.put('inner/top.json', {'c': 'echo DECOY'})
        self.inside('_entry', ['/bin/sh', '-c', {'$ref': '../top.json#/c'}])
        self.inside('marker', 'k')
        code, out, err = self.run_(self.k)
        self.assertEqual((code, out, err), (0, 'top k', ''))

    def test_dotdot_right_after_the_magic_link_stays_inside(self):
        # /proc/<pid>/cwd is a link: its .. is the parent of the helper's folder (inside), not /proc/<pid>
        spec = self.k + '/../k/prog'
        code, out, err = self.run_(spec, 'f')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out, 'inner f CF=%s/_entry CD=%s' % (spec, spec))


class ProcCwdWithDecoy(ProcCwd):
    """Same, but the caller has other files at the readlink'd path; they must not run."""
    prefix = 'aos-exec-decoy-'
    decoy = True


class Aliases(TmpCase):
    """Folders and files reached through symlinks keep the given path; loops are still found through aliases."""
    prefix = 'aos-exec-alias-'

    def test_symlinked_folder_keeps_link_path(self):
        self.put('real/p/_entry', '#!/bin/sh\necho "CF=$AOS_CF" "CD=$AOS_CD" "PWD=$(pwd -P)"\n', True)
        (self.d / 'linkp').symlink_to(self.d / 'real' / 'p')
        code, out, err = self.run_('linkp')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out, 'CF=%s/linkp/_entry CD=%s/linkp PWD=%s/real/p' % (self.d, self.d, self.d))

    def test_redirect_loop_through_alias_and_dotdot(self):
        (self.d / 'sub').mkdir()
        self.put('r1.json', '"alias.json"')
        (self.d / 'alias.json').symlink_to('r2.json')
        self.put('r2.json', '"./sub/../r1.json"')
        code, _, err = self.run_('r1.json')
        self.assertEqual(code, 1)
        self.assertIn('EntryBad bad entry: redirect loop: ', err)

    def test_directory_loop_through_alias(self):
        self.put('p/.env', 'AOS_ENTRY=sub/back/sub/run\n')
        self.put('p/sub/run', '#!/bin/sh\necho ran\n', True)
        (self.d / 'p' / 'sub' / 'back').symlink_to('..')
        code, _, err = self.run_('p')
        self.assertEqual(code, 1)
        self.assertIn('EntryBad bad entry: directory loop', err)

    def test_directory_loop_through_dotdot(self):
        self.put('p/.env', 'AOS_ENTRY=sub/../sub/run\n')
        self.put('p/sub/run', '#!/bin/sh\necho ran\n', True)
        code, _, err = self.run_('p')
        self.assertEqual(code, 1)
        self.assertIn('EntryBad bad entry: directory loop', err)

    def test_ref_loop_through_alias(self):
        self.put('x.json', ['echo', {'$ref': 'y.json'}])
        self.put('y.json', {'$ref': 'ylink.json'})
        (self.d / 'ylink.json').symlink_to('y.json')
        code, _, err = self.run_('x.json')
        self.assertEqual(code, 1)
        self.assertIn('EntryBad bad entry: cannot resolve directives in argv array: $ref loop: ', err)


ECHO = '#!/bin/sh\necho "$(cat ./marker)" "A=${A-}" "$@" "CF=$AOS_CF" "CD=$AOS_CD"\n'


class OwnProcCwd(TmpCase):
    """M1 (review 11-30): a path through aos-exec's own /proc/self/cwd or /proc/<own pid>/cwd must keep the meaning it
    had when aos-exec started; aos-exec's own cd must not change it. p/p/ is a nested look-alike that must not run."""
    prefix = 'aos-exec-selfcwd-'

    def setUp(self):
        super().setUp()
        for where, tag in (('p', 'p'), ('p/p', 'NESTED')):
            self.put(where + '/_entry', ECHO, True)
            self.put(where + '/marker', tag)
            self.put(where + '/.env', 'A=%s\n' % tag)
            self.put(where + '/j/_entry', ['sh', '-c', {'$ref': 'cmd.json#/c'}])
            self.put(where + '/j/cmd.json', {'c': 'echo j-%s' % tag})
        self.put('r.json', '"p"')
        self.put('p/r.json', '"p/_entry"')

    def test_folder(self):
        self.assertEqual(self.run_('/proc/self/cwd/p', 'a'),
                         (0, 'p A=p a CF=/proc/self/cwd/p/_entry CD=/proc/self/cwd/p', ''))

    def test_folder_through_own_pid(self):
        p = subprocess.run(['sh', '-c', 'exec "$0" /proc/$$/cwd/p b', BIN_], cwd=self.d, env=ENV_,
                           capture_output=True, text=True, timeout=10)
        self.assertEqual((p.returncode, p.stderr), (0, ''))
        self.assertTrue(p.stdout.startswith('p A=p b CF=/proc/'), p.stdout)

    def test_file(self):
        self.assertEqual(self.run_('/proc/self/cwd/p/_entry', 'c'),
                         (0, 'p A=p c CF=/proc/self/cwd/p/_entry CD=/proc/self/cwd/p', ''))

    def test_json_argv_with_ref(self):
        self.assertEqual(self.run_('/proc/self/cwd/p/j'), (0, 'j-p', ''))

    def test_redirect(self):
        code, out, err = self.run_('/proc/self/cwd/r.json', 'd')
        self.assertEqual((code, err), (0, ''))
        self.assertTrue(out.startswith('p A=p d '), out)


class Lenient(TmpCase):
    """L4 (review 11-30): the path is walked the way the kernel walks it (trailing slash on a file, .. in an
    unsearchable folder), and the folding of the printed path (root .., a link's ..)."""
    prefix = 'aos-exec-lenient-'

    def test_trailing_slash_on_a_file(self):
        self.put('a.json', ['echo', 'ran'])
        for spec in ('a.json/', 'a.json/.', str(self.d / 'a.json') + '/'):
            with self.subTest(spec=spec):
                code, out, err = self.run_(spec)
                self.assertEqual((code, out), (1, ''))
                self.assertIn('EntryMissing', err)

    def test_dotdot_in_an_unsearchable_folder(self):
        self.put('x.json', ['echo', 'ran'])
        (self.d / 'priv').mkdir()
        (self.d / 'priv').chmod(0)
        self.addCleanup((self.d / 'priv').chmod, 0o755)
        code, out, err = self.run_('priv/../x.json')
        self.assertEqual((code, out), (1, ''))
        self.assertIn('EntryMissing', err)

    def test_root_dotdot(self):
        self.put('t', ECHO, True)
        self.put('marker', 'top')
        spec = '/../..' + str(self.d / 't')
        self.assertEqual(self.run_(spec), (0, 'top A= CF=%s/t CD=%s' % (self.d, self.d), ''))

    def test_dotdot_after_a_link_is_the_targets_parent(self):
        self.put('a/x.json', ['echo', 'a'])
        self.put('far/x.json', ['echo', 'far'])
        (self.d / 'far' / 'deep').mkdir()
        (self.d / 'a' / 'link').symlink_to(self.d / 'far' / 'deep')
        self.assertEqual(self.run_('a/link/../x.json'), (0, 'far', ''))
        code, out, err = self.run_('a/link/..')
        self.assertEqual(code, 1)   # far has no _entry
        self.assertIn('EntryMissing entry not found: %s/a/link/../_entry' % self.d, err)

    def test_dotdot_after_a_real_folder_is_folded(self):
        self.put('t', ECHO, True)
        self.put('marker', 'top')
        (self.d / 'sub').mkdir()
        self.assertEqual(self.run_('sub/../t'), (0, 'top A= CF=%s/t CD=%s' % (self.d, self.d), ''))


class LinkedFile(TmpCase):
    """L1 (review 11-30): a symlinked file given directly as XXX runs in the link's folder and reads that .env."""
    prefix = 'aos-exec-linkfile-'

    def test_symlinked_file_reads_the_link_folders_env(self):
        self.put('real/t', ECHO, True)
        self.put('real/.env', 'A=real\n')
        self.put('real/marker', 'real')
        self.put('p/.env', 'A=p\n')
        self.put('p/marker', 'p')
        (self.d / 'p' / 'link').symlink_to(self.d / 'real' / 't')
        self.assertEqual(self.run_('p/link'), (0, 'p A=p CF=%s/p/link CD=%s/p' % (self.d, self.d), ''))


class MdByWrittenName(TmpCase):
    """$ref: whether a file is read as .md goes by the written name, not the link's target."""
    prefix = 'aos-exec-mdname-'

    def test_md_name_on_a_json_file(self):
        self.put('real.json', '{"a": 1}')
        (self.d / 'link.md').symlink_to('real.json')
        self.put('e.json', ['echo', {'$ref': 'link.md'}])
        self.assertEqual(self.run_('e.json'), (0, '{"a": 1}', ''))

    def test_json_name_on_an_md_file(self):
        self.put('page.md', '# T\n\nhello\n')
        (self.d / 'link.json').symlink_to('page.md')
        self.put('e.json', ['echo', {'$ref': 'link.json#/T'}])
        code, out, err = self.run_('e.json')
        self.assertEqual((code, out), (1, ''))
        self.assertIn('is not JSON', err)


class HardLinks(TmpCase):
    """L2 (review 11-30): the same file (hard link) in two folders means different things there (relative paths);
    loops are the same file reached in the same folder. A plain hop limit still stops long redirect chains."""
    prefix = 'aos-exec-hardlink-'

    def test_redirect_through_a_hard_link_in_another_folder(self):
        self.put('a/r.json', '"next.json"')
        (self.d / 'b').mkdir()
        os.link(self.d / 'a' / 'r.json', self.d / 'b' / 'r.json')
        self.put('a/next.json', '"../b/r.json"')
        self.put('b/next.json', ['echo', 'b-next'])
        self.assertEqual(self.run_('a/r.json'), (0, 'b-next', ''))

    def test_ref_through_a_hard_link_in_another_folder(self):
        self.put('a/e.json', ['echo', {'$ref': 'y.json'}])
        self.put('a/y.json', {'$ref': 'z.json'})
        (self.d / 'b').mkdir()
        os.link(self.d / 'a' / 'y.json', self.d / 'b' / 'y.json')
        self.put('a/z.json', {'$ref': '../b/y.json'})
        self.put('b/z.json', '"b-z"')
        self.assertEqual(self.run_('a/e.json'), (0, 'b-z', ''))

    def test_hard_link_loop_in_the_same_folder_is_still_a_loop(self):
        self.put('l1.json', '"l2.json"')
        os.link(self.d / 'l1.json', self.d / 'l2.json')
        code, _, err = self.run_('l1.json')
        self.assertEqual(code, 1)
        self.assertIn('EntryBad bad entry: redirect loop: ', err)
        self.put('e.json', ['echo', {'$ref': 'm1.json'}])
        self.put('m1.json', {'$ref': 'm2.json'})
        os.link(self.d / 'm1.json', self.d / 'm2.json')
        code, _, err = self.run_('e.json')
        self.assertEqual(code, 1)
        self.assertIn('$ref loop: ', err)

    def test_hop_limit(self):
        for i in range(70):
            self.put('r%d.json' % i, '"r%d.json"' % (i + 1))
        self.put('r70.json', ['echo', 'end'])
        self.assertEqual(self.run_('r10.json'), (0, 'end', ''))   # 60 redirects (61 hops)
        code, out, err = self.run_('r0.json')   # 70 redirects
        self.assertEqual((code, out), (1, ''))
        self.assertIn('EntryBad bad entry: too many redirects (more than 64)', err)
