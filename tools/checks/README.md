# Site checks

Browser checks run against a local build. They need Playwright and axe-core:

```
pip install playwright && python -m playwright install chromium
npm install --prefix /tmp axe-core@4
python build.py
python tools/checks/accessibility.py        # axe audit of every page in _site, four reading setups; serves the site itself
                                            #   add a path prefix (modules/21) or --quick for a shorter run; exits 1 on any violation
python -m http.server 8765 -d _site &      # the checks below need this; restart after every build, since the build replaces _site
python tools/checks/stepper.py              # one-section-at-a-time view, reading settings, focus mode
python tools/checks/save_restore.py         # My progress: save, clear, bad file, restore on a fresh browser
python tools/checks/interactions.py         # quick check, practice, quiz, notes, glossary search
```

Screenshots go to /tmp/gwt-shots-*.png. `accessibility.py` and `contrast.py` find every page in `_site` on their own. The page lists inside the other scripts name Modules 1 and 2.

## Contrast (WCAG 2.1 AA)

Run with the local server on port 8765, after `python build.py`:

- `contrast.py`: axe color-contrast on every page in dark, light, and both focus modes, with hidden feedback, details, and the reading panel revealed. Saves axe's "needs review" items.
- `contrast_pixels.py`: measures each "needs review" item from rendered pixels (text vs. the real background behind the glyphs, worst 5%). Catches text over halftone dots, gradients, and highlight bands.
- `contrast_states.py`: 3:1 checks for form field edges and focus rings, plus text contrast while hovered. A control whose text mixes several colors (the module cards on the home page) can show a false hover result; check those pairs by hand.

Bar: zero failures from all three, plus `accessibility.py`.
