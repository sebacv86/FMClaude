from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import visor


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cache = Path(tmp.name)
        self.active = cache / "activo.txt"
        self.active.write_text("a" * 40)
        self.old = cache / self.active.read_text()
        for f in ("Enlace/project.godot", "build/enlace/" + visor.EXE):
            p = self.old / f
            p.parent.mkdir(parents=True)
            p.touch()
        mocks = patch.multiple(visor, CACHE=cache)
        mocks.start()
        self.addCleanup(mocks.stop)

    @patch.object(visor, "git", return_value=b"https://github.com/example/other.git")
    @patch.object(visor, "run")
    def test_wrong_remote(self, run, git):
        with self.assertRaises(RuntimeError):
            visor.update()
        run.assert_not_called()

    @patch.object(visor, "run")
    @patch.object(
        visor, "git", side_effect=[b"git@github.com:sebacv86/FMGPT.git", b"a" * 40]
    )
    @patch.object(visor, "prepare")
    def test_cached(self, prepare, git, run):
        self.assertEqual(visor.update(), self.old / "Enlace")
        prepare.assert_not_called()

    @patch.object(visor, "run")
    @patch.object(
        visor, "git", side_effect=[b"git@github.com:sebacv86/FMGPT.git", b"b" * 40]
    )
    @patch.object(
        visor, "prepare", side_effect=subprocess.CalledProcessError(1, "cmake")
    )
    def test_failed_build_preserves_previous(self, prepare, git, run):
        with self.assertRaises(subprocess.CalledProcessError):
            visor.update()
        self.assertEqual(visor.local(self.active.read_text()), self.old / "Enlace")

    @patch.object(
        visor, "run", side_effect=[None, subprocess.CalledProcessError(1, "git")]
    )
    @patch.object(
        visor, "git", side_effect=[b"git@github.com:sebacv86/FMGPT.git", b"b" * 40]
    )
    @patch.object(visor, "prepare")
    def test_divergent_history(self, prepare, git, run):
        with self.assertRaises(subprocess.CalledProcessError):
            visor.update()
        prepare.assert_not_called()
        self.assertEqual(self.active.read_text(), "a" * 40)


if __name__ == "__main__":
    unittest.main()
