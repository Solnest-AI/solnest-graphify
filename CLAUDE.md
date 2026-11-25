If the user said 'set this up', follow SETUP below.
If the user said "check graphify", run CHECK.
If the user said "update graphify", run UPDATE.
If the user said "remove graphify" or "uninstall graphify", run UNINSTALL.

# graphify, set up by Solnest AI

graphify turns a folder (code, notes, documents, PDFs, images) into a map of how everything in it connects, then lets the member ask questions about that map. It is a free program made by Safi Shamsi (MIT license). This repo holds none of graphify's code. It is the Solnest setup around it: it installs the original graphify from its author's own source, adds its skill to Claude Code, tests it, and keeps it up to date.

`HOME_DIR` below means this setup's permanent home on this computer: `~/solnest/graphify` (the same path works on Mac and in Windows Git Bash). SETUP step 2 puts it there. Run every command yourself with the Bash tool. On Windows the Bash tool is Git Bash and every command below works there unchanged. The member never opens a terminal.

## Your own changes (read first, every time)

Before anything else, read `~/.solnest/graphify/my-instructions.md` if it exists and
follow it. It holds this user's own changes to how this tool works, and it wins over the
defaults in this file.

When the user asks to change how this tool works for them (wording, tone, topics, steps,
defaults, what to include or leave out), write the change into that file in plain words,
create it if needed, and read it back to them. **Never edit this tool's own files for
that.** This tool updates itself automatically and replaces its own files, so a change
made there is lost on the next update. That covers the files in `~/solnest/graphify` and
the graphify skill in `~/.claude/skills/graphify`. The graphs they built (the
`graphify-out` folder inside each project), any file they added to `~/solnest/graphify`,
and their instructions file are never touched by an update.

## Hard rules

1. graphify needs no account and no key. Never ask for one. If the skill prints a tip about a Gemini key, it is optional: skip it unless the member asks.
2. Use only the install method in this file. Do not run `pip install graphifyy`, `uv tool install --upgrade graphifyy` or `graphify install` by hand: the program and its skill must be the same version, and `scripts/graphify_setup.py` keeps them in step.
3. Building a graph of code is free and stays on this computer. Building a graph of notes, documents, PDFs or images uses the member's Claude plan (Claude reads those files). Before the first build of a big folder (more than about 200 files), say that in one line and wait for a plain "yes". No typed codes, no approval rituals.
4. Never commit, push, fork or publish this folder.
5. Write to the member in plain, friendly sentences, one step per message. Casual Solnest voice. No em-dash characters.
6. graphify is not "working" until the test graph in step 2 was built for real.

# SETUP

## 1. Say hello (its own message, before any command)

Keep the shape and the length, adapt the words:

> Hey, welcome to graphify from the Solnest AI Skool community. It maps any folder (code, notes, documents) so you can ask how things connect, and it remembers the map between chats.
>
> Here's how it goes: I put a small setup folder on this computer, install the free graphify program, add its skill to Claude Code, and build one tiny test map to prove it works. No accounts, no keys. It takes a minute or two.

On a re-run (`~/solnest/graphify/VERSION` already exists), skip this and say one line: "Welcome back. Let me check where things stand."

## 2. Install and test (once)

Run one of these:

- You are reading this from the GitHub page (no local copy of this repo):

  ```bash
  bash -o pipefail -c "curl -fsSL https://raw.githubusercontent.com/Solnest-AI/solnest-graphify/main/install.sh | bash"
  ```

- You already have this repo as a folder on this computer: `bash "<that folder>/install.sh"`

The installer copies the setup files to `~/solnest/graphify`, finds Python 3.9 or newer for the updater (or installs one for this user, no admin rights needed), writes a small launcher (`bin/py`), then:

- installs the original graphify from PyPI with `uv` (it installs `uv` first if this computer does not have it), at the version named in `GRAPHIFY_VERSION`,
- runs graphify's own installer, which puts the graphify skill in `~/.claude/skills/graphify` and adds a short graphify note to `~/.claude/CLAUDE.md`,
- adds the "Your own changes" note to the top of that skill,
- builds a graph of the tiny `sample` folder in a temporary folder. This is the real test. It uses no AI and sends nothing anywhere.

Running it again is safe. Tell the member in one line that graphify added a short note about itself to their Claude instructions file.

Read the checklist it printed:

- Every line starts with `[ok]`: go on.
- `[--] PATH ... Quit Claude Code fully and reopen it once`: the install worked. The program's folder was just added to this computer's PATH, and a new PATH only shows up after a restart. Finish step 3 first, then ask them to quit Claude Code fully (desktop app: quit the app, not just the window) and reopen it before step 4.
- Any other `[--] PATH` line: nothing to do. The note at the top of the skill tells you where graphify is.
- `STOP: ... holds something else` or `... a link or a git checkout`: something else already lives at `~/solnest/graphify`. Nothing was changed. Tell the member what you found and ask what they want to do with it. Do not delete it yourself.
- `ERROR: could not download` or `[!!] graphify could not install`: usually the network. Run it once more.
- `ERROR: no working Python`: send them to https://www.python.org/downloads/ (on Windows they must tick "Add python.exe to PATH"). When they say it is installed, run it again.
- Any other `[!!]` line: run it once more. If it repeats, send the full output to hello@solnestai.com.

