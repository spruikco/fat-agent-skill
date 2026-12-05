# Changelog

## [3.16.1] - 2026-12-05

### FAT App Store: lessons from fixing the open store issues
- An over-the-air updater (Capgo, Capawesome, Ionic live updates) that ships in the iOS
  binary is now a P0 blocker, not a warning. It passes when `ios.includePlugins` in
  capacitor.config leaves it out. This was the real cause of Banh Mi Locator's 2.5.2
  rejection.
- New `Play minSdk` check: Play automatic protection refuses bundles below minSdk 24.
  Reads the app module and variables.gradle only, not bundled plugin modules.
- New `Play DEX optimisation` warning when the release build has R8 off.
- Live checks: every Play testing track must carry the new build (an old Alpha release
  kept a target-API flag alive), and simulated gambling apps should drop the markets
  Play restricts.
- Fewer false positives: audit, council, spec and plan docs are not store copy; working
  notes in unfenced listing docs are skipped; folders like `ios-orig` are not uploaded
  screenshots; a "no objectionable content" acknowledgement when posting counts as terms.
- Tests: pytest 1624 (7 new App Store), legacy 302.

## [3.16.0] - 2026-12-05

### FAT App Store: a new department, built from our own rejections
- New companion skill `fat-appstore` and command `/fat-appstore`: the iOS and Google
  Play pre-submission audit. It folds in and replaces the standalone appstore-preflight
  skill (which now ships the same script).
- `scripts/appstore_preflight.py`: importable `Scan` class, JSON output with a
  `punchlist` array (module `appstore`), `.fat-work/appstore.json` written
  automatically, exit 1 on blockers, P0 to P3 priorities, every finding carries the
  lesson behind it.
- New checks, each from a real rejection (App Store Connect and Play Console history,
  Jul to Dec 2026, 20 Apple rejections and 4 Play enforcements read):
  user-generated content without terms, filter, report and block (1.2); trademarks in
  the listing and UI (5.2.1); price and "free" in name, subtitle or keywords (2.3.7);
  Android and Google Play in iOS copy, reading only the store copy in mixed docs
  (2.3.10); support URL with no contact details (1.5); ads SDK with no ATT request, ATT
  gated behind a device, sign-in or banner condition, and the age rating Advertising
  answer (2.1, 2.3.6); remote-URL shells, live-update plugins, dlopen and remote
  scripts (2.5.2, 4.2); demo accounts behind OTP or email verification with no
  exemption in the notes; hardware and local-device apps with no demo video link (2.1);
  gambling and contests (5.3, Play RMG); third-party SDK usage strings (ITMS-90683);
  1024 icon alpha; anti-steering copy; marketing version not pinned in CI; gitignored
  build env missing in CI; push and restricted entitlements; signing churn; old WebView
  build targets; 16 KB pages; sensitive Android permissions; open gaps written in your
  own store docs.
- Lessons are data: `scripts/appstore_rules.json` holds declarative regex rules, and
  private lessons merge in from `.fat-work/appstore-lessons.json` and
  `~/.fat-agent/appstore-lessons.json`.
- `references/appstore/rejections.md`: the rejection log, each mapped to the check that
  now catches it. Ten of eleven dated Apple rejections named an iPad.
- Live checklist for App Store Connect and Play Console, including trader status
  (required by February 2027), IAP review states and the first non-consumable route.
- SDK floors move on their own: Xcode 27 from late April 2027, Play API 37 from
  31 August 2027.

### Google, GEO and AEO, December 2026
- Google-Extended is a training and grounding token, not an answer bot: it no longer
  scores or raises P1, and it is gone from the access-log bot list (it has no user agent).
- AI bots grouped as search/index (scored), user-triggered, agents and training. Added
  OAI-AdsBot, Claude-SearchBot, Claude-User, Claude-Agent, Perplexity-User, Google-Agent
  and Google-GeminiNotebook.
- Update timeline: September 2026 spam update (24 Sep) and November 2026 core update
  (10 Nov); December 2026 core update noted as pre-announced; November 2024 length fixed.
- New checks: robots.txt answering 429 or 5xx (P1); AI agents refused in access logs
  (P2); Cloudflare managed robots and Content-signal (info); agent readiness (CAPTCHA on
  cart and checkout, clickable divs, unlabelled fields, P3); Favorites button rename;
  underscores in URLs (P3). Back button hijacking no longer flags open-in-app handoffs.
- llms.txt is no longer scored and a missing file is not flagged (no engine documents
  reading it); quality checks still run when one exists.
- `references/google-guidelines.md`: rewritten AI optimisation section (2 Dec 2026
  guide), Jun to Dec 2026 change table, Search Console generative AI exclusion control,
  AI Overviews and AI Mode clicks in Search Console, Bing AI Performance, attribution
  and factuality page, and an evidenced vs folklore list. SKILL.md 1.18, 1.20, 1.24,
  1.26 and 1.27 updated; FID removed.

Tests: pytest 1610 (36 new App Store, 22 new GEO), legacy 302.

## [3.15.0] - 2026-11-12

### The case file: a new default report
- `scripts/case_file_report.py` renders the audit as a FAT Agent case file in
  the fatagent.app house style: night background, manila papers, stamps, the
  agent artwork and the site's typefaces (Bowlby One, Special Elite, Archivo,
  JetBrains Mono). One self-contained HTML file, phone to desktop, prints to
  an A4 PDF. Sections: cover with the verdict line, the verdict paper (grade,
  category meters, counts by priority), priority evidence cards with raw
  exhibits and the fix, the numbers strip, every remaining finding by
  department, the ordered plan, sign-off.
- `--notes case_notes.json` is the agent's layer: verdict, summary, extra
  hand-verified findings with evidence, `drop` for false positives,
  `reprioritise`, stats and the plan. Artwork ships in `assets/report/`
  (six WebP files, 380KB) and is embedded in the report.
- SKILL.md: the case file is now the default report; Word and PowerPoint on
  request.
- Print has its own layout: full-bleed pages, a running footer, a margin on
  every page, one evidence card per row, and no card, row or heading split
  across a page break.

### Lessons from the Football Pro Directory audit
- `sitewide.py`: new P0 **Pages serving a server error message with HTTP 200**
  (`error_pages_200`). A PHP fatal, memory-limit or database error printed in
  place of the page with a 200 status, counted across the crawl. Intermittent
  ones never show on a single fetch.
- `google_guidelines`: an unfilled `{{ placeholder }}` no longer counts as
  unedited AI output on client-rendered templates (Vue, Angular, Alpine,
  Handlebars), where mustache tags in the HTML are the framework's syntax.
- `sitecrawl.py`: an inline `<svg><title>` is no longer appended to the page
  title (it inflated title lengths and broke duplicate-title matching).
- `lighthouse.py`: reads the Lighthouse JSON as UTF-8 (it crashed on Windows).
- Tests: pytest 1555 passing.

## [3.14.1] - 2026-10-30

### `tag_check.py --serve-proxy` and `--proxy`
- The public-only proxy can run as its own service (`--serve-proxy HOST:PORT`,
  refusals logged to stderr) and a run can use it (`--proxy URL`). This is for
  a browser on a network with no route out: it can then only reach the proxy,
  so even a compromised browser cannot skip the check. FAT HQ now runs Chrome
  this way. With `--proxy`, `blocked_private` is empty in the report; the
  service's log has the refusals.

## [3.14.0] - 2026-10-30

### One product on fatagent.app
- The landing site and FAT HQ are now one app on **https://fatagent.app**.
  HQ serves the marketing pages (`site/build.py` output, vendored by HQ), so
  sign-up, log-in and pricing all stay on one domain. `site/build.py` now
  defaults `FAT_SITE_URL` to https://fatagent.app and links sign-ups to the
  same origin; the nav gains "Log in". fatagent.netlify.app and
  fathq.prodimus.com.au redirect there (the old HQ host still answers the
  upload API and the Stripe webhook).
- `fat_hq.py`: default base is https://fatagent.app (a saved base is kept),
  and `upload` sends `.fat-work/tag_check.json` for HQ's tracking history
  (`--tag-check PATH`, `--no-tag-check`).

### `tag_check.py --public-only`
- For server-side runs against URLs other people supply. Every browser
  request (HTTP, HTTPS, WebSocket, redirects) goes through a built-in proxy
  that resolves the host itself, refuses private, loopback, link-local and
  CGNAT addresses and any port but 80/443, and connects only to the address
  it vetted, so DNS rebinding cannot swap it. Loopback is forced through the
  proxy, UDP WebRTC and QUIC are off. Refused hosts are listed in
  `summary.blocked_private`.
