"""install.sh: puts the setup files in <home>/solnest/graphify without the git link or
private editor rules, writes the launcher, keeps the member's own files on a second run,
and refuses to overwrite something that is not this tool. Offline: the graphify download
itself is switched off (SOLNEST_GRAPHIFY_SKIP_TOOL); scripts/graphify_setup.py has its
own tests."""
import os
import pathlib
import shutil
import subprocess
import tarfile
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
BASH = shutil.which("bash")
SKIP = {".git", ".cursor", ".cache", "node_modules", "bin", ".update-backup", ".pytest_cache", "__pycache__",
        ".env", "graphify-out"}


@unittest.skipUnless(BASH, "needs bash")
class InstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = pathlib.Path(self.tmp.name) / "home"
        self.home.mkdir()
        self.dest = self.home / "solnest" / "graphify"

    def run_install(self, script=None, stdin=None, **extra):
        env = dict(os.environ, HOME=str(self.home), SOLNEST_GRAPHIFY_SKIP_TOOL="1", **extra)
        args = [BASH, str(script)] if script else [BASH]
        return subprocess.run(args, env=env, capture_output=True, text=True, timeout=300,
                              stdin=stdin or subprocess.DEVNULL, cwd=self.tmp.name)

    def test_installs_and_a_second_run_keeps_member_files(self):
        r = self.run_install(REPO / "install.sh")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("[ok] launcher", r.stdout)
        for rel in ("VERSION", "GRAPHIFY_VERSION", "CLAUDE.md", "skill-block.md", "sample/shop.py", "bin/py",
                    "scripts/update.py", "scripts/graphify_setup.py", "scripts/solnest_autoupdate.py"):
            self.assertTrue((self.dest / rel).is_file(), rel)
        self.assertFalse((self.dest / ".git").exists())       # the updater refuses a git checkout
        self.assertEqual((self.dest / "VERSION").read_text(), (REPO / "VERSION").read_text())
        h = subprocess.run([str(self.dest / "bin" / "py"), str(self.dest / "scripts" / "update.py"), "--help"],
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(h.returncode, 0, h.stdout + h.stderr)

        (self.dest / "my-notes.md").write_text("mine\n", encoding="utf-8")
        (self.dest / ".cache").mkdir()
        (self.dest / ".cache" / "note").write_text("mine\n", encoding="utf-8")
        r = self.run_install(REPO / "install.sh")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((self.dest / "my-notes.md").read_text(), "mine\n")
        self.assertEqual((self.dest / ".cache" / "note").read_text(), "mine\n")

        # repair from inside the installed copy: nothing is copied over itself
        r = self.run_install(self.dest / "install.sh")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("already here", r.stdout)
        self.assertEqual((self.dest / "my-notes.md").read_text(), "mine\n")

    def test_private_files_in_a_source_copy_never_reach_the_install(self):
        src = pathlib.Path(self.tmp.name) / "clone"
        shutil.copytree(REPO, src, ignore=lambda d, names: [n for n in names if n in SKIP])
        (src / ".env").write_text("SOME_KEY=someone_elses_fake\n", encoding="utf-8")
        (src / ".git").mkdir()
        (src / ".cursor" / "rules").mkdir(parents=True)
        (src / ".cursor" / "rules" / "private.mdc").write_text("private rules\n", encoding="utf-8")
        (src / "sample" / "graphify-out").mkdir()
        (src / "sample" / "graphify-out" / "graph.json").write_text("{}\n", encoding="utf-8")
        r = self.run_install(src / "install.sh")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.dest / "GRAPHIFY_VERSION").is_file())
        for rel in (".env", ".git", ".cursor", "sample/graphify-out"):
            self.assertFalse((self.dest / rel).exists(), rel)

    def test_piped_install_from_an_archive(self):
        """The `curl ... | bash` path: no local repo, the files come from an archive."""
        archive = pathlib.Path(self.tmp.name) / "main.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(REPO, "solnest-graphify-main",
                    filter=lambda t: None if set(pathlib.PurePosixPath(t.name).parts) & SKIP else t)
        with open(REPO / "install.sh", "rb") as script:
            r = self.run_install(stdin=script, SOLNEST_GRAPHIFY_ARCHIVE_URL=archive.as_uri())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("downloading the setup files", r.stdout)
        self.assertTrue((self.dest / "GRAPHIFY_VERSION").is_file())
        self.assertTrue((self.dest / "bin" / "py").is_file())
        self.assertEqual((self.dest / "VERSION").read_text(), (REPO / "VERSION").read_text())

    def test_refuses_something_else_and_a_git_checkout(self):
        self.dest.mkdir(parents=True)
        (self.dest / "other.txt").write_text("not ours\n", encoding="utf-8")
        r = self.run_install(REPO / "install.sh")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertEqual((self.dest / "other.txt").read_text(), "not ours\n")
        self.assertFalse((self.dest / "scripts").exists())
        (self.dest / "other.txt").unlink()
        (self.dest / ".git").mkdir()
        r = self.run_install(REPO / "install.sh")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertFalse((self.dest / "scripts").exists())


if __name__ == "__main__":
    unittest.main()
