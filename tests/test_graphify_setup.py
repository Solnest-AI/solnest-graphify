"""scripts/graphify_setup.py: the Solnest note goes in once, right after the skill's
header, and running it again changes nothing; the pinned version is read and checked;
the whole flow (install, skill, note, test build, version change) runs against a fake uv
and a fake graphify, so no network and nothing real is installed."""
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
sys.path.insert(0, str(SCRIPTS))

import graphify_setup as gs  # noqa: E402

SKILL = "---\nname: graphify\ndescription: \"maps things\"\n---\n\n# /graphify\n\nBody.\n"

# A stand-in for uv: `uv tool install --force graphifyy==X` writes a fake graphify that
# reports version X; `uv tool dir --bin` says where.
FAKE_UV = textwrap.dedent('''\
    #!/bin/sh
    BIN="$FAKE_BIN"
    case "$*" in
      "--version") echo "uv 0.0.0" ;;
      "tool dir --bin") echo "$BIN" ;;
      "tool dir") echo "$FAKE_TOOLS" ;;
      "tool update-shell") echo updated ;;
      "tool install --force graphifyy=="*)
        V="${4#graphifyy==}"
        [ "$V" = "9.9.9" ] && { echo "no such version" >&2; exit 1; }
        mkdir -p "$BIN" "$FAKE_TOOLS/graphifyy/bin"
        printf '#!/bin/sh\\nexit 0\\n' > "$FAKE_TOOLS/graphifyy/bin/python"
        chmod +x "$FAKE_TOOLS/graphifyy/bin/python"
        sed "s/@V@/$V/" "$FAKE_GRAPHIFY_TEMPLATE" > "$BIN/graphify"
        chmod +x "$BIN/graphify" ;;
      *) echo "unexpected: $*" >&2; exit 2 ;;
    esac
''')

# A stand-in for graphify: --version, install (writes the skill like the real one does),
# update . (writes a small graph.json).
FAKE_GRAPHIFY = textwrap.dedent('''\
    #!/bin/sh
    V="@V@"
    S="$HOME/.claude/skills/graphify"
    case "$1" in
      --version) echo "graphify $V" ;;
      install)
        mkdir -p "$S/references"
        printf -- '---\\nname: graphify\\ndescription: "maps things"\\n---\\n\\n# /graphify %s\\n' "$V" > "$S/SKILL.md"
        printf '%s' "$V" > "$S/.graphify_version" ;;
      update)
        mkdir -p graphify-out
        echo '{"nodes": [{"id": "a"}, {"id": "b"}], "links": []}' > graphify-out/graph.json ;;
      *) exit 2 ;;
    esac
''')


class BlockTest(unittest.TestCase):
    def test_note_goes_after_the_header_once(self):
        out = gs.add_block(SKILL, "## Your own changes\n\nhello")
        self.assertTrue(out.startswith("---\nname: graphify\n"))
        head, rest = out.split("---\n\n", 1)
        self.assertTrue(rest.startswith(gs.START + "\n## Your own changes"))
        self.assertIn(gs.END + "\n\n# /graphify\n\nBody.\n", out)
        self.assertEqual(gs.add_block(out, "## Your own changes\n\nhello"), out)      # twice = no change
        self.assertEqual(out.count(gs.START), 1)

    def test_a_changed_note_replaces_the_old_one(self):
        out = gs.add_block(gs.add_block(SKILL, "old note"), "new note")
        self.assertNotIn("old note", out)
        self.assertIn("new note", out)
        self.assertEqual(out.count(gs.START), 1)
        self.assertIn("# /graphify\n\nBody.\n", out)

    def test_a_skill_without_a_header_still_gets_the_note(self):
        out = gs.add_block("# /graphify\n", "note")
        self.assertTrue(out.startswith(gs.START))
        self.assertTrue(out.endswith("# /graphify\n"))

    def test_the_shipped_note_and_pin(self):
        self.assertRegex(gs.pinned_version(REPO), r"^\d+\.\d+\.\d+$")
        note = (REPO / "skill-block.md").read_text(encoding="utf-8")
        self.assertIn("~/.solnest/graphify/my-instructions.md", note)
        self.assertIn("{BIN}", note)
        self.assertNotIn("—", note)

    def test_the_note_without_a_known_python_leaves_that_part_out(self):
        exe = pathlib.Path("/somewhere/bin/graphify")
        without = gs.render_block(REPO, exe)
        self.assertNotIn("{PY}", without)
        self.assertNotIn("{BIN}", without)
        self.assertNotIn("Use this Python", without)
        self.assertIn("/somewhere/bin", without)
        self.assertIn("Never install another copy", without)
        with_py = gs.render_block(REPO, exe, pathlib.Path("/tools/graphifyy/bin/python"))
        self.assertIn('PYTHON="/tools/graphifyy/bin/python"', with_py)

    def test_a_bad_pin_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "GRAPHIFY_VERSION").write_text("latest\n", encoding="utf-8")
            with self.assertRaises(gs.SetupError):
                gs.pinned_version(pathlib.Path(tmp))