- `FAT_CHROME_FLAGS` adds browser flags (HQ's container uses
  `--no-sandbox --disable-dev-shm-usage`); the DevTools connection ignores
  any `HTTP_PROXY` in the environment.
- Conversions are de-duplicated (Google Ads sends each one to two endpoints).

### Fixed
- The landing site source no longer hard-codes "222 checks" (the build always
  replaced it with the live count, so the live site was right; the source
  now uses a placeholder).

### Tests
- `tests/test_tag_check.py` 32 (proxy refusals, private ranges, and a real
  headless run proving a public-only browser cannot reach a local server).

## [3.13.0] - 2026-10-29

### Added: rendered tag check (`scripts/tag_check.py`)
- Loads pages in headless Chrome, Edge or Chromium over the DevTools
  Protocol with a small built-in WebSocket client, so it stays stdlib only
  (no Playwright). `FAT_CHROME` overrides the browser path; no browser means
  exit 2 and the manual check in SKILL.md 1.8b.
- Records every request and classifies loads and hits for GA4 (including
  batched POST bodies and server-side GTM on a custom domain), GTM, Google
  Ads (conversion label vs remarketing), Universal Analytics, Meta Pixel (GET
  and multipart POST), LinkedIn Insight, TikTok, Microsoft Ads UET,
  Pinterest, Snapchat, Clarity and Hotjar. Also reads
  `window.google_tag_manager`, `dataLayer` gtag calls (config and consent
  defaults) and `fbq` pixel state.
- Tracking beacons are blocked after being recorded by default, so an audit
  never adds visits or conversions to client data (`--allow-hits` to send
  them). GA4 retries a blocked batch with the same `_p`/`_s`, so hits are
  de-duplicated on those; without it, blocking faked double counting on
  every site tested.
- Simulates the tab being hidden before reading, the same flush a leaving
  visitor triggers, so batched GA4 events are captured.
- Findings (module `tag_check`, punch-list ready): no hits at all (P1); tag
  loads but sends nothing (P2, Meta Pixel P1, softened when Consent Mode
  defaults to denied); GA4 events but no page_view (P1); same GA4 ID or
  Meta Pixel sending page_view more than once per load (P1); UA still
  installed (P2); several GA4 properties collecting (P3); and for each
  `--pages` thank-you URL, no conversion event (P1).
- `summary.render_only_tags` lists every tag the raw-HTML check could not
  see (typically GTM-injected Meta, Ads, LinkedIn, TikTok).
- Tested live on officeworks.com.au, koala.com and frankgreen.com: tags
  GTM injects found, one clean page_view each after de-duplication.

### Changed: analytics in `analyse-html.py`
- "No analytics tracking detected" is now high (P1), was low. On a detected
  SPA it is medium with a pointer to `tag_check.py`, because the tags may be
  injected client-side.
- New `analytics.tag_ids` (GTM, GA4, Google Ads, UA, Meta Pixel IDs from
  library URLs, the GTM snippet, `gtag('config')`, analytics.js and
  `fbq('init')`) and `analytics.duplicate_tags`.
- New high issues: the same GTM container, GA4 config, gtag library or Meta
  Pixel installed more than once; only Universal Analytics installed (dead
  since 1 July 2024). New low issue: leftover UA next to GA4.

### Tests
- `tests/test_tag_check.py` (29, including an end-to-end run in a real
  headless browser against a local page, skipped when none is installed).
  Full pytest run: 1531 passing.

## [3.12.0] - 2026-10-20

### Added: FAT Design, the design department
- New skill `skills/fat-design/SKILL.md` and `/fat-design` command. A six-lens
  design-taste audit (product design, copywriting, typography, craft,
  interaction, animation) that runs over a URL, a screenshot or frontend code,
  names every weak decision in the lens's vocabulary, ranks findings by cost
  (harm x frequency x reach) into P0 to P3, writes three-part briefs (job,
  change, consequence) and can make the highest-value repair then verify it.
  Where `fat-agent` checks SEO, security, speed and accessibility as code,
  `fat-design` checks whether the screen feels designed rather than generated.
- References in `references/design/`: `lenses.md` (the six checklists),
  `briefs.md` (the brief and the P0 to P3 pricing), `ai-features.md` (slop
  tells, the subtract-first three-pass edit, the last-mile check, and two
  extra passes for AI features: what the agent exposes and whether it earned
  the trust to act), `report-template.md`.
- Design P0 and P1 findings join the shared punch list under module `design`
  when a FAT Agent audit exists for the same site.
- Method informed by Matthew Blode's Taste Training course; checklists
  refreshed against its October 2026 rewrite (48 lessons, including the new
  craft lessons on choosing a look under constraints and giving a layout room
  to breathe).
- Landing site: new /design/ page, a home section for the design department,
  and a Design link in the nav. The dossier stays code-derived and says so.

### Also in this release
- Section 1.31 "Claims, disclosure and trust consistency" and
  `references/claims-and-conversion.md` (claims vs reality, security.txt
  consistency, sub-processor completeness, vendor naming, mobile conversion
  at 390px, analytics firing, site-wide metadata inheritance, paint cost).

## [3.11.0] - 2026-10-09

Lessons from a real audit of txsports.com.au, a Next.js 16 shop on nginx
behind Cloudflare.

### Fixed: false positives and broken calls
- `pagespeed.py` called `v5/runPagespeedTest`, which 404s. It now calls
  `v5/runPagespeed` (SKILL.md and references updated). A keyless 429 says the
  shared quota is exhausted and points to `--api-key`/`PAGESPEED_API_KEY` or
  `lighthouse.py`.
- `sitecrawl.py` fetched robots.txt with Python's default User-Agent, which
  Cloudflare's Browser Integrity Check answers with 403, and the stdlib read
  that 403 as "disallow everything" (1 page crawled, 0 indexable). robots.txt
  now uses the crawl's `--user-agent` and RFC 9309: any 4xx means allow all,
  only 5xx or unreachable means disallow all, and the blocked rows say why.
- Cloudflare Email Obfuscation links (`/cdn-cgi/l/email-protection`) are no
  longer crawled or reported as broken internal links (it produced a bogus P0
  with 408 affected).
- `punchlist.py update` scoped auto-resolution to the module only, so merging
  audits of several pages of one site resolved page A's findings because page
  B did not repeat them (38 false resolutions, including a P0). Scores files
  now carry `page_url` (analyse-html.py and calculate-score.py pass it
  through, or use `update --page`), items record their page, and only the
  rescanned page's items auto-resolve. Items on the site URL keep their old
  ids; older punch lists keep working (unscoped items are adopted by the first
  page that reports them again).
- Structured data: `@type` is checked against a bundled list of every
  schema.org type (v30.1), so `SportsActivityLocation`, `SportsTeam` and the
  rest are no longer "Unknown @type". `https://schema.org/X` forms count.
- `local_seo` treats every LocalBusiness subtype (131, e.g.
  SportsActivityLocation, SportingGoodsStore, ProfessionalService) as
  LocalBusiness, reads `@graph`, and no longer crashes on `@type` lists.
- noindex on checkout, cart, basket, account, login, register and thank-you or
  order-confirmation pages is a P3 note, not a P0 that caps the grade at 59
  (meta robots and `X-Robots-Tag`).
- `dns_infra`: an `alt-svc` advertising h3, or a Cloudflare response, counts as
  HTTP/2+; the TLS check also negotiates ALPN. When nothing can confirm it,
  the finding is "HTTP/2 support unverified" instead of "not detected".
- `js_bundle` recognises framework build output (`/_next/static/`, `/_nuxt/`,
  `/_astro/`, `/_app/immutable/`) as bundled, so Turbopack's hash-named chunks
  no longer get "No bundler detected".
- `i18n` only asks for hreflang when the site is multilingual (language
  switcher, several languages in lang attributes or Content-Language, or
  several locale path prefixes).
- `email_deliverability`: DKIM selectors cannot be listed from DNS, so a miss
  on the common selectors is now "DKIM not verifiable from DNS (selectors
  unknown)" at P3, with a provider hint from the SPF record (SES, Microsoft 365,
  Google, SendGrid, Mailgun, Mailchimp). More selectors are tried (selector2,
  dkim, smtp, s1, s2, k2, mandrill, everlytickey1/2, mxvault).
