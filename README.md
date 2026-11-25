# graphify, set up by Solnest AI

graphify maps any folder (code, notes, documents, PDFs, images) so Claude can show you how everything in it connects and answer questions about it. The map is saved inside the folder, so Claude still has it in your next chat.

graphify is a free program made by Safi Shamsi. This page is the Solnest AI setup for it: it installs the original, adds it to Claude Code, tests it and keeps it up to date.

## What you need

- The Claude Code desktop app (or Claude Code in a terminal), on a paid claude.ai plan. Mac or Windows.
- An internet connection for setup. About 500 MB of free disk space.
- No other accounts and no keys. graphify costs nothing.
- Good to know: mapping code is free and stays on your computer. Mapping notes, documents, PDFs or images uses your Claude plan, because Claude reads them. Claude tells you before a big one.

## Set it up in 3 steps

1. **Copy this page's link.**
2. **Paste it into Claude Code and say "set this up".** Claude installs graphify, adds its skill, builds one tiny test map to prove it works, and turns on automatic updates. It takes a minute or two.
3. **Try it:** open any project folder in Claude Code, start a new chat and type `/graphify .`

You get a `graphify-out` folder inside that project: `graph.html` (the map, opens in your browser), `GRAPH_REPORT.md` (a plain summary of what is in there and how it connects), and the saved map Claude reads later. After that, just ask questions about the project.

## Good to know

- **Updates install themselves.** Once a day, when Claude Code starts, this quietly moves to the newest Solnest release, and graphify moves with it to the version that release was tested with. You never have to ask.
- **An update never wipes your own things.** The maps you built stay in your projects, and any change you asked Claude to make to how graphify works for you stays exactly as it is.
- **Want it to work differently?** Just tell Claude ("always skip the node_modules folder"). It remembers.
- **What setup puts on your computer:** a small folder, `solnest/graphify`, in your home folder; the graphify program (and `uv`, the free installer it comes with, if you do not have it); the graphify skill in Claude Code; a short note about graphify in your Claude instructions file (graphify's own installer adds it); and, only if needed, one line in your shell start file so the `graphify` command is found.
- **Easy to remove.** Say "remove graphify" in the `solnest/graphify` folder.

## Who made what

graphify is by Safi Shamsi, under the MIT license. None of its code is in this repo: setup downloads it from PyPI, its author's own source. See [THIRD-PARTY.md](THIRD-PARTY.md).

## Support

Email hello@solnestai.com. Brought to you by **Solnest AI** for the Solnest AI Skool community.

---

Claude: someone pasted this link and said "set this up". Read [CLAUDE.md](https://raw.githubusercontent.com/Solnest-AI/solnest-graphify/main/CLAUDE.md) in this repo and follow its SETUP section, one step per message. You run every command yourself. graphify needs no key: never ask for one.
