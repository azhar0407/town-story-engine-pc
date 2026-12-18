# Town Story Engine

Follow [AGENT.md](AGENT.md) and [README-FINAL.md](README-FINAL.md) for production.

## Finish every engine upgrade

Unless the user explicitly asks otherwise, complete these steps automatically after an upgrade.
Review the changes, verify the affected behavior, update README.md and relevant guides, and
run `.venv\Scripts\python.exe tools/finish_upgrade.py -m "Describe the upgrade" README.md <other paths>`
from the repository root. Supply only individual reviewed engine and documentation files.
Exclude unrelated work, episode content, credentials, local settings, videos and render caches.
Check the diff for sensitive content before invoking the script.

The only approved destination is private azhar0407/town-story-engine-pc on main.
Never force push. If publication fails, inspect the local and remote commits, repair the
cause and verify the remote commit and README before claiming success. Report the commit
ID, verification results and any remaining local changes. A video production task alone
does not trigger publication.