- `ecommerce`: "Missing Product structured data" is only raised on product
  pages (Product schema, `og:type` product, a `/product(s)/` path, or a single
  add-to-cart control with a price), not on the home page, landing pages, blog
  posts or checkout. The PDP depth checks use the same signal.

### Added: checks
- `ecommerce`: "Merchant listing enhancements missing in Product schema" (P2)
  lists missing `image`, `description`, `offers.hasMerchantReturnPolicy` and
  `offers.shippingDetails` (Organization-level policies count).
- `schema_validator`: BreadcrumbList entries other than the last without an
  `item` URL (Google's "Missing field 'item'") are a P2.
- `sitewide`: when most pages canonicalise to another host, one P2 explains it
  (domain migration in progress or misconfigured canonical base URL) instead
  of a silent "0 indexable".

## [3.10.2] - 2026-09-24

Found by auditing FAT Agent's own website with FAT Agent.

### Fixed
- Skip links: any early in-page link with a `skip` class counts, not only
  links to `#main` or `#content`.
- Placeholder copy: flagged only for real placeholder patterns (`[placeholder]`,
  "insert your text here", "your content here", Lorem ipsum), not any short
  sentence containing the word "placeholder".

## [3.10.1] - 2026-09-24

Found by running FAT Agent against FAT HQ's own pages.

### Added
- `fat_agent_cli.py audit --profile auto`: the page decides which modules run
  (detection already existed behind `analyse-html.py --modules auto`). Adds the
  Google guidelines, AI search, E-E-A-T, technical SEO, content depth and
  crawlability modules, and only runs shop, local, PWA and i18n checks where the
  page shows them. FAT HQ's scheduled checks use it.
- `fat_hq.py upload` sends the punch list's open items (site-wide crawl and
  every module), so HQ shows the whole case, not just one page. `--no-punchlist`
  to skip.

### Fixed
- Shop detection used the words "shopify" and "woocommerce", so an agency page
  saying "we build Shopify sites" got Product-schema P1s. It now matches platform
  fingerprints (cdn.shopify.com, Shopify.theme, woocommerce plugin assets and
  body classes, wc-block).

## [3.10.0] - 2026-09-24

### Added: FAT HQ (optional hosted dashboard)
- `scripts/fat_hq.py` (stdlib): `login <key>`, `upload`, `status`, `logout`.
  Uploads `.fat-work/scores.json` to FAT HQ, taking the site URL from the punch
  list. When `.fat-work/gsc_dates.json` (a `gsc_fetch.py --dimension date`
  export) exists, its daily clicks and impressions go too; `--no-gsc` skips it.
  Keys live in `~/.fat-agent/hq.json` (mode 600) or `FAT_HQ_KEY`.
- `/fat-hq` command: connect, upload or show status.
- SKILL.md: "Send to FAT HQ" after the punch list update. Upload only when the
  user has connected HQ; never invent or echo keys.
- HQ itself (private repo spruikco/fat-hq) keeps every audit, charts the score
  and Search Console traffic against Google's updates, shows what was fixed,
  what's new and what came back, re-checks chosen pages on a schedule, emails on
  new P0s, regressions and score drops, and makes client reports. Finding ids
  match `punchlist.py`, so HQ and the local punch list agree.

The plugin stays free and fully usable without HQ.

### Fixed
- `dns_infra` SSL check uses a verified TLS handshake (Python `ssl`) instead of
  the `openssl` binary. Machines without openssl (most Windows installs,
  slim containers) no longer report "SSL certificate invalid or missing" as a
  P0 for every site; a connection that fails outright is "not assessed" rather
  than a P0; wrong-hostname certificates are now caught.

## [3.9.0] - 2026-09-24

Lessons from a real audit of vend16.com, a server-rendered Node marketing site
behind Caddy.

### Fixed: false positives
- `analyse-html.py` tracks `<th>` per table. A page with several tables that all
  have header cells (including `<th scope="row">`) is no longer flagged.
- `<title>` inside inline `<svg>` is the graphic's accessible name. It is no
  longer counted as a duplicate document title or read as the page title.
- JSON-LD types walk `@graph` and top-level arrays, so a single
  `{"@context", "@graph": [...]}` script reports every type instead of
  `unknown`. Stray whitespace after a JSON-LD script no longer produces a false
  "Invalid JSON-LD" block.
- `--fetch` falls back to GET when HEAD fails or returns 4xx/5xx, so security
  headers are still read on servers that answer HEAD with 404/405.
- `--fetch --url` with no HTML file now GETs and analyses the page. Empty input
  is an error instead of a report full of "missing title, no h1, no lang".
- Preconnect is only recommended when the page loads third-party
  render-critical origins (stylesheets, fonts, blocking scripts). New fields
  `third_party_render_origins` and `preconnect_needed`; scoring no longer
  penalises fully first-party pages. Same rule in the `performance` module.
- `&display=swap` on a Google Fonts URL, and `font-display: swap|optional|fallback`
  in inline `@font-face`, count as font-display handled.
- Analytics detection recognises self-hosted Umami (`data-website-id`), Plausible,
  Fathom, Simple Analytics, Matomo (`_paq`), PostHog and Cloudflare Web
  Analytics (`data-cf-beacon`).
- The `links` module only counts `target="_blank"` links as missing noopener, and
  `rel="noreferrer"` counts as noopener everywhere.
- SVGs inside an `aria-hidden="true"` ancestor, or with `role="presentation"`/`none`,
  are treated as decorative. Nested `<svg>` counts once.
- `lighthouse.py` falls back to `npx -y lighthouse` when the CLI is not installed.
- `pagespeed.py` explains HTTP errors (API key, quota, URL form) instead of
  dumping Google's raw HTML, rejects URLs without a scheme, and reads
  `PAGESPEED_API_KEY`.

### Added: checks
- `redirects.py`: plain `http://` answering 200 instead of a 301 to https is P1
  (`http_not_redirected`), with the empty-body case called out.
- `analyse-html.py --fetch`: HEAD erroring while GET returns 200 is a P2 finding.
- `technical_seo`: a noindex page whose canonical points at another URL
  (login/signup pages canonicalised to the homepage) is flagged as conflicting.
- `sitemap`: non-HTML entries such as `llms.txt` are flagged.
- `ai_search`: an `llms.txt` whose links repeat the same URL is flagged.
- `suggest_schema.py`: Organization `logo` uses a square mark (apple-touch-icon or
  a large/SVG icon), never the 16:9 `og:image`, and an existing wide logo is
  called out. Subscription offers get a `UnitPriceSpecification` with
  `billingDuration` (`P1M`/`P1Y`).

### Guidance
- SKILL.md: http must 301 to https, HEAD should mirror GET, account pages are
  noindex with no homepage canonical, sitemaps list HTML only, square logo plus
  `sameAs`, subscription pricing, and never recommend ratings without genuine
  reviews.
- `references/performance-budgets.md`: new "Rendering-bound pages" section. When
  the main-thread breakdown is mostly Style & Layout, `content-visibility:auto`
  on below-the-fold sections, self-hosted fonts and `srcset` took a real page
  from mobile 83 to 98 (FCP 3.4s to 1.1-1.3s).

## [3.8.5] - 2026-09-24

### Changed: model judges are advisory until proven (evaluation-driven)

An honest evaluation on spruik.co (`site/jev-eval/REPORT.md`) found the local
OpenJev judge (Qwen2.5-3B) made results worse. It agreed with hand-labelled
keep/improve/prune verdicts 57% of the time, versus 95% for FAT's code-diff +
Search Console rule with no model. It would have kept 14 template pages, and
fan-out matching was at chance (AUC 0.52).

- `jev.py doorway`: model scores from local or hosted judges are reported
  as an advisory signal and no longer change verdicts. Pass `--trust-judge`
  after validating a judge on your own labelled pages. Claude (agent mode)
  answers stay trusted. Pages earning clicks are kept.
- The diff detects clusters that vary by service within a fixed place
  (`/sydney/{service}/`) using a place list, and judges those pages' own
  text against the real place. Previously it stripped the local content
  and asked about the service as if it were the location.
- `--workers` defaults to 1 for local servers (one GPU queues requests).
- spruik.co triage on the new defaults: keep 31 / improve 55 / prune 462.
- Tests: 1092 passing.

## [3.8.4] - 2026-09-24

