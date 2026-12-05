---
name: fat-appstore
description: >
  FAT App Store, the app-submission department of FAT Agent (Fix, Audit, Test). A
  pre-submission audit for iOS and Android builds against the App Store Review
  Guidelines and Google Play policy, built from every rejection we have had. Three
  parts, all mandatory: a static scan of the project (usage strings, privacy manifest,
  SDK floors, target API, icon, screenshots, listing copy, tip jars, user-generated
  content precautions, trademarks, price words, other-platform mentions, ATT, remote
  code, demo account and demo video, entitlements, CI build env), a read of the open
  App Review and Play Policy status messages, and the live console checklist. Use before
  ANY submission or resubmission to App Store Connect or Play Console, after any
  rejection (to log the lesson and find what else would fail), or when the user asks to
  QA, check or audit an app build before release. Triggers on "preflight", "app store
  check", "fat appstore", "check before submitting", "will this get rejected", "why was
  my app rejected", "review guidelines check", "data safety", "TestFlight", "Play
  Console rejection".
---

# FAT App Store: get approved first time

Each rejection costs a review cycle (one to eleven days), and repeats bring Apple's
Extended Review warning. In 2026 a third of our rejections were repeats of something we
had already been rejected for. This department exists so a lesson is learnt once.

Read `${CLAUDE_PLUGIN_ROOT}/references/appstore/rejections.md` first. It is the log of every
rejection, its cause and the check that now catches it.

## 1. Read what the stores already said

Before scanning anything, read the open messages. Never resubmit over an unanswered thread.

- **App Store Connect > App Review.** With the user's logged-in Chrome, the session API
  returns every message: `GET /iris/v1/apps` (ids and names), then
  `/iris/v1/apps/<id>/resolutionCenterThreads` and
  `/iris/v1/resolutionCenterThreads/<id>/resolutionCenterMessages` (`messageBody` is HTML).
  Run these as `fetch()` from an appstoreconnect.apple.com tab and return condensed text
  (strip the boilerplate, return one message per call: tool output truncates at ~1KB).
  Check the provider name top-right first; multi-team accounts flip silently.
- **Play Console > each app > Policy status**, plus the developer home page banners
  (trader status, verification) and Publishing overview.
- Any new rejection: add it to the rejection log and turn it into a rule (section 5)
  before fixing the app. That is the whole point.

