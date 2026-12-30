# ClassBoard work log

One entry per session: date, who, what was done, problems and fixes, and what AI was used for. The report uses these notes.

## 30 December 2026, Wen Pin

**Done**

- Build step 1: project layout, `.gitignore`, `.gitattributes`, `GET /health` and its first test.
- Pinned the package versions in `requirements.txt`, so every instance installs the same ones.
- Made the GitHub repository public, so instances can clone it without a login.
- Build step 2: `storage.py`, the local setup script, register, login and logout, with tests for each.

**Changes from the plan**

- Roles changed. Wen Pin now writes the app code, Sean does all the AWS work and Dylan does design. The action plan still shows the old roles.
- Details the architecture document left open: passwords need at least 8 characters, emails are saved in lowercase, and display names can be up to 40 characters.
- Proposed, not agreed yet: make the board a free-form whiteboard where notes can be moved, connected and grouped. The submitted document describes a simple note board, so the report must explain this if we build it.

**Problems and fixes**

- Python 3.11 is not installed on Wen Pin's laptop, so step 1 was tested on Python 3.10. The servers use 3.11. Not fixed yet.
- Git was adding Wen Pin's personal email to commits in a public repository. GitHub blocked the push. Fixed by switching Git to the GitHub noreply address and redoing the one unpushed commit.

**AI use**

- Claude Code read the project documents, wrote the step 1 files and this entry, and ran the test.
- Claude Code wrote the step 2 code and tests, ran them, and checked register, login and logout on a running local copy.
