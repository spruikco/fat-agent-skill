# The rejection log

Every App Store and Google Play rejection we have had, what caused it, and the check that
now catches it. Read this before any submission: in 2026 a third of our rejections were
repeats of something we had already been rejected for. Apple says so too: "Repeated
submissions of apps with these issues will result in extended review times."

Rejections are pulled from App Store Connect (App Review messages) and Play Console
(Policy status, Inbox). Apps by Spruik are named; client apps are described.

## Apple, 2026

| Date | App, version | Guideline | What happened | Caught by |
|---|---|---|---|---|
| 21 Jul | Football tipping app 1.0 | 2.3.10 | Metadata named another platform | `third-party-platforms-listing` |
| 21 Jul | Football tipping app 1.0 | 5.2.1 | Content resembling FIFA | `ip-trademarks-listing`, `ip-trademarks-ui` |
| 21 Jul | Football tipping app 1.0 | 2.1(a) | "Join now to win" looped back to the login page | live: iPad walk-through; `gambling and contests` |
| 4 Aug | Banh Mi Locator 1.0 (41) | 2.3.10 | Metadata named another platform | `third-party-platforms-listing` |
| 4 Aug | Banh Mi Locator 1.0 (41) | 2.1(a) | Crash: Profile > tap photo > Take Photo (no camera usage string) | `usage strings` (P0) |
| 12 Aug | Banh Mi Locator 1.0 (43) | 2.3.10 | **Repeat.** iPad 13" screenshots in Media Manager still had the Android status bar | `screenshots` + live Media Manager sweep |
| 19 Aug | Manager 11 1.0 (21) | 1.2 | Chat, forums and DMs without terms, filter, report and block. Our own store doc named the gap in July | `user-generated content` (P0), `own docs` |
| 24 Aug | Manager 11 1.0 (21) | 5.2.1 | Content resembling FIFA | `ip-trademarks-*` |
| 26 Aug | Manager 11 1.0 (21) | 5.2.1 | **Repeat.** Evidence was our own World Cup screenshots still in Media Manager | `ip-trademarks-listing` + live sweep |
| 26 Aug | Manager 11 1.0 (21) | 1.2 | **Repeat.** Precautions still incomplete | `user-generated content` |
| 28 Aug | Banh Mi Locator 1.1.0 (50) | 3.1.1 | "Buy us a banh mi" tip link, not In-App Purchase | `tip jar` (P0) |
| 2 Sep | Manager 11 1.0.1 (22) | 2.1(a) | Agree button unresponsive after sign-in (review account pinned to "terms not accepted") | live: demo account walk-through |
| 2 Sep | Manager 11 1.0.1 (22) | 1.5 | Support URL pointed at in-game forums | `support URL` |
| 22 Sep | Banh Mi Locator 1.1.4 (56) | 3.1.1 | **Repeat.** Tip link again | `tip jar` |
| 22 Sep | Banh Mi Locator 1.1.4 (56) | 2.5.2 | Code able to change behaviour after review. Came with an Extended Review warning. Cause (found 5 Dec): the self-hosted Capgo updater, which later pushed a whole redesign (1.2.2) to store installs over the air. Fixed in 1.2.2 by excluding it from iOS (`ios.includePlugins`), refusing iOS on the update server and a CI guard on the Podfile | `remote code` (P0 when the updater ships in the iOS build), `remote-code-live-update` |
| 30 Sep | CastAway 1.0.0 (106) | 2.1 | Information Needed: demo video on a physical iPhone showing every feature and permission prompt. Sat unanswered for five weeks | `demo video` |
| 16 Nov | Manager 11 1.0.4 | 2.3.6 | Automated: the build had AdMob, the age rating said no advertising | `ads` live check |
| 26 Nov | Manager 11 1.0.6 (27) | 2.1(a) | Reviewer asked for a code: the demo account's email was unconfirmed | `demo account` |
| 28 Nov | Manager 11 1.0.6 (27) | 2.1 | ATT prompt never appeared on iPad (it fired when the phone-only banner loaded) | `ATT` |
| 30 Nov | Poker app 1.0 (14) | 2.3.7 | Subtitle said the app was free | `price-in-name-subtitle` |

Ten of the eleven Apple rejections that list a review device name an **iPad Air 11-inch
(M3)**. Apple reviews iPhone apps on an iPad. The `iPad` live check exists for that.

## Google Play, 2026

| Date | App | Policy | What happened | Caught by |
|---|---|---|---|---|
| 8 Aug | Manager 11 | Misleading Claims | CI-generated android/ shipped the default Capacitor icon | `store parity` |
| 13 Aug | Client incident app | User Data (Data safety) | GA4 sent an IP-derived approximate location the form did not declare | `privacy labels` live check |
| 31 Aug onwards | Banh Mi Locator | Target API | Updates rejected until the app targets API 36. The production build already targeted 36; an old 1.0.0 release left active on the closed testing (Alpha) track kept the flag alive. Fixed 5 Dec by putting 1.2.2 on both tracks | `Play target API` (P0), test-track live check |
| 5 Dec | Banh Mi Locator | Play automatic protection | Upload refused: automatic protection needs minSdk 24, the bundle had 23 | `Play minSdk` |
| Dec | Banh Mi Locator | App quality (DEX optimisation) | Obfuscation at 1%, below Play's 25% threshold; visibility limited from Feb 2027. R8 on also cut the install from 8.9 MB to 3.4 MB | `Play DEX optimisation` |
| 17 Nov | Poker app | Real-Money Gambling, Games and Contests | Simulated gambling blocked in Algeria, Iran, Libya, Qatar, Syria and Yemen. Cleared by dropping those markets from country targeting | `gambling and contests`, live check |

## Other expensive lessons (not rejections, same cost)

- **Products never submitted.** Manager 11's IAPs sat unsubmitted from 7 Aug to 2 Sep 2026;
  production StoreKit returned an empty store with no error. The first consumable AND the
  first non-consumable can only be reviewed attached to a version (the API refuses the
  non-consumable; add it from the product's page, then pick the draft on the version page).
- **Review notes never pasted.** CastAway's App Store Connect notes field held 28 characters
  while 3,705 characters of notes sat in the repo. Read the field back after pasting.
- **Third-party SDK usage strings.** Appening's upload was flagged (ITMS-90683) because the
  Stripe SDK needs a camera usage string even though our code never opens the camera.
- **White screen from CI env.** Banh Mi Locator TestFlight build 11: gitignored .env, no
  values in Codemagic, blank app on device.
- **Version trains.** A build only attaches to a version with the same marketing version,
  and regenerated ios/ projects reset it to 1.0.
- **Restricted entitlements.** Tap to Pay was granted for development only; App Store
  builds failed until Apple granted distribution.
- **Forced updates.** Don't force an Android update until Play shows 100% rollout: 20
  Manager 11 players looped on the update card for an hour (19 Nov 2026).

## Adding a lesson

1. Pull the full rejection text (App Store Connect > App Review, or Play Console > Policy
   status / Inbox) and add a row above.
2. If a regex over the listing, source, config or CI can catch it, add a rule to
   `scripts/appstore_rules.json` (public) or `.fat-work/appstore-lessons.json` /
   `~/.fat-agent/appstore-lessons.json` (private, client names allowed there).
3. If it needs logic, add a `check_*` method to `scripts/appstore_preflight.py` with a test
   in `tests/test_appstore_preflight.py` that reproduces the rejection.
4. If no file can show it, add it to the live checklist in `live_checklist()`.
5. Every rule carries its `lesson`, so the report says why it matters.
