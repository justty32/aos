"""test_install_swap - cpp/Makefile never writes a bin/ executable or a lib/*.so in place: its dry run links each one to a hidden .NAME.$$.tmp in the same folder and renames it over the target in the same command, and install.py reads the real targets (not the .tmp names) from that dry run."""
import importlib.util
import os
import shutil
import tempfile
import unittest
from pathlib import Path

PROTO8 = Path(__file__).resolve().parents[2]


@unittest.skipUnless(shutil.which("make"), "needs make")
class SwapTest(unittest.TestCase):
    """Runs only make's dry run (-n -B, nothing built), on a copy of cpp/ (without build/) in a throwaway proto8."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aos-install-swap-"))
        home = self.tmp / "proto8"
        shutil.copytree(PROTO8 / "cpp", home / "cpp", symlinks=True,
                        ignore=lambda d, names: [n for n in names if n in ("build", "compile_commands.json")])
        shutil.copy(PROTO8 / "install.py", home / "install.py")
        spec = importlib.util.spec_from_file_location("install_copy", home / "install.py")
        self.inst = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.inst)
        self.lines = self.inst.dry_run()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def runtime_dirs(self):
        return {str(self.inst.BIN): lambda n: True, str(self.inst.LIB): lambda n: n.endswith(".so")}

    def test_links_go_through_a_temporary_name(self):
        """Every -o into bin/ (or lib/*.so) writes .NAME.$$.tmp (the shell's pid: two makes never share it), and the same
        command renames exactly that file over NAME, or removes it when the link fails."""
        linked = []
        for line in self.lines:
            words = line.split()
            if "-o" not in words or "-c" in words:
                continue
            out = Path(words[words.index("-o") + 1])
            wanted = self.runtime_dirs().get(str(out.parent))
            if not wanted:
                continue
            self.assertTrue(out.name.startswith(".") and out.name.endswith(".$$.tmp"), "written in place: %s" % line)
            final = out.parent / out.name[1:-len(".$$.tmp")]
            self.assertTrue(wanted(final.name), line)
            tail = " ".join(words[words.index("-o") + 2:])
            self.assertTrue(tail.endswith(" && mv -f %s %s || { rm -f %s; exit 1; }" % (out, final, out)), "no rename: %s" % line)
            linked.append(final.name)
        self.assertIn("aos-fsm", linked)
        self.assertIn("libaos-inst.so", linked)

    def test_install_reads_the_real_targets(self):
        """install.py's cpp_outputs names the final files (what prune must keep), never the .tmp ones."""
        made = self.inst.cpp_outputs(self.lines)
        self.assertIn("aos-fsm", made["bin"])
        self.assertIn("libaos-inst.so", made["lib"])
        self.assertIn("libaos-util.a", made["lib"])
        self.assertEqual([n for n in made["bin"] | made["lib"] if n.startswith(".") or n.endswith(".tmp")], [])
        self.assertEqual(sorted(made["bin"]), sorted("aos-" + b for b in self.inst_bins()))

    def inst_bins(self):
        """BINS from the Makefile (the executables it makes)."""
        for line in (self.inst.CPP / "Makefile").read_text().splitlines():
            if line.startswith("BINS :="):
                return line.split(":=")[1].split()
        self.fail("no BINS line in cpp/Makefile")


if __name__ == "__main__":
    unittest.main()
