# Co-op Mode: project guide

Last updated: December 9, 2026.

## What this is

A free, self-paced web course for therapists on delivering evidence-based interventions through video games, building on Cort Craven's Game World Therapy blog. It runs on the same site engine as Beyond Acceptance (`notcraven/beyond-acceptance`), adapted for this course. Audience: therapists. Client examples: adults only.

## Where everything lives

| What | Where |
| --- | --- |
| Live site | https://games.creativemodecounseling.com/ |
| Repo | `notcraven/games-course`, branch `main` |
| Claude preview | https://claude.ai/artifact/HsQbfFQvMiorSBztsxoQY8 (slug `889bf317-e351-4807-aa1e-eabb33d5fd69`) |
| Module drafts | One Google Doc per module, generated from the site files with `tools/module_to_doc.py` |
| Project notes | claude.ai Project "Gabe-Based Therapy Course": `claude/course-build-notes.md`, `claude/course-writing-guide.md` |

DNS: a CNAME record for `games` pointing to `notcraven.github.io`, plus the custom domain set in repo Settings → Pages (source: GitHub Actions).

## Repo layout

```
build.py                    builds _site/ from content/ and templates/
content/curriculum.yml      parts, module titles, which modules are live
content/modules/NN/         lesson-K.md, module.yml, references.md
content/glossary.json       glossary entries
content/pages/              accessibility.md (and any future reading pages)
templates/                  Jinja templates
assets/                     css, js, fonts, images, audio (narration)
tools/module_to_doc.py      module files → HTML for a Google Doc draft
tools/check_citations.py    in-text citations vs. references.md for one module
tools/narration.py, make_audio.py   narration tagging and Kokoro audio generation
tools/checks/               Playwright and axe checks
```

## Building a module

1. Research and verify every source against the original (Crossref, PubMed, publisher pages). A source that can't be verified doesn't go in.
2. Write `lesson-K.md` files (one `##` per screen, `###` for a new screen inside a lesson, a `!!! keypoints "Key points"` block under every screen heading, one bolded key sentence per screen), `module.yml` (six objectives, opening case, lessons with a quick check each, five practice scenarios, ten-question quiz, case_return, six takeaways, closing, reflection), and `references.md`.
3. Quote any YAML value containing a comma inside `{text: ...}`, or any value containing ": ". build.py stops with an error when an answer is cut at a comma.
4. Set `live: true` in `content/curriculum.yml`. Add glossary terms.
5. `python build.py`, run axe in dark, light, and focus modes (zero violations), look at the pages.
6. Generate the Google Doc: `python tools/module_to_doc.py content/modules/NN out.html`, upload with Drive `create_file` as `text/html`.
7. Cort reviews before anything is published.

## Evidence labels

Every intervention gets one label, assigned by separating the skill from the delivery (Module 2): Established (the skill is well supported; the game explains or practices it), Emerging (controlled research has tested games for this purpose), Practice-based (clinical experience and theory without direct testing).

## Decisions

- Separate subdomain and repo from Beyond Acceptance (December 9, 2026).
- Course name: Co-op Mode (December 9, 2026; working title was Game World Therapy, which stays the blog's name). Progress files keep the internal ID `game-world-therapy` so older files restore.
- Writing rules: lean, concrete, conversational, contractions; no em dashes; no "not X but Y".
- Home hero: four generic game-object comic panels in `hero_svg()` (controller, pixel hearts and HP bar, save icon, LEVEL UP!). No game IP.
- Browser storage keys start with `gwt-` (December 9, 2026; previously `ba-`). An inline script in `templates/base.html` moves any old `ba-` keys to `gwt-` on first visit, and progress files and transfer codes with `ba-` keys still restore.
- Link-preview image: `assets/img/og-image.png` (1200 by 630), drawn from the home hero art by `tools/make_og_image.py`. Rerun that script if the course name, tagline, or hero changes.
- Accessibility gate: `python tools/checks/accessibility.py` checks every page in `_site` in four reading setups, serves the site itself, and exits non-zero on any violation. Add a path prefix (for example `modules/21`) or `--quick` for a shorter run.

## Open items

- Module 1's site-only additions (opening case, fifth scenario, takeaways, closing, case_return) need adding to its Google Doc.
