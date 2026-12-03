# Today's Call

**A free training app that tells you what kind of day to have at the gym, then builds the workout.**

Each morning you spend 20 seconds on a check-in (sleep, soreness, energy), and Today's Call makes one call: **Rest**, a normal **Volume day**, or a **Heavy day** when you're fresher than usual. Then it builds the day's workout from your own split, with suggested weights from your recent lifts.

**[Open the app →](https://johnellis420.github.io/todays-call/)** · Free · No account · No ads · Your data never leaves your phone

![Today's Call on iPhone: the morning check-in, the day's call and workout, the week plan, and dark mode](docs/screenshots.png)

## What makes it different

- **Readiness without a wearable.** The call is scored against *your* usual sleep, energy and soreness, not a generic chart, and it learns how much sleep you actually need.
- **Heavy and volume days stay balanced.** Each split day takes turns: never two heavy sessions in a row, and a heavy day comes due after two volume days. Workouts are logged by what you actually did, even if you go against the call.
- **Your routine, not a template.** Upload or log your normal split; plans follow what you actually do, with double progression on volume days and a top set plus warm-ups on heavy days.
- **Smart details:** weights adjust for exercise order, a plate counter for barbell lifts, stretch-position exercises for each muscle, weekly sets per muscle (including side/rear delts and lats/upper back), deload suggestions, cut-pace advice, fuel timing around your lift, cardio logging, and badges.
- **Safe for beginners.** New lifters get 4 weeks of moderate weights before any heavy days.
- **Private by design.** No server, no account, no tracking. Everything stays in your phone's storage; back it up to a file whenever you like.

## Install on a phone

Open the site, then:
- **iPhone (Safari):** Share → Add to Home Screen
- **Android (Chrome):** ⋮ menu → Add to Home screen / Install app

It opens full screen and works offline.

## How it's built

A single static page with no build step and no server:

- `index.html`: the whole app (HTML, CSS, JavaScript)
- `sw.js`: service worker for offline use and update prompts
- `manifest.webmanifest`, `icons/`: home-screen install
- `fonts/`: Inter and Barlow Condensed (SIL Open Font License), bundled so nothing loads from third parties
- `tests/`: browser tests
- `docs/`: screenshots

Hosted on GitHub Pages.

## Install on iPhone: do it before setup

On iPhone, the Home Screen app keeps its own storage, separate from Safari, and Safari can erase a site's data after about a week without a visit. The app asks iPhone users to add it to the Home Screen before setup, and warns anyone with a log in a Safari tab to save a backup, install, and restore.

## Tests

Browser tests live in `tests/` (Playwright + pytest, phone-sized headless Chromium). They cover setup, check-in, logging, reload, backup and restore (with undo), day rollover, the kg switch, offline reload, the daily call rules, beginner guardrails, light and dark mode, tap sizes, and layout on 375/390/440 px screens.

```
pip install pytest playwright && python3 -m playwright install chromium
python3 -m pytest tests -q
```

## Releasing a change

1. Edit the files.
2. Bump `APP_VERSION` in `index.html` and `VERSION` in `sw.js` (a test fails if they differ).
3. Run the tests. All must pass, including the offline one.
4. Push to `main`. Phones that have the app open get an "Update" banner.

## License

Copyright © 2026 John Ellis. **All rights reserved.** The code is public so you can see how the app works, but it isn't open source: you may not copy, redistribute or republish it without permission. See [LICENSE](LICENSE). The bundled fonts keep their own open font licenses.

## Disclaimer

Today's Call gives general fitness guidance, not medical advice. Readiness calls and weight suggestions are rules of thumb. Protein guidance follows the International Society of Sports Nutrition position stands.
