#!/usr/bin/env python3
"""Install (or repair) the original graphify and its Claude Code skill, at the version
this release is tested with.

    <python> scripts/graphify_setup.py              install or repair, then test it
    <python> scripts/graphify_setup.py --fix-path   same, and make sure `graphify` is on PATH
    <python> scripts/graphify_setup.py --check      only look and test, change nothing

graphify is someone else's program (by Safi Shamsi, MIT license). None of it is in this
repo. This script gets it from PyPI, its author's own source:

  1. `uv tool install graphifyy==<GRAPHIFY_VERSION>` (uv is installed first if missing).
     The version is pinned, so the program and its skill always match, and going back one
     Solnest release also puts the older graphify back.
  2. `graphify install`: graphify's own installer copies its skill for this computer (the
     Mac/Linux one or the Windows one) to ~/.claude/skills/graphify.
  3. The short Solnest note (skill-block.md) is added at the top of that skill, between
     two markers, so the user's own instructions file is read first.
  4. A real test: build a graph of the tiny sample/ folder in a temp folder (no AI, no
     account, nothing sent anywhere) and count what came out.

The auto-updater runs this after every new release. If it fails, the old release is put
back and this runs again. Standard library only, Python 3.9+.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIN = os.name == "nt"
PACKAGE = "graphifyy"                    # graphify's name on PyPI (two y's)
START, END = "<!-- solnest:start -->", "<!-- solnest:end -->"
SKIP_TOOL = "SOLNEST_GRAPHIFY_SKIP_TOOL"   # offline tests only: do not install or run graphify


class SetupError(RuntimeError):
    pass


def say(mark: str, what: str, detail: str) -> None:
    print(f"[{mark}] {what:<9} {detail}", flush=True)


def pinned_version(root: Path = ROOT) -> str:
    try:
        v = (root / "GRAPHIFY_VERSION").read_text(encoding="utf-8").strip()
    except OSError as e:
        raise SetupError("GRAPHIFY_VERSION is missing from this folder") from e
    if not re.fullmatch(r"\d+(\.\d+){1,3}", v):
        raise SetupError(f"GRAPHIFY_VERSION does not hold a version ({v!r})")
    return v


def skill_file() -> Path:
    """Where graphify's own installer puts the Claude Code skill."""
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(base) if base else Path.home() / ".claude") / "skills" / "graphify" / "SKILL.md"


def _run(args, timeout: int, cwd: Path | None = None) -> tuple[int, str, str]:
    try:
        p = subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, stdin=subprocess.DEVNULL,
                           cwd=str(cwd) if cwd else None, env=dict(os.environ, NO_COLOR="1"))
        return p.returncode, p.stdout or "", p.stderr or ""
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout}s"
    except OSError as e:
        return 127, "", f"{type(e).__name__}: {e}"


def _last(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return (lines[-1] if lines else "")[:200]


# ── uv and the graphify program ────────────────────────────────────────
def find_uv() -> str | None:
    """uv on PATH, or in the places its installers put it. The background update check
    runs with a short PATH, so the usual folders are looked in directly."""
    home = Path.home()
    exe = "uv.exe" if WIN else "uv"
    for c in (shutil.which("uv"), home / ".local" / "bin" / exe, home / ".cargo" / "bin" / exe,
              "/opt/homebrew/bin/uv", "/usr/local/bin/uv"):
        if c and Path(c).is_file() and _run([c, "--version"], 30)[0] == 0:
            return str(c)
    return None


def install_uv() -> str | None:
    """uv's own installer: per user, no admin rights."""
    if WIN:
        _run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
              "irm https://astral.sh/uv/install.ps1 | iex"], 600)
    else:
        _run(["sh", "-c", "curl -LsSf https://astral.sh/uv/install.sh | sh"], 600)
    return find_uv()


def tool_bin_dir(uv: str | None) -> Path:
    if uv:
        code, out, _ = _run([uv, "tool", "dir", "--bin"], 30)
        if code == 0 and out.strip():
            return Path(out.strip())
    return Path.home() / ".local" / "bin"


def graphify_exe(uv: str | None) -> Path:
    return tool_bin_dir(uv) / ("graphify.exe" if WIN else "graphify")


def version_of(exe: Path) -> str | None:
    if not exe.is_file():
        return None
    code, out, _ = _run([exe, "--version"], 60)
    m = re.search(r"graphify\s+(\d[\w.]*)", out)
    return m.group(1) if code == 0 and m else None


def ensure_program(pin: str, change: bool) -> Path:
    uv = find_uv()
    exe = graphify_exe(uv)
    have = version_of(exe)
    if have == pin:
        say("ok", "graphify", f"{pin} ({exe})")
        return exe
    if not change:
        raise SetupError(f"graphify {pin} is not installed (found: {have or 'nothing'})")
    if not uv:
        say("..", "uv", "not found, installing it (per user, no admin rights)")
        uv = install_uv()
        if not uv:
            raise SetupError("could not install uv (the program that installs graphify). "
                             "Check the internet connection and run this again")
    code, out, err = _run([uv, "tool", "install", "--force", f"{PACKAGE}=={pin}"], 900)
    exe = graphify_exe(uv)
    now = version_of(exe)
    if code != 0 or now != pin:
        raise SetupError(f"could not install graphify {pin} from PyPI: {_last(err or out) or 'no output'}")
    say("ok", "graphify", f"{pin} installed" + (f" (was {have})" if have else "") + f" ({exe})")
    return exe