## 2. Run the static scan

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/appstore_preflight.py" <project_dir>
python "${CLAUDE_PLUGIN_ROOT}/scripts/appstore_preflight.py" <project_dir> --json .fat-work/appstore.json
```

Exit 1 on any blocker. Stdlib only; Pillow adds the screenshot and icon checks. It writes
`.fat-work/appstore.json` automatically when the folder exists, with a `punchlist` array
(module `appstore`) for the FAT punch list.

Report blockers grouped by guideline, fix them, re-run until clean. A clean run is
necessary, not sufficient.

If the app is a remote-URL shell (Capacitor `server.url`), the UI lives in another repo:
run the scan on the web app's repo as well, because account deletion, user content,
tip links and trademarks live there.

What it checks, and the rejection behind each:

| Check | Guideline | Born from |
|---|---|---|
| Usage strings, incl. third-party SDKs (Stripe, Cast) | 2.1(a), ITMS-90683 | Banh Mi Locator crash on Take Photo; Appening Stripe camera key |
| Privacy manifest | 5.1.2, ITMS-91053 | Upload blocker since May 2024 |
| SDK floor (Xcode 26 now, 27 from Apr 2027) and iOS 15 target | Upload rules | |
| Play target API 36 (37 from Aug 2027) | Target API policy | Banh Mi Locator updates blocked |
| 1024 icon opaque, no alpha | ITMS-90717 | |
| Screenshots: sizes, Android status bar | 2.3.10 | Banh Mi Locator (twice) |
| Listing: placeholders, trademarks, price words in name/subtitle/keywords, other platforms | 2.3, 5.2.1, 2.3.7, 2.3.10 | Manager 11, tipping app, poker app |
| Support URL shows real contact details | 1.5 | Manager 11 forums URL |
| Account deletion in app | 5.1.1(v) | |
| Sign in with Apple beside social login | 4.8 | |
| Tip jars and donation links | 3.1.1 | Banh Mi Locator (twice) |
| Anti-steering ("buy on the website") | 3.1.1 / 3.1.3 | Manager 11 Season Pass risk |
| User-generated content: terms, filter, report, block | 1.2 | Manager 11 (twice) |
| Ads: ATT request present and not gated, age rating Advertising, AD_ID | 2.1, 2.3.6, 5.1.2 | Manager 11 1.0.4 and 1.0.6 |
| Remote UI, live-update plugins, dlopen/performSelector, remote scripts, eval | 2.5.2, 4.2 | Banh Mi Locator 1.1.4 |
| Demo account notes; OTP/2FA/email verification not exempted | 2.1(a) | Manager 11 1.0.6 |
| Hardware or local-device apps need a physical-device demo video link | 2.1 | CastAway 1.0.0 |
| Gambling, contests, prizes | 5.3 / Play RMG | Poker app, tipping app |
| Version string pinned in CI | ASC | Manager 11, client shop app |
| Gitignored .env with build vars missing in CI | 2.1(a) | Banh Mi Locator white screen |
| Push entitlement; restricted entitlements | Capabilities | Vend16 1.1, client Tap to Pay |
| Signing hygiene (cert churn, keychain) | | Banh Mi Locator CI |
| Old WebView syntax target; 16 KB pages; sensitive Android permissions | Play | client apps |
| Store parity: CI-generated icon/splash | Play Misleading Claims | Manager 11 |
| Data safety and App Privacy labels per SDK | Play User Data / Apple | client incident app |
| IAP review pipeline | 3.1.1 | Manager 11 (a month of lost revenue) |
| Your own store docs naming an open gap | | Manager 11 1.2 |
| Declarative lessons (`appstore_rules.json` + private lessons) | various | see rule `lesson` fields |

## 3. Do the live checks

The scan prints them under LIVE CHECKS. Do every one in the consoles (Chrome, logged in)
or hand the exact list to the user. The ones that have cost us:

- **Media Manager sweep.** App Review sees what is uploaded, not the repo. Open
  `.../distribution/ios/version/inflight/media-manager/iphone` and `/ipad`, expand every
  size row and locale, zoom the top strip of every thumbnail (Android chrome = dark band,
  clock left, triangle and battery right), check for trademarks and stale UI. Replace a bad
  set by Delete All, then upload one at a time (concurrent uploads land out of order). iPad
  13" accepts 2048x2732; a phone capture padded onto that canvas has passed review.
- **Age rating** answered in full, including Advertising (any ads SDK means Yes), Social
  Media, AI chatbot, gambling, user content.
- **App Privacy and Data safety** declare every SDK's data as collected and shared (the
  scan lists them). Analytics SDKs send an IP-derived approximate location. A Data safety
  fix needs no new binary: Publishing overview > send changes for review.
- **IAP states.** `GET /v1/apps/<id>/inAppPurchasesV2?fields[inAppPurchases]=name,productId,state`
  must show APPROVED or WAITING_FOR_REVIEW. READY_TO_SUBMIT, MISSING_METADATA and
  DEVELOPER_REJECTED are invisible in production. The first consumable must go with a
  version (POST `/v1/reviewSubmissionItems` with `inAppPurchaseVersion`); the first
  non-consumable cannot be attached by API at all: click Add for Review on the product, then
  pick that draft on the version page. Each product needs its own purchase-screen review
  screenshot. Paid Apps agreement, banking and tax must be active. After approval, check the
  store from a production device.
- **App Review Information.** Demo account that signs in with no code, email confirmed, data
  seeded, terms flow working; notes pasted in full and read back; demo video link when the
  app needs hardware, a second device or moderation flows.
- **Play:** Policy status clean, App content complete (App access, Ads, Content rating with
  user-interaction answers, Target audience), trader status declared (all developers by
  February 2027 or apps are removed), products ACTIVE, testers on Google accounts, one
  production release at a time.

## 4. Walk the app like the reviewer

Apple reviews on an **iPad Air 11-inch** even for iPhone-first apps. On a clean iPad and a
clean iPhone: fresh install, ATT prompt on the first screen, sign up, accept terms, sign in
as the demo account, every main flow, every permission prompt, a purchase in sandbox,
report and block on user content, delete the account. Record it on a physical device when
any part depends on hardware or moderation; Apple asks for that video anyway.

## 5. Learn from every rejection

When a rejection arrives:

1. Copy the full message into `references/appstore/rejections.md` (date, app, version,
   guideline, cause). Client names stay out of the public repo; describe the app instead.
2. Add a rule to `scripts/appstore_rules.json` when a regex over the listing, source,
   config or CI can see it. Fields: `id`, `guideline`, `scope` (listing, listing-short,
   listing-ios, ui, source, config, ci), `pattern`, optional `unless`, `status`,
   `priority`, `title`, `fix`, `lesson`. Private rules go in `.fat-work/appstore-lessons.json`
   in the project or `~/.fat-agent/appstore-lessons.json`; both merge automatically.
3. Needs logic: add a `check_*` method and a test that reproduces the rejection.
4. Console-only: add it to `live_checklist()`.
5. Reply in App Review the same day, say what changed and where to see it, and attach the
   video if one was asked for. Metadata-only fixes (age rating, screenshots, support URL)
   need no new build: edit, then Update Review and Resubmit.

## Replying to App Review

Short, specific, verifiable: what was wrong, what changed, how to see it in the submitted
build, and the demo account if relevant. If the UI is served live and the fix is already
deployed, say so and ask for a re-review of the same build. Never argue the guideline;
show the fix.

## Report

Use the case-file voice of FAT Agent: verdict line, blockers by guideline with evidence and
the lesson behind each, then the live checklist with what you verified and what the user
must do. No em dashes anywhere.
