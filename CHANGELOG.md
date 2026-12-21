# Changelog

## 1.0.1

- Fixed startup registration on Python 3.9 by writing the updater script with consistent line endings.
- Setup checks that the Python launcher works before replacing a previous copy. It stops if the temporary folder cannot be created.

## 1.0.0

First release as its own GitHub repo.
- Install by pasting the repo link into Claude Code and saying "set this up".
- Installs the original graphify (version 0.8.36, by Safi Shamsi, MIT license) from PyPI and adds its skill to Claude Code. None of graphify's code is in this repo.
- Setup builds one tiny test map to prove it works. No accounts, no keys.
- The setup files live in `solnest/graphify` in your home folder.
- Updates install themselves once a day, in the background, from published releases only. graphify moves with each release to the version that release was tested with. If a new release fails its test, the old one is put back by itself.
- An update never touches the maps you built (`graphify-out` in your projects) or any file you added. Changes you ask for are kept in `~/.solnest/graphify/my-instructions.md`.