### Added
- Platform fix guides for **Shopify, Wix, Squarespace, Webflow and BigCommerce**
  (`references/platform-fixes/`): titles and metas, canonicals and faceted
  URLs, redirects, robots and sitemaps, structured data, images, security
  headers (honest about what each platform can't set), performance, Search
  Console, and a "what you can't fix here" table.
- `site/`: the FAT Agent landing page (live at fatagent.netlify.app) and the
  code-rendered trailer (`site/promo/promo2.py`).

## [3.8.3] - 2026-09-24

- The judge client sends a real User-Agent. Cloudflare-fronted Jev-compatible
  hosts (e.g. Codiv's free hosted OpenJev) returned 403 to the urllib
  default.
- SKILL.md 1.30 gains a "choosing a judge" guide for users without a GPU:
  agent mode (default, zero setup), hosted TypeSafe Jev, free hosted
  Jev-compatible APIs, Google Colab, local OpenJev. README documents the
  judge layer.

## [3.8.2] - 2026-09-24

- Version bump so installed plugins pick up the 3.8.1 follow-up fixes (verifiable-fact question, unique-word keep rule, discriminating `ping`).

## [3.8.1] - 2026-09-24

### Changed — OpenJev tested end to end; judge design hardened

Ran OpenJev locally (Qwen2.5 on an RTX 4060) against spruik.co and fixed
what that exposed:
- **Diff-first doorway judging.** Each templated page is compared with a
  sibling from the same template (place names masked, fuzzy sentence
  match, truncated tail ignored). Only the unique sentences go to the
  model, and pure-template pages are decided in code. That was 47 of 78
  sampled spruik.co pages, with no model call.
- **Concrete question wording** with the location written in, over
  plain-text state. The abstract wording made Qwen 1.5B say yes to
  everything and 3B say no to everything. The concrete wording
  discriminates on 3B: generic 0.00, place name only 0.00, real local
  detail 0.98.
- **"Verifiable fact" question** ("could a reader check at least one fact
  only true of X: an address, a named local business or client, a
  landmark, a local price?", which excludes the bare place name, "local
  experts" claims and unnamed testimonials). It scored 9/11 on control
  cases with Qwen2.5-3B, getting all negatives right. Known miss: evidence
  that is *only* a named client. `ping` now checks the backend actually
  discriminates.
- A page needs 40+ unique words to earn **keep**. One localised line in a
  template caps it at **improve**.
- Full spruik.co run on OpenJev (RTX 4060): 659 templated pages, 271 model
  calls, 141k tokens → keep 41 / improve 150 / prune 468. Caveat: pages
  with rotated template sentence variants (spintax-style) can still reach
  keep. Spot-check keeps.
- `--backend auto` checks that a configured local server is up and
  otherwise falls back to TypeSafe, then agent. It never blocks.
- Reference §6b documents the tested OpenJev setup: use 3B not 1.5B, keep
  bfloat16 (float16 breaks Qwen), and uv's CPU torch shadowing CUDA.

Tests: 1090 passing.

## [3.8.0] - 2026-09-24

### Added — model judgments via Jev, OpenJev or the agent (no key required)

- **New `scripts/jev.py`:** a stdlib client for the System One API
  (`POST /v1/systemone`), with retries on 429/529 honouring `retry-after`,
  parallel workers, and an on-disk answer cache. Two tasks:
  - `doorway`: judges templated pages for genuine local substance (Noul)
    and originality (Score), then combines that with GSC into a per-URL
    keep / improve / prune with reasons.
  - `fanout`: asks whether shortlisted pages actually answer each fan-out
    sub-query, replacing word-overlap "mentions".
- **Three backends, same questions:** hosted TypeSafe Jev
  (`TYPESAFE_API_KEY`), any Jev-wire-compatible local server such as OpenJev
  (`--base-url`, no key), or **agent mode**. Agent mode exports a sampled
  question batch for the agent running the audit to answer, then reads it
  back. The audit never requires a key.
- The crawler stores a `main_excerpt` (the first 1,500 chars of main
  content) so pages can be judged without re-fetching.
- SKILL.md 1.30 and reference §6b: backends, agent-mode answer format,
  OpenJev setup, accuracy caveats.

Tests: 1086 passing.

## [3.7.1] - 2026-09-24

### Added — full-fidelity Search Console data

- **New `scripts/gsc_fetch.py`:** exports Search Console Performance data
  straight to disk via the API, paginating 25,000-row batches. GSC MCP
  servers cap rows (the one tested returns at most 500), which silently
  truncated page-level triage: 500 vs 1,532 pages on the first real site.
  Reuses an OAuth login an MCP server already saved (refresh-token
  exchange, saved file untouched) or takes `--access-token`;
  `--list-sites` shows readable properties.
- SKILL.md: drop diagnosis now checks the weekly impressions shape and
  Manual Actions before calling a drop algorithmic.

### Fixed
- `gsc.py` and `update_impact.py` loaders read MCP-wrapped exports
  (`{"_meta", "data": {"rows": [...]}}`). Previously they loaded 0 rows.

Tests: 1072 passing.

## [3.7.0] - 2026-09-24

### Added — Google guidelines compliance (spam policies, doorway detection, 2026 doc changes)

Audits were passing sites that Google's 2024-2026 core and spam updates were
demoting. The biggest gap: nothing looked across pages for the templated
city/suburb/service pages that the doorway and scaled content abuse policies
target, and several checks still reflected pre-2024 guidance.

**New module `google_guidelines` (always-on, page-level):**
- Spam policies: unedited AI output and unfilled `[City]`/`{{keyword}}`
  placeholders (P1), conditional JS redirects (P1), **back button hijacking**
  via popstate redirects (P1, policy added Apr 2026, enforced 15 Jun 2026),
  hidden text (P2, verify), location-list stuffing (P2), keyword repetition
  (P3 at 4-6%, P2 above 6%), affiliate links without `rel="sponsored"` (P2),
  generic filler phrasing (P2).
- Indexing: `noindex` robots meta in `<body>` (P0, honoured since Mar 2026),
  HTML over Googlebot's 2MB indexing limit (P1).
- Titles and snippets: stuffed titles/meta descriptions (P2), truncation and
  too-short descriptions (P3), `nosnippet`/`max-snippet:0` also removing the
  page from AI Overviews (P3).
- SERP presentation: retired rich-result markup, including **FAQPage (retired
  7 May 2026)**, HowTo, SearchAction and the June 2025 retirements (P3,
  informational); missing or SVG-only favicon; no WebSite site-name markup
  on the homepage; future-dated or inverted structured-data dates.

**Site-wide (`sitewide.py`):**
- **Templated near-duplicate pages (doorway risk)** — `sitecrawl.py` now
  stores a 64-bit simhash of each page's main content (word bigrams, with
  nav/header/footer/aside excluded) and `sitewide.py` clusters them, reporting
  URL shapes like `/local/seo-agency-in-{*}/ (240 pages)`.
- **Large share of site is templated (scaled content risk)** at 30%+ of
  indexable pages.
- Trailing-slash duplicates, keyword-stuffed titles, possible site reputation
  abuse sections, retired rich-result markup at scale, and missing
  titles/H1s/meta descriptions plus length problems.
- Clustering is seed-based (every member within 8 bits of its seed), so
  unrelated templates can't chain together; groups sharing a URL shape are
  reported as one template.
- Crawl DB gains `main_word_count`, `simhash`, `schema_types` and `headings`
  columns.
  Older DBs still work; re-crawl to get the doorway checks.

**Search Console cross-reference:** `sitewide.py --gsc` joins a GSC page
export to the crawl. Each templated group is triaged **keep / improve /
prune** by real clicks and impressions, and indexable pages with zero
impressions are flagged.

**New — `scripts/update_impact.py`:** lines a GSC clicks-by-date series (or
SEMrush `domain_rank_history`) up against every Google update window since
Mar 2024 and reports the before/after change, worst first. Drops of 20% or
more become findings.

**New — `scripts/fanout.py` (AI search query fan-out):** builds typed
sub-queries per seed (templates, optional live Google Autocomplete, optional
agent-written Qforia-style set, or seeds from top non-branded GSC queries)
and scores whether the site answers each with a page or section. Exports the
set for `ai_visibility.py` so off-site citation share can be checked on the
same fan-out. The crawler now stores H2/H3 headings for this.

**New reference `references/google-guidelines.md`:** update timeline Mar
2024 to Sep 2026 (incl. the Jun and Aug 2026 spam updates), spam policy →
FAT check map, retired vs live rich results, drop-diagnosis playbook and
report wording rules, plus AI search: what Google says vs what the
studies show (fan-out, brand mentions, local sources). SKILL.md 1.27 to 1.29.

### Changed
- `suggest_schema.py` no longer emits `SearchAction` (sitelinks search box
  removed Nov 2024) and ranks FAQPage P3 with an honest caveat.
- `seo-checklist.md` meta description guidance: Google sets no limit, about
  120-160 characters for display.

Tests: 1066 passing (60 new).

## [3.6.0] - 2026-08-18

### Added — deeper AI-search intelligence + opt-in exposure probe

Follows v3.5.0's live citation checker with the surrounding signals: off-site
entity grounding, whether the bots actually visit, where the citations come
from, and a hygiene probe for leaked files.

**AI search (`ai_search`, findings-only — score buckets unchanged):**
- **Live Wikidata lookup** on the detected brand/entity name (from JSON-LD
  Organization → og:site_name → title). A Wikidata/Wikipedia entry is the
  strongest off-site grounding signal for AI recognition; absence is flagged.
  An errored or skipped lookup returns "unknown" — never a false negative.
- **llms.txt quality, not just presence** — validates H1 title, a summary, and
  ≥3 curated Markdown links; a present-but-thin manifest is now flagged.

**AI visibility (`ai_visibility`):**
- **Channel categorisation** — top-cited domains split into **community
  platforms** (Reddit, Quora, YouTube, G2, Trustpilot, …) vs **competitor
  sites**, so the finding names both the pages to out-answer and the community
  channels to earn a presence on. Surfaced in the summary and as two findings.

**New — `scripts/ai_crawler_logs.py` (module `ai_crawler_logs`):** parses
Nginx/Apache access logs (file, `-` stdin, or piped `zcat`) and reports which
AI bots actually crawl — per-bot hits, last-seen, sample paths, status mix.
Findings: no answer bot seen at all (P2, a discovery gap when nothing's
blocking them), some answer engines missing (P3), and a bot spending its budget
on 4xx/5xx (P2). The ground-truth companion to the robots.txt posture check.

**New — `scripts/exposed_paths.py` (module `exposed_paths`):** opt-in,
same-origin hygiene probe for well-known leaked files (`.env`, `.git/config`,
SQL dumps, config backups, `.aws/credentials`, `phpinfo`, `server-status`).
Gated behind `--confirm` / `FAT_ALLOW_ACTIVE_PROBE=1`, SSRF-guarded, fixed
curated list (no fuzzing), one GET per path with a polite delay, no cross-origin
redirects — for sites you own or are authorised to audit. Credential files are
P0 (rotate + remove); soft-404s served at 200 are filtered out. Missing
`security.txt` noted P3.

### Tests
- +37 (Wikidata/llms wiring, channel split, log parser, exposure probe incl.
  SSRF + soft-404 filtering) = **1006 passing**.


## [3.5.0] - 2026-08-18

### Added — live AI visibility (AEO/GEO citations) + security depth

**AI visibility: measure the outcome, not just readiness.** The `ai_search`
module says whether a site *can* be cited; the new layer says whether it *is*.

- **`scripts/ai_visibility.py`** — runs a query set through the Perplexity API
  (`PERPLEXITY_API_KEY`, semrush.py-style redaction; exits `{"available":
  false}` without a key) and reports **citation rate**, **citation rank**,
  **share of voice**, and the **top-cited domains** — the sources answer
  engines actually trust for the site's own topics. Findings (module
  `ai_visibility`) flow into the punch list: never cited across ≥3 queries is
  P1, under ~a third is P2, competitor-source intel is P3. `--save-history`
  appends to `.fat-ai-visibility-history.json` so citation rate is trackable
  audit-over-audit.
- **SKILL.md 1.24** — query-set construction (GSC opportunity keywords →
  money pages → brand controls), the browser spot-check fallback when no key
  is available (Perplexity / ChatGPT search / Google AI Mode), and the
  **citation simulation**: answer each query from the target page alone,
  quoting the passage you'd cite — no quotable passage = the extraction gap
  to fix. 1.18 now cross-references the live check.

**Security: quality, not just presence** (findings-only — score buckets and
calculate-score.py parity are untouched):

- **CSP quality** — `'unsafe-inline'` / `'unsafe-eval'` / wildcard sources in
  `default-src`/`script-src` (P2: a CSP with these is theatre).
- **HSTS quality** — `max-age` < ~180 days (P2); missing `includeSubDomains`
  (P3).
- **Set-Cookie flags** — missing `Secure` / `HttpOnly` / `SameSite` (P2).
- **Secrets in the served source** — Stripe `sk_live_`, AWS `AKIA`, GitHub /
  Slack / Anthropic / OpenAI tokens, private-key blocks → **P0 rotate now**;
  Google `AIza` keys → P2 "verify referrer/API restrictions". Matches are
  reported truncated — the full credential is never echoed into a report.
- **Subresource Integrity** — cross-origin scripts without `integrity` (P3).
- **Server version disclosure** — `Server` / `X-Powered-By` with version
  numbers (P3).
- **Source maps in production** — `sourceMappingURL` shipping readable source
  (P3).

### Tests
- +47 (ai_visibility unit + CLI with injected transport, security depth
  matrix incl. legacy-analysis-dict compatibility) = **969 passing**.


## [3.4.1] - 2026-07-22

### Fixed — hidden-container inputs no longer flagged as unlabelled
Caught dogfooding a client re-audit: the accessibility check counted `<input>`
elements inside hidden containers (bare `hidden` attribute, `aria-hidden`,
`display:none`) as missing labels. Framework detection forms — e.g. the hidden
Netlify form-detection block Next.js sites put in the layout — are invisible to
assistive tech, so their unlabelled inputs are a false positive that inflated
the count and kept a P1 finding open after the visible forms were fixed.

- `analyse-html.py`: streaming parser now tracks hidden-container depth (keyed
  on the tag stack, robust to nesting) and skips form inputs inside them.
- `modules/accessibility.py`: strips hidden form/div blocks before the label
  scan.
- +4 tests = **922 passing**.

## [3.4.0] - 2026-07-20

### Changed — FIX means execute, not just recommend
Phase 2 in SKILL.md now mandates implementation with repo access: work the
punch list directly (technical edits through the repo's own deploy flow),
execute the Content Engine roadmap (titles, internal links, consolidations,
new pages drafted from briefs), and hand DNS/registrar items over as exact
paste-ready records. Loop is fix → deploy → verify; the punch list
auto-resolves on the re-audit.

## [3.3.0] - 2026-07-20

### Changed — deck structure: tight main deck, complete appendix
Driven by live user feedback on a real client deliverable:

- **Deliverables are rendered HTML, never markdown** — new `--briefs` option
  renders every content brief as its own editorial slide (title, demand,
  rationale, numbered outline, link targets). SKILL.md now mandates briefs
  ship as `briefs.json` → deck slides, not .md files.
- **Everything ships, nothing overwhelms**: the main deck stays ~8 slides
  (cover, scorecard, roadmap headline, three hero briefs, P0/P1 findings,
  next steps). An **Appendix** divider then carries the complete detail —
  remaining briefs, every P2/P3 finding, and the full topic inventory as
  dense two-column table slides. No caps, no truncation, no JSON-only data.
- **On-screen section nav** (Score / Roadmap / Findings / Appendix), hidden
  in print.

### Tests
- +2 = **918 passing**.

## [3.2.0] - 2026-07-20

### Added — GA4 behaviour layer
GSC says what ranks; GA4 says whether it works.

- **`scripts/ga4.py`** — ingests a GA4 landing-page report as exported (UI
  CSV with `#` preamble, percentage rates, Grand-total rows — or JSON rows
  from an analytics MCP/API). Two findings rankings can't show:
  **engagement gaps** (≥N sessions, <35% engagement — content/UX problem,
  not a ranking problem) and **money pages converting nothing** (sessions
  but zero key events — broken tracking or broken persuasion). Findings flow
  into the punch list (module `ga4`).
- **SKILL.md**: GA4 section with the same easiest-first data ladder
  (analytics MCP → drop the CSV in unmodified → API on request), and the
  pairing rule with the Content Engine: ranks + traffic − engagement =
  better content, not better SEO.

### Tests
- +5 = **915 passing**.

## [3.1.0] - 2026-07-20

### Changed — Content Engine: zero-reshaping data ingestion
Make it as easy as possible for the end user — never require hand-built JSON.

- **`content_engine.py --gsc` now accepts the Search Console UI export
  as-is**: the downloaded ZIP itself, or a bare `Queries.csv` ("Top queries"
  headers, "1,234" thousands, "3.4%" CTRs, BOM — all handled). JSON from
  MCP/API still works unchanged.
- **Query→page inference**: UI exports lack query→page pairs; when a crawl DB
  is present the engine recovers the mapping by term-matching queries against
  page slugs + titles (matches marked `inferred`).
- **SKILL.md data ladder, easiest first**: (1) a connected Search Console MCP
  → Claude pulls the data itself, the user does nothing; (2) no MCP → the
  user drops the export ZIP in unmodified; (3) API setup only on request.

### Tests
- +5 = **910 passing**.

## [3.0.0] - 2026-07-20

### The Content Engine
Major version: FAT grows from finding what's broken to finding **what's
missing**. Content moves the SEO dial; v3 leads with it.

- **`scripts/content_engine.py`** — clusters real GSC queries into topics
  (greedy Jaccard over stemmed terms, brand terms excluded), maps clusters
  against the site's actual pages + crawl inventory, and classifies every
  cluster: **defend / optimise / rework / consolidate (cannibalisation) /
  create / refresh** (decay via `--previous` period comparison). Every
  create/rework/refresh gets a brief skeleton — working title, target
  queries, suggested H2s from the cluster's own long-tails, money-page link
  target. Findings flow into the punch list (module `content_engine`);
  `--roadmap` writes the full roadmap JSON.
- **Editorial deck**: `editorial_report.py --roadmap` adds a
  **"Content roadmap — where the growth is"** slide rendered BEFORE the
  findings — growth first, defects second.
- **SKILL.md**: the Content Engine workflow + Claude's role spelled out —
  the script supplies evidence (clusters, demand, gaps), Claude writes the
  full briefs and leads the client conversation with the roadmap.

### Tests
- +12 = **905 passing**.

## [2.13.0] - 2026-07-20

### Added — link opportunities + brand-pulled editorial reports
- **`scripts/link_opportunities.py`** — content→money-page internal-link gaps
  from the REAL crawl link graph: content pages (blog/guides/resources) with
  zero internal links to any money page (services/products/pricing/booking).
  With a GSC export, gaps rank by real impressions, show top queries, and get
  a suggested money-page target matched from those queries. Findings flow
  into the punch list (module `link_opportunities`).
- **`scripts/brandkit.py`** — harvests the audited site's own logo, OG/hero
  imagery, colour palette (dominant saturated colour → accent) and typeface
  (Google Fonts link + families) into `brandkit.json` + downloaded images.
- **`scripts/editorial_report.py`** — renders the audit as an A4-landscape,
  photography-led editorial deck in the client's own visual language
  (single-file HTML, print-to-PDF): full-bleed cover, big scorecard, findings
  batched per slide, next-steps close. The default client deliverable;
  Word/PPTX remain for editable documents.
- **SKILL.md**: site-wide Step 4 (link opportunities), editorial-report
  pipeline, and "ship the fix, not just the finding" — paste-ready
  title/meta/heading drafts for every striking-distance and low-CTR keyword.

### Tests
- +11 = **893 passing**.

## [2.12.0] - 2026-07-20

### Added — sitemap hygiene checks (learned in the field)
Shipped straight from a real diagnosis: after fixing every page link on a
production site, a re-crawl still showed ~1,200 × 301 — every one a sitemap
seed (the sitemap generator emitted non-slash URLs on a `trailingSlash` host),
and every remaining 404 was a phantom sitemap entry for pages that never
existed.

- **`sitewide.py` new checks**: `sitemap_redirects` (P1 — sitemap entries
  must be final canonical URLs) and `sitemap_broken` (P1 — sitemap lists
  URLs that 404 or fail to fetch; usually a generator emitting combinations
  that were never built).
- **`internal_redirects` accuracy fix**: now only counts redirects that at
  least one internal link actually points at — sitemap-only redirects were
  previously mislabelled as "internal links resolve through redirects".
- **Systemic-pattern detection**: when most redirects are `URL → URL + '/'`,
  the finding is annotated "SYSTEMIC: fix the generator once", instead of
  presenting N URLs as N individual issues.
- **SKILL.md "Diagnose by origin"**: split sitemap-seed problems from
  page-link problems via the `in_sitemap` column (with ready-to-run SQL), and
  the multiple-generators trap — in Next.js, `app/sitemap.ts` silently
  shadows `public/sitemap.xml`; always verify the LIVE `/sitemap.xml` plus
  every `Sitemap:` line in robots.txt against what each generator emits.

### Tests
- +6 (sitemap redirect/broken checks, internal-vs-sitemap attribution,
  systemic slash-hop annotation) = **882 passing**.

## [2.11.0] - 2026-07-20

### Added — site-wide crawl audit (the layer single pages can't show)
Ported from Froggy (Spruik's internal Screaming-Frog-class crawler), trimmed
to the audit-relevant core. FAT previously audited *pages*; it now audits
*sites*.

- **`scripts/sitecrawl.py`** — concurrent stdlib crawler → SQLite
  (`pages` table + full `links` graph + compact JSON summary to stdout; the
  heavy data never enters conversation context). Seeds from the sitemap as
  well as links (which is what makes orphan detection possible), respects
  robots.txt, strips tracking params during URL normalisation, sniffs
  charsets, records every link with anchor text, retries transient failures,
  backs off adaptively on 403/429 waves, and ships an SSRF guard
  (private/loopback hosts blocked by default; `--allow-private` for
  staging/intranet audits).
- **`scripts/sitewide.py`** — site-level checks over the crawl DB:
  **internal links to broken pages (P0)**, **5xx (P0)**, broken 4xx pages,
  fetch errors, **duplicate titles / meta descriptions / page content across
  URLs**, **orphan pages**, thin content at scale, slow responses (>2s), and
  internal links resolving through redirects. Emits standard FAT findings
  (module `sitewide`) in the scores shape, so they merge straight into the
  punch list and **auto-resolve on a clean re-crawl**. Finding titles are
  stable (counts live in descriptions) so punch-list identity holds across
  crawls. Plus `--query` — SELECT-only, 50-row-capped SQL drill-down for
  token-cheap follow-ups.
- **SKILL.md "Site-Wide Crawl Audit"** — crawl → audit → punch list → SQL
  drill-down workflow; explicit rule: never read page HTML into context
  during a site crawl.

### Tests
- +36 (crawler units, parser, an end-to-end crawl against a local stdlib HTTP
  server incl. orphan/duplicate/broken-link detection, synthetic-DB checks,
  punchlist auto-resolve round-trip) = **876 passing**.

## [2.10.1] - 2026-07-19

### Added — ctx offer-once flow
- **SKILL.md**: when ctx is absent and session continuity would genuinely help
  (resuming a prior-session audit, long engagements), the skill may offer the
  official ctx installer **once, with explicit consent** — a decline is recorded
  in `./.fat-work/.ctx-declined` and the offer is never repeated. Explicitly
  forbidden: silent installation, and bundling/vendoring the ctx binary
  (distribution belongs to the ctx project's installer).
- **README**: "Optional companion — ctx" install note (official one-liners,
  Apache-2.0, local-only).

## [2.10.0] - 2026-07-19

### Added — compaction-safe session continuity
- **`scripts/punchlist.py`** — the punch list now persists to
  `./.fat-work/punchlist.json` instead of living only in conversation memory,
  so audit state survives context compaction, session restarts, and handoffs.
  - `update` merges a scores.json into the list: new findings open, findings
    absent from a **rescanned** module auto-resolve, resolved findings that
    reappear re-open flagged as regressions. Modules not scanned this run are
    left untouched — a quick-profile rescan can't falsely "resolve" a
    full-profile finding (and Security is excluded when not assessed).
  - `status` shows open items grouped by priority (`--json` for machines);
    `resolve` (with `--wontfix`) and `note` record decisions against items —
    the "why we chose this fix" layer that otherwise evaporates with the
    conversation.
- **SKILL.md "Session Continuity & Context Compaction"** — documents the
  design (conversation is disposable, files are not; every check is a
  deterministic script), the resume procedure, and an **optional
  [ctx](https://ctx.rs) integration**: when the ctx CLI is installed, search
  prior agent-session history for the reasoning the punch list can't capture.
  Never required; skipped silently when absent.

### Changed
- **`calculate-score.py` now emits the merged flat `findings` list** in its
  output. `generate-report.py`, `generate-charts.py`, and the HTML dashboard
  already read this key (it previously never existed at the top level), and
  punchlist.py consumes it directly.
- **`ci_gate.py`** treats `overall.blocking` as authoritative when present:
  advisory-module findings in the newly emitted flat list cannot fail the
  build (preserves the 2.9.0 curated-cap semantics). The flat-findings check
  remains as legacy-shape fallback.

### Tests
- +30 (punch list merge/regression/wontfix/CLI round-trip, findings emission,
  ci_gate advisory-vs-blocking) = **840 passing**.

## [2.9.0] - 2026-06-30

### Changed — score-composition redesign (then re-skepticked and fixed)
The headline FAT grade now reflects the whole audit, honestly:
- **Modules feed the grade via a curated P0 cap.** A P0 from a genuinely
  site-critical module (seo, technical_seo, security, crawlability, sitemap) caps
  the grade at D — so a header-level `noindex` can no longer grade A. Advisory
  modules (pwa, cookie_gdpr, eeat, ai_search, content_depth, performance, …) inform
  via findings but do **not** cap the grade (their severities aren't globally
  calibrated to "site broken").
- **Weights rebalanced for an SEO tool:** SEO 40% · Security 25% · Performance 20% ·
  Accessibility 15% (accessibility is no longer weighted equal to SEO).
- **Unassessed categories are imputed at the mean, not excluded** — so skipping
  `--fetch` (no Security headers) no longer *inflates* the grade.
- **Honesty labels in the deliverables:** Word/PPTX scorecards now mark Performance
  "(heuristic)" and Security "(not assessed)" when applicable; dashboard grade bands
  reconciled with the report; `overall` carries `blocking`/`cap_applied`/`modules_scored`.

### Fixed — round-2 skeptic findings
- **Miscalibrated severities** that wrongly capped clean sites: pwa "no manifest"
  P0→P3; cookie_gdpr "no consent banner"/"no privacy policy" P0→P2 and gated on
  tracking actually being present; accessibility missing-alt P0→P1; performance
  render-blocking/large-HTML P1→P2.
- **cookie_gdpr** single-quoted `href` privacy/cookie links now detected;
  **accessibility** form-label check now requires a real `<label for>`/aria, not a
  bare `id=`; **links** stops flagging `rel="noopener"`-only as unsafe; **sitemap**
  no longer flags www↔apex URLs as a foreign domain.
- **ci_gate** reads the nested `overall.score` + `overall.blocking` (it was reading
  dead keys and never blocking on P0).
- **suggest_schema** `_currency` detects glued codes (`EUR12.99`); **gsc** `_parse_ctr`
  treats a bare-number percent (`"5"`) as 5%, not 500%; **content_depth** review
  evidence no longer fires on "Year in Review"/"Code Review"; **ecommerce** finds
  Product nested under `mainEntity`/dict `@graph`; **technical_seo** canonical no
  longer flags `blog.`/`m.`/`amp.` subdomain consolidation; `_title_brand` rejects a
  bare separator. **bulk_audit** now passes the profile's modules (matches the CLI).

## [2.8.0] - 2026-06-30

### Fixed — adversarial self-review ("run a skeptic"): false positives & wrong deliverables
Cry-wolf false positives (always-on modules firing on the wrong pages):
- **YMYL detection** no longer prefix-matches innocent words ("lawn", "taxi",
  "taxonomy", "investigative", "drugstore", "loaner").
- **`is_article`** now needs a per-page signal (own URL path / Article schema /
  on-page `<article>`) — a `/blog/` link in the nav/footer no longer cascades
  editorial findings (incl. a P1) onto plumber homepages and app shells.
- **eeat "trust pages"** downgraded P1→P3 and reworded — it's a page-level
  observation (the footer may not render in this DOM), not a site-wide verdict.
- **AI-crawler block**: blocking *training/opt-out* bots (GPTBot/CCBot/Google-Extended)
  is now P3 informational and doesn't tank the score; only blocking *answer* bots
  (OAI-SearchBot/PerplexityBot) is P1.
- **Canonical host**: http→https and apex↔www are treated as correct consolidation,
  not a P1 "split signals" (and fixed the `lstrip("www.")` footgun that mangled
  hosts like "west.com").
- **"Review" detection** now requires rating/Review-schema evidence, not just the
  word "best"/"compare" in the title.
- **Interstitial / ad-density / JS-only-nav** heuristics tightened to exclude
  fixed headers, cookie/consent banners, hero/announcement banners, and UI
  toggles / `<a name>` anchor targets; interstitial score deduction no longer
  silent.

Wrong client deliverables:
- **suggest_schema currency** no longer guesses USD from a bare "$" (jQuery!) —
  explicit signals only.
- **PDP with a "related products" grid** is classified PDP again (was PLP), so the
  Product JSON-LD is no longer dropped.
- **`x.com` substring** no longer tags netflix.com/dropbox.com as your Twitter;
  hyphenated brands ("Mercedes-Benz") no longer truncated.
- **ecommerce** now parses JSON-LD properly — Product in `@graph`/arrays/list-`@type`
  (Yoast/RankMath/Woo) is detected instead of false "missing offers".
- **schema_validator**: non-string `@type` no longer crashes; `@context` as a
  list/object is recognised; legit-repeatable `@graph` types (ImageObject, etc.)
  and common page types no longer trigger false "duplicate/unknown @type".
- **gsc**: a `"4.2%"` CTR string parses instead of crashing.
- **SEO module** max corrected 61→56 (a perfect page can now reach 100%).

### Known / tracked (not in this release)
- The **headline FAT grade still composes only SEO/Security/A11y/Performance** —
  the 18 newer modules emit findings but don't move the number, and the
  Performance/Security headline scores aren't yet labelled "heuristic/unmeasured"
  in the client report. This is a deliberate scoring-composition redesign for a
  dedicated pass.

## [2.7.0] - 2026-06-30

### Changed — performance scoring honesty & calibration
- **Stopped penalising critical-CSS inlining.** The inline-assets score split into
  inline JS (weighted) vs inline CSS (moderate amounts are fine) — inlining critical
  CSS is a deliberate first-paint/CWV *win*, and the old single-bucket rule wrongly
  docked points and fired a finding for it. The finding is now JS-specific.
- **Softened build-locked image penalty.** Images present but not WebP/srcset now
  floor at 5/20 (was ~3/20), with a clear **architecture-framed P3 finding**
  (effort=high) noting that format is usually a build-pipeline/framework decision
  (a static export can't emit WebP without a step) and matters less when images are
  already sized/dimensioned/lazy-loaded — not a P1 "quick win".
- **Labelled the score as a heuristic.** The `performance` module result now carries
  `measured: false` / `method: "html-heuristic"` and a note: it's a *markup proxy*,
  not measured Core Web Vitals.
- **SKILL.md §1.3 calibration rules:** (1) measure for real with PageSpeed/Lighthouse
  on the live URL and lead with that — you can't PageSpeed a `noindex`/preview;
  (2) **calibrate against the SERP** (if the top-ranking competitors score similar or
  worse, performance isn't the blocker — deprioritise); (3) separate architecture-
  locked items from quick wins. 7 new tests (765 total).

## [2.6.0] - 2026-06-30

### Added
- **GSC health analysis** (`scripts/gsc_health.py`) — beyond the Performance report,
  analyses the **health** reports a URL-only audit can't see: **Manual Actions** (P0),
  **Security Issues** (P0), **Index Coverage / URL Inspection** (indexed vs excluded
  and why — Discovered/Crawled-currently-not-indexed, blocked, soft-404, duplicate-
  canonical, with fix hints), and **Enhancements / rich-result errors** per type.
  Gather the reports via the GSC MCP/API; the script prioritises them for the punch list.
- **Google Discover readiness** (in `content_depth`) — flags articles missing
  `max-image-preview:large`, a large `og:image`, or an RSS/Atom feed.
- **Self-serving review policy** check (in `schema_validator`) — flags
  `aggregateRating`/`review` markup placed on an Organization/LocalBusiness entity
  (ineligible for star results; can trigger a manual action).
- SKILL.md GSC-health collection workflow; 14 new tests (758 total).

## [2.5.0] - 2026-06-29

### Added — "Hobo-parity" depth (cross-referenced against the Hobo Premium SEO Checklist)
- **Crawlability & Indexation module** (`modules/crawlability.py`, always-on) —
  robots.txt blocking CSS/JS (P1), JS-only navigation, faceted/parameter URL sprawl,
  pagination crawlability.
- **Redirect analyser** (`scripts/redirects.py`) — multi-hop chain tracing: redirect
  chains (>1 hop), loops (P0), temporary (302/307) redirects for permanent moves,
  meta-refresh, and **soft 404s** (a "not found" page returning HTTP 200).
- **Content Depth & Quality module** (`modules/content_depth.py`, always-on) —
  YMYL detection, main-content-vs-ad density, information-gain/originality signals,
  freshness (published/updated date), featured-snippet readiness, product-review quality.
- **Video SEO module** (`modules/video.py`, auto-detected) — VideoObject presence +
  required properties (`name`/`description`/`thumbnailUrl`/`uploadDate`), thumbnail,
  key-moments (`Clip`/`SeekToAction`); recommends a video sitemap.
- **E-commerce merchant depth** (extends `modules/ecommerce.py`) — GTIN/MPN/SKU,
  shipping info, return/refund policy, out-of-stock schema alignment, related/cross-sell links.
- SKILL.md §1.20–1.23; 22 modules; 34 new tests (744 total). Schema-policy nuances and
  Google Discover readiness documented as agent-judgement checks.

## [2.4.0] - 2026-06-29

### Added — the modern ranking layer (grounded in Google guidance + the 2024 leak)
- **E-E-A-T & Trust module** (`modules/eeat.py`, always-on, from-afar) — audits
  authorship (visible byline, author page, `author`/`Person` schema), trust pages
  (About/Contact/Privacy/editorial), Organization entity (`logo`/`sameAs`/`contactPoint`),
  reachability (phone/email/address), and transparency (outbound citations, affiliate
  disclosure, "reviewed by"/fact-check for YMYL).
- **AI Search / GEO module** (`modules/ai_search.py`, always-on) — reports the
  AI-crawler posture in robots.txt for GPTBot, OAI-SearchBot, Google-Extended,
  PerplexityBot, ClaudeBot, CCBot, Bytespider, Amazonbot, Applebot-Extended, etc.
  (a blanket `Disallow` is flagged P1 — the #1 cause of AI-search invisibility),
  plus `llms.txt`, extraction-readiness, and entity clarity.
- **Technical SEO depth module** (`modules/technical_seo.py`, always-on) —
  `X-Robots-Tag` header noindex (P0; the meta-only check misses it), canonical
  host/scheme consistency, meta-refresh redirects, intrusive-interstitial heuristics,
  next-gen image formats + explicit width/height (CLS).
- **GSC behavioural analysis** (`scripts/gsc.py`) — turns a Search Console export
  (via the GSC MCP/API/CSV) into the NavBoost-proxy signals a URL-only audit can't
  see: striking-distance keywords, low-CTR-at-good-position (vs a positional CTR
  benchmark), impressions-with-no-clicks, and branded share. Emits report-compatible
  `opportunity_keywords`.
- SKILL.md §1.17–1.19 + a GSC collection workflow; 41 new tests (710 total).

## [2.3.0] - 2026-06-29

### Added
- **From-afar schema advisor** (`scripts/suggest_schema.py`) — classifies any live
  page (home / contact / article / **PDP** / **PLP** / FAQ / local business) from
  its HTML alone and generates **ready-to-paste JSON-LD**, pre-filled with scraped
  signals (business name, phone, address, social `sameAs`, price, currency,
  availability, ratings) and `REPLACE_*` placeholders for the rest. No codebase
  access required.
  - Recommends Organization/LocalBusiness, WebSite (+SearchAction), BreadcrumbList,
    Article/BlogPosting, **Product** (offers/brand/sku/aggregateRating), **ItemList**,
    and **FAQPage** (built from on-page `<details>` Q&A).
  - PDPs get a **`merchant_listing`** readiness checklist (price, currency,
    availability, image, rating, Product schema) for Google Merchant / rich-result
    eligibility.
  - 18 tests; `--format html` emits copy-paste `<script type="application/ld+json">`.
- **Remote / From-Afar Mode** in SKILL.md: URL is now the *only* required input.
  Tech stack and hosting are optional and inferred from response headers / generator
  meta / asset paths; when the stack is unknown, fixes are delivered stack-agnostic
  (the HTML/JSON-LD/header to paste) rather than framework file edits.

### Fixed
- `_meta` extraction now uses a quote backreference so values containing the other
  quote character (e.g. `content="Joe's Plumbing"`) are captured in full.

## [2.2.1] - 2026-06-29

### Fixed
- **Plugin failed to load** under current Claude Code: the `skills` entry in
  `plugin.json` pointed at the `SKILL.md` file, but skills entries must point at
  the **directory** containing `SKILL.md`. Changed `./skills/fat-agent/SKILL.md`
  → `./skills/fat-agent`. The plugin now loads cleanly.

## [2.2.0] - 2026-06-29

### Added
- **Actionable SEMrush report insight** — `generate-report.py` now renders **SEO
  Priority Opportunities**, **Keyword Cannibalisation**, and **Recommended Action
  Plan** sections in the Word/PowerPoint output, driven by `opportunity_keywords`,
  `cannibalization`, and `action_plan` fields (also accepted via an `--actions`
  file or `scores["recommendations"]`). SKILL.md "Turn the data into INSIGHT"
  documents how to compute them.
- PPTX charts are now **aspect-ratio preserved** (fit-to-box, centred) instead of
  stretched. `generate-charts.py` updated to match.

### Changed
- **`spruikco/fat-agent-skill` is now the single canonical home for FAT Agent.**
  The SEMrush enrichment and render-gap work (2.1.0) and the actionable-reports
  work (previously developed in parallel) are unified in this repository.

## [2.1.0] - 2026-06-29

### Added
- **Render-gap crawlability check** for SPAs. `analyse-html.py --served <shell.html>`
  compares the raw server response against the browser-rendered DOM and emits a
  `render_gap` block (content/title/meta-description/canonical/H1/structured-data
  `*_client_only` flags + severity).
- **Crawlability penalty** in `calculate-score.py`: when key SEO signals exist
  only after client-side rendering, the SEO score is penalised so the headline
  number reflects what non-rendering crawlers (Bing, social bots, Google before
  render) actually receive — instead of the best-case JS render.
- **Generic SPA detection**: client-rendered shells with no framework-specific
  marker are now detected via mount nodes (`#root`/`#app`) and ES-module bundles
  (e.g. Vite's `/assets/index-*.js`) combined with a near-empty served `<body>`.
- 15 tests covering generic SPA detection, render-gap computation, and the
  crawlability penalty (including the never-negative-score guard).
- **Optional SEMrush API enrichment** (`scripts/semrush.py`). When a SEMrush API
  key is available, pulls domain authority, organic keywords/traffic, the
  historical trend, and top keyword positions, and emits a `semrush.json` in the
  shape the chart/report scripts already consume. The key is read from the
  `SEMRUSH_API_KEY` environment variable (or `--api-key`) — never hardcoded,
  never written to output, and redacted from all error messages. Falls back to
  SEMrush MCP or browser automation, and skips cleanly when no source is present.
- `references/semrush-integration.md` and `.env.example` documenting the optional
  `SEMRUSH_API_KEY` setup (bring-your-own-key).
- 21 tests for the SEMrush integration (parsing, schema, key redaction, graceful
  degradation) — no network calls, no real key.

### Changed
- SKILL.md §1.2 SPA guidance rewritten to require the render-gap check on every
  SPA and to branch severity on site type (SEO-dependent → P0/P1; app-behind-auth
  → low/ignore).
- SKILL.md "SEMrush Data Collection" rewritten with a key/MCP/browser priority
  order; SEMrush enrichment is explicitly optional and off by default.

## [2.0.0] - 2026-04-14

### Added
- Modular audit system with 7 conditional modules (Local SEO, E-commerce, Email Deliverability, i18n, Link Checker, DNS & Infrastructure, JS Bundle Analysis)
- Module auto-detection from HTML signals
- Audit profiles (quick, full, local, ecommerce, seo, security)
- Multi-page BFS crawler with robots.txt support
- Bulk site auditing from JSON site lists
- Self-contained HTML dashboard report
- Client-facing mode (jargon to plain English)
- CI/CD quality gate script
- Lighthouse CLI integration
- Visual regression screenshot comparison
- Remix and Docker platform references
- 322 tests across 17 test files
- GitHub Actions CI (lint + test on Python 3.10/3.11/3.12)
- pyproject.toml with uv support
- black + ruff formatting

### Changed
- Renamed from fat-agent to fat-agent
- SKILL.md rewritten with Phase 0 module detection and profile selection
- analyse-html.py and calculate-score.py updated with --modules and --profile flags

## [1.2.0] - 2026-03-27

### Added
- Initial fat-agent release
- Core audit: SEO, Security, Accessibility, Performance
- Word and PowerPoint report generation
- SVG badge generator
- Historical audit tracking
- Competitive analysis mode
