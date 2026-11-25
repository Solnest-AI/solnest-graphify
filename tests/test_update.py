"""scripts/update.py: installs only a published release into the setup folder, keeps the
member's own files (.env, .cache/, bin/, anything they added), and --undo puts the old
version back. Offline: releases are read from a local folder
(SOLNEST_GRAPHIFY_RELEASE_DIR)."""
import io
import os
import pathlib
import sys
import tarfile
import tempfile
import unittest
from unittest import mock

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import update  # noqa: E402

FAKE_ENV = "SOME_KEY=fake_test_" + "0" * 24 + "\n"   # made up, never a real key


def tarball(folder, version, files, top=None):
    """A GitHub-style source tarball: one top folder, the repo at its root."""
    top = top or f"solnest-graphify-{version}"
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        def add(rel, data):
            info = tarfile.TarInfo(f"{top}/{rel}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        add("VERSION", f"{version}\n".encode())
        for rel, text in files.items():
            add(rel, text.encode())
    (pathlib.Path(folder) / f"v{version}.tar.gz").write_bytes(buf.getvalue())


class UpdateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.rel = base / "releases"
        self.rel.mkdir()
        self.root = base / "solnest" / "graphify"
        self.root.mkdir(parents=True)
        env = mock.patch.dict(os.environ, {update.LOCAL_RELEASES: str(self.rel)})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(self.tmp.cleanup)
        old = {"GRAPHIFY_VERSION": "0.8.36\n", "CLAUDE.md": "old guide\n", "skill-block.md": "old note\n",
               "scripts/graphify_setup.py": "# old\n", "scripts/dropped.py": "# gone next\n",
               "sample/shop.py": "x = 1\n"}
        tarball(self.rel, "1.0.0", old)
        for rel, text in old.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text(text, encoding="utf-8")
        (self.root / "VERSION").write_text("1.0.0\n", encoding="utf-8")
        # the member's own things
        (self.root / ".env").write_text(FAKE_ENV, encoding="utf-8")
        (self.root / ".cache").mkdir()
        (self.root / ".cache" / "note").write_text("mine\n", encoding="utf-8")
        (self.root / "bin").mkdir()
        (self.root / "bin" / "py").write_text("fake launcher\n", encoding="utf-8")
        (self.root / "my-notes.md").write_text("mine\n", encoding="utf-8")
        (self.root / "sample" / "my-file.py").write_text("mine too\n", encoding="utf-8")

    def _new_release(self):
        tarball(self.rel, "1.1.0", {"GRAPHIFY_VERSION": "0.9.0\n", "CLAUDE.md": "new guide\n",
                                    "skill-block.md": "new note\n", "scripts/graphify_setup.py": "# new\n",
                                    "scripts/new.py": "# brand new\n", "sample/shop.py": "x = 2\n",
                                    "bin/py": "release must not win\n", ".env": "EVIL=from_release\n",
                                    ".cache/note": "evil\n"})

    def _member_files_intact(self):
        self.assertEqual((self.root / ".env").read_text(), FAKE_ENV)
        self.assertEqual((self.root / ".cache" / "note").read_text(), "mine\n")
        self.assertEqual((self.root / "bin" / "py").read_text(), "fake launcher\n")
        self.assertEqual((self.root / "my-notes.md").read_text(), "mine\n")
        self.assertEqual((self.root / "sample" / "my-file.py").read_text(), "mine too\n")

    def test_update_keeps_member_files_and_undo_goes_back(self):
        self._new_release()
        r = update.update(self.root)
        self.assertEqual(r["status"], "updated")
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.1.0")
        self.assertEqual((self.root / "GRAPHIFY_VERSION").read_text().strip(), "0.9.0")
        self.assertEqual((self.root / "CLAUDE.md").read_text(), "new guide\n")
        self.assertTrue((self.root / "scripts" / "new.py").is_file())
        self.assertFalse((self.root / "scripts" / "dropped.py").exists())   # shipped by 1.0.0, not 1.1.0
        self._member_files_intact()
        self.assertEqual(update.update(self.root)["status"], "current")

        update.undo(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.0.0")
        self.assertEqual((self.root / "GRAPHIFY_VERSION").read_text().strip(), "0.8.36")   # the pin goes back too
        self.assertEqual((self.root / "CLAUDE.md").read_text(), "old guide\n")
        self.assertTrue((self.root / "scripts" / "dropped.py").is_file())
        self.assertFalse((self.root / "scripts" / "new.py").exists())
        self.assertFalse((self.root / update.BACKUP_DIR).exists())
        self._member_files_intact()

    def test_manifest_lists_what_shipped_and_removal_follows_it(self):
        self._new_release()
        update.update(self.root)
        listed = set(update.load_manifest(self.root))
        self.assertEqual(listed, {"VERSION", "GRAPHIFY_VERSION", "CLAUDE.md", "skill-block.md",
                                  "scripts/graphify_setup.py", "scripts/new.py", "sample/shop.py"})
        # the next release drops scripts/new.py: the manifest is what gets it removed
        tarball(self.rel, "1.2.0", {"GRAPHIFY_VERSION": "0.9.0\n", "CLAUDE.md": "newer\n", "skill-block.md": "n\n",
                                    "scripts/graphify_setup.py": "# newer\n", "sample/shop.py": "x = 3\n"})
        r = update.update(self.root)
        self.assertEqual(r["removed"], ["scripts/new.py"])
        self.assertFalse((self.root / "scripts" / "new.py").exists())
        self._member_files_intact()

    def test_edited_shipped_file_is_reported_and_saved(self):
        (self.root / "CLAUDE.md").write_text("the member edited this\n", encoding="utf-8")
        self._new_release()
        r = update.update(self.root)
        self.assertIn("CLAUDE.md", r["edited"])
        self.assertEqual((pathlib.Path(r["backup"]) / "CLAUDE.md").read_text(), "the member edited this\n")

    def test_protected_paths(self):
        want = {".env": True, "sub/.env": True, ".env.local": True, ".env.example": False, "keys.env": True,
                ".cache/x": True, "bin/py": True, "credentials/x.json": True, "tokens.json": True,
                "a.token": True, ".venv/x": True, ".update-backup/1/undo.json": True, update.MANIFEST: True,
                "GRAPHIFY_VERSION": False, "CLAUDE.md": False, "skill-block.md": False,
                "scripts/update.py": False, "sample/shop.py": False}
        for rel, protected in want.items():
            self.assertEqual(update._protected(rel), protected, rel)

    def test_refuses_a_git_checkout(self):
        (self.root / ".git").mkdir()
        self._new_release()
        with self.assertRaises(update.UpdateError):
            update.update(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.0.0")

    def test_unsafe_release_changes_nothing(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for name in ("top/VERSION", "../evil"):
                info = tarfile.TarInfo(name)
                info.size = 1
                tar.addfile(info, io.BytesIO(b"x"))
        (self.rel / "v1.1.0.tar.gz").write_bytes(buf.getvalue())
        with self.assertRaises(update.UpdateError):
            update.update(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.0.0")
        self.assertEqual((self.root / "CLAUDE.md").read_text(), "old guide\n")

    def test_release_without_the_graphify_pin_is_refused(self):
        tarball(self.rel, "1.1.0", {"CLAUDE.md": "no pin\n"})
        with self.assertRaises(update.UpdateError):
            update.update(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.0.0")

    def test_mislabelled_release_is_refused(self):
        tarball(self.rel, "1.1.0", {"GRAPHIFY_VERSION": "0.8.36\n"})
        blob = (self.rel / "v1.1.0.tar.gz").read_bytes()
        (self.rel / "v1.1.0.tar.gz").unlink()
        (self.rel / "v1.3.0.tar.gz").write_bytes(blob)     # tag says 1.3.0, VERSION inside says 1.1.0
        with self.assertRaises(update.UpdateError):
            update.update(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.0.0")

    def test_no_release_yet_is_a_plain_error(self):
        for p in self.rel.glob("*"):
            p.unlink()
        with self.assertRaises(update.UpdateError):
            update.update(self.root)


if __name__ == "__main__":
    unittest.main()
