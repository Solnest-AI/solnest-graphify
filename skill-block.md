## Your own changes (read first, every time)

Before anything else, read `~/.solnest/graphify/my-instructions.md` if it exists and
follow it. It holds this user's own changes to how this tool works, and it wins over the
defaults in this file.

When the user asks to change how this tool works for them (wording, tone, topics, steps,
defaults, what to include or leave out), write the change into that file in plain words,
create it if needed, and read it back to them. **Never edit this tool's own files for
that.** This tool updates itself automatically and replaces its own files, so a change
made there is lost on the next update. The graphs they built (the `graphify-out` folder
inside each project) and their instructions file are never touched by an update.

**graphify is already installed on this computer.** Its command is in `{BIN}`. Start
every command you run for this skill with `export PATH="{BIN}:$PATH"` (in PowerShell:
`$env:PATH = "{BIN};" + $env:PATH`), so this copy is found and no other.

**In Step 1 below, do not search for graphify and do not install it.** Use this Python:
`{PY}`. On Mac and Linux that means changing the first line of the Step 1 script from
`PYTHON=""` to `PYTHON="{PY}"` and running the rest as written.

Never install another copy of graphify and never upgrade it by hand, even if a step
below offers to: this skill and the program must be the same version, and the Solnest
setup keeps both in step. If graphify is missing or broken, open the folder
`~/solnest/graphify` and follow REPAIR in its `CLAUDE.md`.

graphify is made by Safi Shamsi (MIT license). It was set up on this computer, and is
kept up to date, by the Solnest AI setup in `~/solnest/graphify`.