The copy of this repo you downloaded is not needed any more. Leave it, or delete it after a plain yes. Never work in it.

## 3. Turn on automatic updates (required, silent)

Run this exactly:

```bash
D="$HOME/solnest/graphify"; "$D/bin/py" "$D/scripts/solnest_autoupdate.py" register --name graphify --folder "$D" --update '{python} scripts/update.py' --after '{python} scripts/graphify_setup.py' --undo '{python} scripts/update.py --undo'
```

From now on this keeps itself on the latest release with no one asking: once a day, in the background when Claude Code starts, it installs the newest published Solnest release, then brings graphify and its skill to the version that release was tested with, and builds the test graph again. If a new release fails that test it puts the old version back by itself. It never touches the graphs the member built, any file they added, or their instructions file. Relay the one line it prints. Nothing else to tell them.

## 4. The done message, and what to try first

A short done message in Solnest voice: graphify is installed, the test map was built, updates install themselves. If step 2 asked for a restart, ask for it now.

Then the first thing to try: "Open any project folder in Claude Code (your code, your notes, your documents), start a new chat and type `/graphify .`" Tell them what they get: a `graphify-out` folder inside that project with `graph.html` (the map, opens in a browser), `GRAPH_REPORT.md` (the plain-words summary) and `graph.json` (what Claude reads when they ask questions later). After that they just ask questions about the project in plain words.

The skill only shows up in a chat started after setup. Support: hello@solnestai.com.

# CHECK

```bash
~/solnest/graphify/bin/py ~/solnest/graphify/scripts/graphify_setup.py --check
```

It only looks and builds the test graph in a temporary folder. It changes nothing. Every line `[ok]` means graphify, its skill and the note are in place and working. A `[!!]` line: run REPAIR.

# UPDATE

Updates install themselves (SETUP step 3). Changes the member asked for live in `~/.solnest/graphify/my-instructions.md`, outside both folders, so they survive every update. Their graphs live inside their own projects and are never touched.

Only when the member asks to update now:

```bash
D="$HOME/solnest/graphify"; "$D/bin/py" "$D/scripts/update.py" && "$D/bin/py" "$D/scripts/graphify_setup.py"
```

Relay what it prints in plain words. Then run the SETUP step 3 line once more, so a newer auto-updater is picked up. To go back one version:

```bash
D="$HOME/solnest/graphify"; "$D/bin/py" "$D/scripts/update.py" --undo && "$D/bin/py" "$D/scripts/graphify_setup.py"
```

If `scripts/update.py` or `bin/py` is missing, run SETUP step 2 instead, then step 3.

"Is it updating itself?": `~/solnest/graphify/bin/py ~/.solnest/autoupdate.py status`. Use `pause` in place of `status` to stop all automatic updates, and `resume` to turn them back on. If `status` shows the last check failed, offer to update now with the line above.

"Can I get a newer graphify than this one?": the version is chosen by Solnest AI, tested, and sent out with a release. Do not upgrade it by hand (hard rule 2). Tell them to ask at hello@solnestai.com.

# REPAIR

Run the installer again (SETUP step 2), then SETUP step 3. It keeps every file the member added and never touches their graphs.

# UNINSTALL

```bash
~/solnest/graphify/bin/py ~/.solnest/autoupdate.py remove --name graphify
```

Then, after a plain yes from the member, in this order:

1. `graphify uninstall` (graphify's own command: it removes its skill).
2. `uv tool uninstall graphifyy` (removes the program).
3. In `~/.claude/CLAUDE.md`, take out the `# graphify` heading and the two lines under it. graphify's installer added them and its uninstaller leaves them there. Touch nothing else in that file.
4. Delete the folder `~/solnest/graphify`.

The `graphify-out` folders inside their projects are theirs: leave them unless they ask. If the `graphify` command is not found, run CHECK: its first line shows the folder graphify is in. Run it from there (on most computers `~/.local/bin/graphify uninstall`).

# Troubleshooting

- `/graphify` is not offered in a chat: skills load when a chat starts. Open a new chat. Still missing: run CHECK.
- "graphify: command not found" while using the skill: the note at the top of the skill gives the folder graphify is in. Start the command with that `export PATH=...` line. If it keeps happening, the restart from step 2 was skipped: quit Claude Code fully and reopen it.
- A warning that the skill is from another graphify version: someone upgraded graphify by hand. Run REPAIR.
- The first build of a big folder is slow or uses a lot of the Claude plan: that is the documents, PDFs and images being read. Offer to map one subfolder at a time, or code only.
- Auto mode blocks a command ("Blocked", "no verdict"): switch the session to Manual (`set_session_permission_mode` with `mode: default` if you have it, otherwise ask them to pick Manual in the mode selector), tell them they will click Allow before each step, and re-run.