@unittest.skipIf(os.name == "nt", "the stand-in programs are shell scripts")
class FlowTest(unittest.TestCase):
    """The real script, start to finish, against the stand-ins."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = pathlib.Path(self.tmp.name)
        self.home = base / "home"
        self.root = base / "tool"
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "sample").mkdir()
        (self.home).mkdir()
        for rel in ("scripts/graphify_setup.py", "skill-block.md", "sample/shop.py"):
            (self.root / rel).write_bytes((REPO / rel).read_bytes())
        (self.root / "GRAPHIFY_VERSION").write_text("1.2.3\n", encoding="utf-8")
        self.fakes = base / "fakes"
        self.fakes.mkdir()
        (self.fakes / "graphify.template").write_text(FAKE_GRAPHIFY, encoding="utf-8")
        uv = self.fakes / "uv"
        uv.write_text(FAKE_UV, encoding="utf-8")
        uv.chmod(uv.stat().st_mode | stat.S_IEXEC)
        self.bin = self.home / ".local" / "bin"
        self.tools = self.home / ".local" / "share" / "uv" / "tools"
        self.skill = self.home / ".claude" / "skills" / "graphify" / "SKILL.md"

    def run_setup(self, *args):
        env = {"HOME": str(self.home), "PATH": f"{self.fakes}:/usr/bin:/bin", "FAKE_BIN": str(self.bin),
               "FAKE_TOOLS": str(self.tools), "FAKE_GRAPHIFY_TEMPLATE": str(self.fakes / "graphify.template")}
        return subprocess.run([sys.executable, str(self.root / "scripts" / "graphify_setup.py"), *args],
                              env=env, capture_output=True, text=True, timeout=120, cwd=self.tmp.name)

    def test_install_then_check_then_a_new_pin_then_back(self):
        r = self.run_setup("--check")                     # nothing installed yet: check fails, changes nothing
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertFalse(self.bin.exists())

        r = self.run_setup()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("[ok] graphify  1.2.3 installed", r.stdout)
        self.assertIn("[ok] test", r.stdout)
        text = self.skill.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: graphify\n"))
        self.assertEqual(text.count(gs.START), 1)
        self.assertIn("~/.solnest/graphify/my-instructions.md", text)
        self.assertIn(self.bin.as_posix(), text)          # {BIN} was filled in
        self.assertNotIn("{BIN}", text)
        self.assertIn(f'PYTHON="{(self.tools / "graphifyy" / "bin" / "python").as_posix()}"', text)
        self.assertNotIn("{PY}", text)
        self.assertIn("# /graphify 1.2.3", text)

        r = self.run_setup()                              # again: nothing changes
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.skill.read_text(encoding="utf-8"), text)
        self.assertEqual(self.run_setup("--check").returncode, 0)

        # a new Solnest release names a newer graphify: program and skill both move
        (self.root / "GRAPHIFY_VERSION").write_text("1.3.0\n", encoding="utf-8")
        self.assertEqual(self.run_setup("--check").returncode, 1)
        r = self.run_setup()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("1.3.0 installed (was 1.2.3)", r.stdout)
        text = self.skill.read_text(encoding="utf-8")
        self.assertIn("# /graphify 1.3.0", text)
        self.assertEqual(text.count(gs.START), 1)

        # going back one release (the pin goes back): the older graphify comes back too
        (self.root / "GRAPHIFY_VERSION").write_text("1.2.3\n", encoding="utf-8")
        r = self.run_setup()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("# /graphify 1.2.3", self.skill.read_text(encoding="utf-8"))

    def test_a_version_that_cannot_install_fails(self):
        (self.root / "GRAPHIFY_VERSION").write_text("9.9.9\n", encoding="utf-8")
        r = self.run_setup()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("[!!]", r.stdout)
        self.assertFalse(self.skill.exists())

    def test_a_removed_note_is_put_back(self):
        self.assertEqual(self.run_setup().returncode, 0)
        text = self.skill.read_text(encoding="utf-8")
        self.skill.write_text(gs.add_block(text, "x").replace(gs.START, "").replace(gs.END, ""), encoding="utf-8")
        self.assertEqual(self.run_setup("--check").returncode, 1)
        self.assertEqual(self.run_setup().returncode, 0)
        self.assertEqual(self.skill.read_text(encoding="utf-8").count(gs.START), 1)

    def test_fix_path_reports_without_failing(self):
        r = self.run_setup("--fix-path")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("PATH", r.stdout)


if __name__ == "__main__":
    unittest.main()
