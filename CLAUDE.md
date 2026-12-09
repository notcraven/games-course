# Notes for Claude

Read `PROJECT-GUIDE.md` before changing anything.

- Verify every source (citation, figure, definition) against the original before it goes into a module. Nothing from memory.
- Course text is conversational, with contractions where people would naturally use them.
- Claude-written text: no em dashes, no "not X but Y" constructions.
- Audience is therapists; all client examples are adults.
- Every change must pass `tools/checks/accessibility.py`-style axe checks with zero violations before it's pushed. Pushing to `main` deploys to the live site.
- Run `git pull --rebase` before pushing: the narration workflow commits to `main`.
