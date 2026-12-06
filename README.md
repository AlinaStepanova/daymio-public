# daymio-public

Public web pages for the [Daymio](https://github.com/AlinaStepanova/Daymio) period-tracking app, served via GitHub Pages. The app source repo stays private; only these pages are public.

- `/` — home page: what Daymio is, why it exists, screenshots, store links
- `/privacy/` — privacy policy (linked from the app; used for Play Console, App Store Connect, RevenueCat)
- `/whats-new/` — release notes
- `/delete-data/` — how to delete your data
- `/impressum/` — legal notice

Plain static HTML, no build step. Dark mode is handled per-page via `prefers-color-scheme`.

## assets/

- `fonts/` — Inter, WOFF2 subsets, licensed under the OFL (`assets/fonts/OFL.txt`)
- `img/screens/` — screenshots converted from the app repo's `docs/screenshots/` by `tools/make_assets.sh <path-to-my_days>`
- `icons/` — made from the app icon by the same script
- `badges/` — store badges, downloaded unmodified: Apple's from Apple's marketing tools (toolbox.marketingtools.apple.com; [guidelines](https://developer.apple.com/app-store/marketing/guidelines/)), Google's from https://play.google.com/intl/en_us/badges/
- `img/og.png` — social preview image, rendered from `tools/og.html`:

  ```bash
  "$HEADLESS" --hide-scrollbars --allow-file-access-from-files --window-size=1200,630 --screenshot=assets/img/og.png file://$PWD/tools/og.html
  ```

## tools/

- `check_site.py` — acceptance checker: `python3 tools/check_site.py` (its tests: `python3 -m unittest tools/test_check_site.py`)
- `behavior_test.html` — in-browser behavior test of the home page; the run command is in its header comment:

  ```bash
  "$HEADLESS" --no-first-run --user-data-dir=<tmp> --allow-file-access-from-files --window-size=1400,1000 --virtual-time-budget=4000 --dump-dom file://$PWD/tools/behavior_test.html | grep -o 'RESULT:[^<]*' | head -1
  ```

- `make_assets.sh` — regenerates fonts, screenshots and icons from the app repo
- `og.html` — source of `assets/img/og.png`

`HEADLESS` is a machine-specific path to a headless Chromium shell, e.g. `~/Library/Caches/ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-mac-arm64/chrome-headless-shell`.
