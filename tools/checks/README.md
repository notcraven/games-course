# Site checks

Browser checks run against a local build. They need Playwright and axe-core:

```
pip install playwright && python -m playwright install chromium
npm install --prefix /tmp axe-core@4
python build.py
python -m http.server 8765 -d _site &      # restart after every build; the build replaces _site
python tools/checks/accessibility.py        # axe audit, light and dark, default and maxed reading settings
python tools/checks/stepper.py              # one-section-at-a-time view, reading settings, focus mode
python tools/checks/save_restore.py         # My progress: save, clear, bad file, restore on a fresh browser
python tools/checks/interactions.py         # quick check, practice, quiz, notes, glossary search
```

Screenshots go to /tmp/ba-shots-*.png. The page lists inside each script name Modules 1 and 2; add new modules as they go live.

## Contrast (WCAG 2.1 AA)

Run with the local server on port 8765, after `python build.py`:

- `contrast.py`: axe color-contrast on every page in dark, light, and both focus modes, with hidden feedback, details, and the reading panel revealed. Saves axe's "needs review" items.
- `contrast_pixels.py`: measures each "needs review" item from rendered pixels (text vs. the real background behind the glyphs, worst 5%). Catches text over halftone dots, gradients, and highlight bands.
- `contrast_states.py`: 3:1 checks for form field edges and focus rings, plus text contrast while hovered. A control whose text mixes several colors (the module cards on the home page) can show a false hover result; check those pairs by hand.

Bar: zero failures from all three, plus `accessibility.py`.
