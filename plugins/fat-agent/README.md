# FAT Agent Plugin

**FAT Agent (Fix, Audit, Test)** — a Claude Code plugin that acts as your post-launch QA engineer.

## What It Does

Systematically audits deployed websites for SEO, security, accessibility, performance, and content issues. Generates a prioritised punch list with specific fixes tailored to your tech stack and hosting platform.

## Trigger Phrases

The skill activates when you say things like:
- "Run FAT agent"
- "Audit my site"
- "Post-launch check"
- "Check my deployment"
- "QA my site"
- "Is everything working?"

## Slash Command

```
/fat-audit https://example.com
```

Runs the full audit workflow with the provided URL.

## FAT Design

The design department. `fat-design` runs a six-lens design-taste audit (product
design, copywriting, typography, craft, interaction, animation) over a URL, a
screenshot or frontend code, names every weak decision, ranks it by cost (harm x
frequency x reach) and writes the brief to fix it. Where the audit above checks
SEO, security, speed and accessibility as code, FAT Design checks whether the
screen feels designed rather than generated.

```
/fat-design https://example.com/pricing
```

Or say "run FAT design on this screen", "does this look AI-generated", "fix the
last 10%". References live in `references/design/`.

## FAT App Store

The app-submission department. `fat-appstore` audits an iOS or Android project
before it goes to review, using every rejection we have had as its checklist
(`references/appstore/rejections.md`). It reads the open App Review and Play
messages first, runs `scripts/appstore_preflight.py` over the project, then lists
the live App Store Connect and Play Console checks.

```
/fat-appstore ~/code/my-app
python scripts/appstore_preflight.py ~/code/my-app --json .fat-work/appstore.json
```

Add a lesson by adding a rule to `scripts/appstore_rules.json`, or privately in
`.fat-work/appstore-lessons.json` or `~/.fat-agent/appstore-lessons.json`.

## Audit Categories

| Category | What It Checks |
|----------|----------------|
| Availability & Response | HTTP status, redirects, response headers, caching |
| SEO Essentials | Title, meta, headings, OG tags, structured data, sitemap, robots.txt |
| Performance | HTML size, render-blocking scripts, lazy loading, resource hints |
| Security Headers | HSTS, CSP, X-Frame-Options, Referrer-Policy, Permissions-Policy |
| Accessibility | Alt text, labels, landmarks, skip links |
| Functional Checks | Forms, navigation, mobile, 404 page, integrations |
| Content & Legal | Placeholder text, privacy policy, copyright year |
| Analytics & Tracking | GA4, GTM, Meta Pixel and 20+ more; tag IDs and duplicate installs; what actually fires after render (`tag_check.py`), incl. conversions on thank-you pages |

## Scripts

| Script | Purpose |
|--------|---------|
| `scripts/analyse-html.py` | HTML analysis — extracts meta tags, headers, scripts |
| `scripts/calculate-score.py` | Scoring calculator (SEO, Security, A11y, Performance, FAT) |
| `scripts/generate-badge.py` | SVG badge generator with character image and score bars |
| `scripts/tag_check.py` | Rendered tag check in headless Chrome/Edge: what tracking fires, double counting, conversions on thank-you pages |
| `scripts/test_fat_agent.py` | Full test suite (201 tests) |

## References

- `references/security-headers.md` — Full security header recommendations
- `references/seo-checklist.md` — Extended SEO audit criteria
- `references/accessibility-guide.md` — WCAG 2.1 quick reference
- `references/platform-fixes/` — Hosting platform config guides (Netlify, Vercel, Cloudflare, Apache, Nginx, WordPress, AWS)
- `references/framework-fixes/` — Framework-specific fix patterns (Next.js, Astro, SvelteKit, Nuxt, Gatsby, WordPress, static HTML)

## Testing

```bash
python scripts/test_fat_agent.py
```

All scripts use Python stdlib only — no pip dependencies required. Python 3.8+.
