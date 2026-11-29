# Check that aos-exec opens, cds into and execs the entry by the path it was given (no realpath, 11-30): /proc/<pid>/cwd/... of a process in another mount namespace, symlinked folders, and loop detection through aliases.
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

from common import TmpCase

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