# ── the skill and the Solnest note at its top ──────────────────────────
def add_block(skill_text: str, block: str) -> str:
    """Put the Solnest note right after the skill's header (the --- lines). Any earlier
    copy of the note is taken out first, so running this twice changes nothing."""
    text = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n*", "", skill_text, flags=re.DOTALL)
    note = f"{START}\n{block.strip()}\n{END}\n\n"
    m = re.match(r"---\r?\n.*?\r?\n---\r?\n", text, flags=re.DOTALL)
    if not m:
        return note + text.lstrip("\n")
    return text[:m.end()] + "\n" + note + text[m.end():].lstrip("\n")


def tool_python(uv: str | None) -> Path | None:
    """The Python inside graphify's own uv environment (the skill runs graphify through
    it). None when it cannot be found or cannot import graphify."""
    if not uv:
        return None
    code, out, _ = _run([uv, "tool", "dir"], 30)
    if code != 0 or not out.strip():
        return None
    env = Path(out.strip()) / PACKAGE
    py = env / "Scripts" / "python.exe" if WIN else env / "bin" / "python"
    if py.is_file() and _run([py, "-c", "import graphify"], 60)[0] == 0:
        return py
    return None


def render_block(root: Path, exe: Path, py: Path | None = None) -> str:
    """The note, with this computer's paths filled in. Without a known Python the
    paragraph that names it is left out, and the skill finds Python its own way."""
    text = (root / "skill-block.md").read_text(encoding="utf-8")
    if py is None:
        text = "\n\n".join(p for p in re.split(r"\n\s*\n", text) if "{PY}" not in p)
    else:
        text = text.replace("{PY}", py.as_posix())
    return text.replace("{BIN}", exe.parent.as_posix())


def ensure_skill(pin: str, exe: Path, change: bool, root: Path = ROOT) -> None:
    skill = skill_file()
    stamp = skill.parent / ".graphify_version"
    have = stamp.read_text(encoding="utf-8").strip() if stamp.is_file() else None
    whole = skill.is_file() and have == pin and (skill.parent / "references").is_dir()
    if not whole:
        if not change:
            raise SetupError(f"the graphify skill for {pin} is not in place ({skill.parent})")
        # graphify's own installer. It picks the right skill for this computer by itself.
        code, out, err = _run([exe, "install"], 120)
        if code != 0 or not skill.is_file():
            raise SetupError(f"`graphify install` failed: {_last(err or out) or 'no output'}")
    text = skill.read_bytes().decode("utf-8")       # bytes in, bytes out: line endings stay as they are
    if not re.search(r"^name:\s*graphify", text, flags=re.MULTILINE):
        raise SetupError(f"{skill} is not the graphify skill")
    want = add_block(text, render_block(root, exe, tool_python(find_uv())))
    if want != text:
        if not change:
            raise SetupError("the Solnest note is missing from the skill (run setup again)")
        tmp = skill.with_name(skill.name + ".solnest-tmp")
        tmp.write_bytes(want.encode("utf-8"))
        os.replace(tmp, skill)
    say("ok", "skill", f"{skill.parent} (graphify {pin}, with your-own-changes note)")


# ── the real test ──────────────────────────────────────────────────────
def test_build(exe: Path, root: Path = ROOT) -> None:
    """Build a graph of sample/ in a temp folder. Code only, so no AI is used."""
    with tempfile.TemporaryDirectory(prefix="solnest-graphify-") as tmp:
        work = Path(tmp) / "sample"
        shutil.copytree(root / "sample", work)
        code, out, err = _run([exe, "update", "."], 300, cwd=work)
        nodes = 0
        with contextlib.suppress(OSError, ValueError, AttributeError):
            nodes = len(json.loads((work / "graphify-out" / "graph.json").read_text(encoding="utf-8")).get("nodes") or [])
        if code != 0 or nodes < 1:
            raise SetupError(f"the test graph did not build: {_last(err or out) or 'no graph.json'}")
    say("ok", "test", f"built a graph of the sample folder ({nodes} items found)")


def fix_path(exe: Path) -> None:
    """The skill looks for `graphify` on PATH. uv can add its folder to the shell's start
    file (the same thing uv's own installer does)."""
    on_path = shutil.which("graphify")
    if on_path and Path(on_path).resolve() == exe.resolve():
        say("ok", "PATH", "the graphify command is found")
        return
    if on_path:
        say("--", "PATH", f"another graphify comes first on PATH ({on_path}). "
                          f"The skill note tells Claude to use {exe.parent}")
        return
    uv = find_uv()
    if uv and _run([uv, "tool", "update-shell"], 60)[0] == 0:
        say("--", "PATH", f"added {exe.parent} to PATH. Quit Claude Code fully and reopen it once")
    else:
        say("--", "PATH", f"{exe.parent} is not on PATH. The skill note tells Claude where graphify is")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Install or repair graphify and its Claude Code skill.")
    ap.add_argument("--check", action="store_true", help="only look and test, change nothing")
    ap.add_argument("--fix-path", action="store_true", help="also make sure graphify is on PATH")
    a = ap.parse_args()
    try:
        pin = pinned_version()
        if not (ROOT / "skill-block.md").is_file() or not (ROOT / "sample").is_dir():
            raise SetupError("skill-block.md or sample/ is missing from this folder")
        if os.environ.get(SKIP_TOOL):
            say("--", "graphify", f"{pin} not installed or tested ({SKIP_TOOL} is set)")
            return 0
        exe = ensure_program(pin, change=not a.check)
        ensure_skill(pin, exe, change=not a.check)
        test_build(exe)
        if a.fix_path and not a.check:
            fix_path(exe)
    except SetupError as e:
        say("!!", "graphify", str(e))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
