# Google Guidelines Reference (current to 5 Dec 2026)

What Google has changed since March 2024, which FAT check covers each change,
and how to use the list to diagnose a traffic drop. Load this when a client
asks "why did we drop?", when an audit turns up `google_guidelines` or
`sitewide` guideline findings, or before writing recommendations about
structured data, snippets or AI Overviews.

Source key: **[P]** Google primary source (Search Central docs, changelog,
Search Status Dashboard, Rater Guidelines PDF). **[S]** trade press only.
Re-verify **[S]** items before quoting them to a client.

---

## 1. Update timeline: line a drop up against this first

Always compare the date of a drop with this table **before** diagnosing
anything. Get the drop date from GSC (`scripts/gsc.py`) or the SEMrush
`domain_rank_history` report.

| Update | Start | Rollout | What it targeted |
|---|---|---|---|
| March 2024 core + spam | 5 Mar 2024 | 45 days | Helpful content system folded into core ranking, so helpfulness became **site-wide**. Scaled content, site reputation and expired domain abuse policies launched [P] |
| June 2024 spam | 20 Jun 2024 | 7 days | General spam [P] |
| August 2024 core | 15 Aug 2024 | 19 days | Broad core [P] |
| November 2024 core | 11 Nov 2024 | 24 days | Broad core. Site reputation policy tightened: first-party involvement doesn't excuse it [P] |
| December 2024 core | 12 Dec 2024 | 6 days | Broad core [P] |
| December 2024 spam | 19 Dec 2024 | 7 days | General spam [P] |
| March 2025 core | 13 Mar 2025 | 14 days | Broad core [P] |
| June 2025 core | 30 Jun 2025 | 17 days | Broad core [P] |
| August 2025 spam | 26 Aug 2025 | 26 days | General spam [P] |
| December 2025 core | 11 Dec 2025 | 18 days | Broad core. Docs now say smaller core updates also happen unannounced [P] |
| February 2026 Discover | 5 Feb 2026 | 22 days | Discover only: less clickbait, more original, local, in-depth content [P] |
| March 2026 spam | 24 Mar 2026 | <1 day | General spam [P] |
| March 2026 core | 27 Mar 2026 | 12 days | Highly volatile [S] |
| May 2026 core | 21 May 2026 | 12 days | Page type matching the query beat raw authority [S] |
| June 2026 spam | 24 Jun 2026 | 2 days | Came nine days after back button hijacking enforcement began. Not link spam or site reputation [dates P, target S] |
| August 2026 spam | 18 Aug 2026 | 3 days | Hit harder than usual: scaled AI or programmatic content, scraped content, thin affiliates [dates P, target S] |
| September 2026 spam | 24 Sep 2026 | 14 days (done 8 Oct) | Routine spam update, no named target. Reports of a harder hit are trade press only [dates P, target S] |
| November 2026 core | 10 Nov 2026 | 14 days (done 24 Nov) | Third core update of 2026, global [P] |
| December 2026 core | pre-announced 24 Nov 2026 | not started at 5 Dec 2026 | First core update Google announced ahead of rollout. Stated focus: longer, more complex questions and better personalised results for users with personalisation on. Add its row to `update_impact.py` only when the dashboard shows a real start date [P, start UNVERIFIED] |

How to read a drop:

- **Drop inside a core update window.** This is a quality reassessment, not a
  penalty. Look for site-wide low-value blocks: `sitewide` findings
  "Templated near-duplicate pages" and "Large share of site is templated
  pages". Recovery usually comes at a later core update, after the fixes.
- **Drop inside a spam update window.** Check the spam-policy findings below.
  Programmatic location/service pages are the most common hit for SMB sites.
- **Sudden total drop, no update running.** Check GSC Manual Actions,
  `noindex` (including in `<body>`), robots.txt, and a broken deploy.
- **Measure it, don't eyeball it.** `scripts/update_impact.py` takes GSC
  clicks by date (or SEMrush `domain_rank_history`) and prints the before/after
  change across every update window, worst first.
- **Keywords up, traffic down.** Lots of new low-position rankings from
  templated pages while head terms slide. This is the scaled-content shape.
  Confirm with SEMrush `domain_organic_unique`: are the ranking URLs mostly
  one URL pattern?

---

## 2. Spam policies → FAT checks

Spam policies page last updated 28 Aug 2026 [P]. Since 15 May 2026 the
policies also apply to generative AI answers in Search [P].

| Policy | FAT check | Module | Priority |
|---|---|---|---|
| Doorway abuse | Templated near-duplicate pages (simhash clusters over main content, nav/footer excluded) | `sitewide` | P1 (≥10 pages) / P2 |
| Scaled content abuse | Large share of site is templated pages (≥30% of indexable, ≥20 pages) | `sitewide` | P1 |
| Scaled content abuse | Unedited AI output (`As an AI language model`, `[City]`, `{{keyword}}`) | `google_guidelines` | P1 |
| Scaled content abuse / Lowest-rated filler | Generic filler phrasing (3+ stock phrases) | `google_guidelines` | P2 |
| Keyword stuffing | Location list stuffing (10+ comma-separated place names) | `google_guidelines` | P2 |
| Keyword stuffing | Keyword repetition in body (top term >4% of copy, P2 above 6%) | `google_guidelines` | P3 / P2 |
| Keyword stuffing | Keyword-stuffed titles / meta descriptions | `google_guidelines`, `sitewide` | P2 |
| Hidden text and links | Inline-styled hidden blocks with 25+ words (menus, modals, tabs excluded) | `google_guidelines` | P2 (verify) |
| Sneaky redirects | Conditional JS redirect on user agent / referrer | `google_guidelines` | P1 |
| **Back button hijacking** (added Apr 2026, enforced from 15 Jun 2026; FAQ 23 Nov 2026) | `popstate` handler that redirects or opens a page; soft note on pushState/replaceState calls. The FAQ says Google only acts on pages that show the behaviour, **third-party ad code is in scope** if it causes it, the policy covers Discover and visitors from social media, and opening an external app is **out of scope** (so `intent:` and app-scheme handoffs are not flagged) | `google_guidelines` | P1 / P3 |
| Link spam | Affiliate/paid outbound links without `rel="sponsored"` or `nofollow` | `google_guidelines` | P2 |
| Site reputation abuse | Sections with coupon, gambling, loan, CBD or "best X" URL patterns | `sitewide` | P2 (verify) |
| Self-serving reviews | AggregateRating on LocalBusiness/Organization | `schema_validator` | existing |
| Expired domain abuse | Not automated. Compare Wayback topic with the current topic manually | — | manual |
| Cloaking | Not automated. Fetch with a Googlebot UA and a browser UA and diff | — | manual |

**Site reputation abuse in the EEA.** Since 30 Aug 2026 Google no longer
demotes these sections via manual action inside the EEA. It ranks them on
their own merits instead [P docs, detail S]. Australia, NZ, the UK and the
US are still fully enforced.

### What a doorway fix looks like

The doorway finding lists each cluster as a URL shape, e.g.
`/local/seo-agency-in-{*}/ (240 pages, ~450 words each)`. For each cluster:

1. **Keep** pages that earn traffic or leads (check GSC clicks) **and** can
   carry genuinely local substance: local clients and case studies, photos,
   staff, suburb-specific pricing or regulations, FAQs that differ.
2. **Merge and 301** the rest into one strong city or service hub.
3. **Noindex** while rewriting if a page must stay live for ads or links.
4. Remove them from the sitemap and the internal link blocks that list them.
5. Re-crawl. The cluster should shrink or disappear.

Don't just rewrite intros with an LLM to make the fingerprint differ. That
turns one scaled-content problem into another, and raters are told to rate
suspected scaled content Lowest "even if you are unsure of the method of
creation" [P].

---

## 3. Quality Rater Guidelines (current PDF: 11 Sep 2025) [P]

The substantive AI changes landed in January 2025. The Sept 2025 revision
was minor.

- Using generative AI "alone does not determine the level of effort or Page
  Quality rating". Low effort and no added value are what get rated down.
- **4.6.5 Scaled content abuse**: Lowest, when raters strongly suspect it.
- **4.6.6 Little effort, originality or added value**: Lowest if nearly all
  main content is copied, paraphrased, AI-generated or reposted, even with
  credit. Tells include "As an AI…" and templated Q&A built from People Also
  Ask.
- **5.2.2 Filler**: Low, when filler pushes the helpful content down.
- **Deception about purpose or ownership**: Lowest. Raters look for who runs
  the site, About, contact and customer-service details (`eeat` module).

---

## 4. Structured data: what still earns a result

| Status | Types |
|---|---|
| **Retired** (markup harmless, no rich result) | FAQPage (7 May 2026), HowTo (2023), sitelinks search box / `SearchAction` (Nov 2024), Book Actions, Course Info, ClaimReview, Estimated Salary, Learning Video, Special Announcement, Vehicle Listing (June 2025), practice problems (docs removed Jan 2026), Dataset (Dataset Search only) |
| **Still earns results** | Organization, LocalBusiness, Product / merchant listing, Review snippet (non-self-serving), Article, BreadcrumbList, Event, JobPosting, Recipe, Video, Discussion Forum, QAPage, WebSite (site name) |

FAT's `google_guidelines` module and `sitewide` flag retired markup as **P3,
informational**. Never tell a client that FAQ markup will get them stars.
`suggest_schema.py` no longer emits `SearchAction` and ranks FAQPage P3
with that caveat.

Review snippets (24 Jul 2026 guideline) [P]: no fake reviews, and no
incentivised reviews unless the incentive is clearly disclosed.

---

## 5. Snippets, titles, indexing limits

| Guidance | FAT check |
|---|---|
| Titles past about 60 characters are truncated and more often rewritten. `og:title` is now a title-link source (Aug 2024) | Title likely truncated (P3), keyword-stuffed title (P2) |
| Meta descriptions have **no length limit**. Google truncates on display, keep them unique and human-readable | Too short under 70 (P3), display truncation over 160 (P3), stuffed (P2), duplicates (`sitewide`) |
| `nosnippet` / `max-snippet:0` also remove the page from AI Overviews and AI Mode. `data-nosnippet` works only on span, div and section | Snippets suppressed (P3) |
| Robots meta tags are honoured **in the `<body>`** (Mar 2026) | noindex robots meta inside `<body>` (P0) |
| Googlebot indexes only the first **2MB** of uncompressed HTML | HTML exceeds 2MB (P1) |
| Favicon: square, at least 8x8, 48x48+ recommended. BMP, GIF, ICO, PNG, JPEG, PPM or TIFF. SVG isn't listed | No favicon / SVG-only favicon (P3) |
| Site name comes from WebSite structured data on the homepage | No WebSite site-name markup (P3) |
| Don't fake freshness | Future dates (P2), dateModified before datePublished (P3) |
| One URL per page | Same page indexable with and without trailing slash (`sitewide`, P1) |

---

## 6. AI features: what Google actually says (AI optimisation guide, consolidated 2 Dec 2026) [P]

- To appear in AI Overviews or AI Mode a page must be **indexed,
  snippet-eligible, and included in the Search Console generative AI
  setting** (see 6c). The old "no additional requirements" line is out of
  date. The separate AI features page now redirects to the AI optimisation
  guide.
- Non-commodity content matters: "don't just recycle".
- No special schema is needed. `llms.txt` "neither harms nor helps" for
  Google (changelog 15 Jun 2026). Chunking or "writing for AI" isn't needed.
- "Seeking inauthentic mentions" (paid or swapped brand mentions) is named
  as a misconception that spam systems block. Flag any such scheme as a spam
  risk, never as a tactic.
- Google recommends Merchant Center feeds and a Google Business Profile as
  inputs to AI experiences, and mentions Business Agent (chat with a brand in
  Search; AU availability not verified).
- Agents section: browser agents read screenshots, the DOM and the
  accessibility tree. It links web.dev "Build agent-friendly websites" and
  says the Universal Commerce Protocol (UCP) "will allow Search agents to do
  more". FAT covers this with the `ai_search` agent-readiness findings.
- `Google-Extended` (own page, 24 Nov 2026) controls training and grounding
  for Google's generative AI products **outside Search**. It does **not**
  control AI Overviews or AI Mode, is **not** a ranking signal, and has **no
  user agent of its own** (Google crawls with its normal crawlers), so it
  never shows up in access logs. FAT reports a Google-Extended block as a
  training opt-out (P3), never as AI-search invisibility.
- Attribution and factuality page (24 Nov 2026): supporting links come from
  the index plus fan-out results. Keep key facts current and in text, don't
  change dates unless the content substantially changed, show author and
  About sourcing. Wrong attribution goes through the Feedback link; if a
  syndication partner gets the credit, ask them to noindex (or canonical)
  their copy.
- **Favorites** (renamed from Preferred sources, 1 and 4 Dec 2026): button
  attribute `google-favorites-btn` with `data-label` of default, source or
  creator. The legacy `google-add-preferred-source-btn` still works. New
  deeplink `https://www.google.com/preferences/favorites?q=<site>` replaces
  `preferences/source`. Appearing as a favorite inside AI features also needs
  the site included in the Search Console generative AI setting.
  FAT: legacy-only button (P3, `google_guidelines`).

Keep FAT's `ai_search` llms.txt finding framed for **non-Google** answer
engines, as optional, and never scored. Don't claim it helps Google.

### 6a. What the data shows (practitioner studies, correlation only)

Google says "no special optimisation". The studies below say what tends to
come with being cited. None of it proves cause, so treat it as direction,
not as a formula.

| Finding | Source |
|---|---|
| AI Mode and AI Overviews "may use a 'query fan-out' technique, issuing multiple related searches across subtopics" | Google AI features doc [P] |
| Patent US12158907B1 "Thematic search": summarise top results, cluster them into themes, rank themes by how many documents mention them | Google patent [P] |
| Pages ranking for fan-out sub-queries are **161% more likely** to be cited. The number of fan-outs a page ranks for correlates 0.77 with citation | Surfer, Dec 2025, 10k keywords [S] |
| Only about 38% of AI Overview citations rank top 10 for the same query, down from about 76% in mid-2025 | Ahrefs, 863k SERPs [S] |
| Brand web mentions correlate 0.66 with AI Overview visibility. Backlinks 0.22, DR 0.33 | Ahrefs, 75k brands [S] |
| YouTube mentions correlate about 0.74 across ChatGPT, AI Mode and AIO | Ahrefs follow-up [S] |
| Reddit 40%, Wikipedia 26%, YouTube 24% of AI responses cite them | Semrush, 150k citations [S] |
| Local AI answers lean on directories and review platforms: Yelp, BBB and Angi dominate in the US, with Yelp strongest in AI Mode. ChatGPT local leans on Bing Places | Foundation/AirOps 2026, Whitespark, BrightLocal [S] |
| Google recommends a Google Business Profile for local visibility in AI responses | AI optimisation guide [P] |

All of this data is US-based. In Australia the directory set differs (True
Local, Yellow Pages, hipages, Oneflare, Product Review, Word of Mouth) and
nobody has published an AU study. Test it rather than assume it.

**How FAT covers it:**
- **Fan-out coverage (on-site).** `scripts/fanout.py` builds typed sub-queries
  per seed (templates, optional Google Autocomplete, optional LLM-written
  set) and scores whether the site has a page or section for each. See
  SKILL.md 1.29.
- **Who gets cited (off-site).** Feed the fan-out set into
  `scripts/ai_visibility.py --queries` for citation rate and the competitor
  and community domains that do get cited.
- **Entity grounding.** `ai_search`: Organization/sameAs, Wikidata lookup,
  entity signals.
- **Local listings and citations.** Not automated here. Local listing and
  citation consistency is a separate workstream (use your citation tool of
  choice). Bring the results into the report by hand.

### 6b. Model judgments: Jev and open alternatives

TypeSafe's **Jev** (early access, 15 Sep 2026) is a "System One" model. It
returns typed decisions with calibrated probabilities (Noul, Choice, Score)
instead of text, in about 70 to 500ms at $0.042 per million input tokens,
with free output. FAT's `jev.py` uses it for bounded judgments: doorway
local-substance triage and fan-out answer checks.

- **API:** `POST https://api.typesafe.ai/v1/systemone`, `Authorization:
  Bearer $TYPESAFE_API_KEY`, body `{state, model: "jev-latest", questions}`.
- **Limits:** 64k tokens per request, 32k for state plus the longest
  question, and 1,200 requests a minute. Limits are adjusting dynamically.
  Retry 429 and 529 with backoff. [P: docs.typesafe.ai]
- **Accuracy:** 67.8% on TypeSafe's own four-workflow benchmark, versus
  73.1% for Claude Opus 5. That's vendor data, not independently verified.
  Triage-grade.

**Open, keyless alternatives** (community projects, verify before relying
on them):

| Project | Notes |
|---|---|
| OpenJev (GitHub30/OpenJev, MIT) | Claims full wire compatibility with the TypeSafe API. Runs any Hugging Face instruct model (default Qwen2.5-1.5B). GPU preferred, CPU works but is slower. Serve on :8000 and point FAT at it |
| Laya (Apache-2.0, 322 to 421M) | CPU-viable, about 0.2 to 0.5s per question. Reported accuracy 0.766 |
| Kev-9B (Apache-2.0) | Reported accuracy 0.852 vs Jev 0.857. Needs a GPU or a 32GB Mac |

**Tested setup** (24 Sep 2026: Windows, RTX 4060 8GB, transformers 5.17):

```bash
git clone https://github.com/GitHub30/OpenJev.git && cd OpenJev
uv venv --system-site-packages .venv          # reuse an existing CUDA torch
uv pip install --python .venv/Scripts/python.exe -e ".[hf,server]"
uv pip uninstall --python .venv/Scripts/python.exe torch   # uv pulls a CPU torch that shadows CUDA
openjev serve --model Qwen/Qwen2.5-3B-Instruct --host 127.0.0.1 --port 8000
python scripts/jev.py ping --backend local --base-url http://127.0.0.1:8000
```

What we learned getting it working:
- **Use Qwen2.5-3B-Instruct, not the 1.5B default.** On control cases the
  1.5B model answered yes to everything: 0.97 for generic copy and 0.98
  for real local detail. It's unusable for this judgment.
- **Keep the default bfloat16.** With `--dtype float16` Qwen overflows and
  every answer collapses to 0.0.
- **Question wording matters more than model size.** Abstract questions
  ("is this genuinely location-specific substance?") fail on small models:
  3B answered 0.0 to everything. Concrete, checkable questions work: "apart
  from the place name X, does this text name a specific local business,
  street address, landmark, person, price or project?", asked over plain-text
  state. Scores were generic 0.00, place name only 0.00, real local detail
  0.98.
- **Diff in code first.** `jev.py` compares each templated page with a
  sibling from the same template and sends only the sentences unique to that
  page. Pages with none are decided in code with no model call. On
  spruik.co that settled 47 of 78 sampled pages before any model ran.
- About 16k input tokens and around 8 seconds for 31 judgments on the 4060.

If none of these are available, `jev.py` falls back to agent mode, where the
agent running the audit answers a sampled batch itself. The audit never
requires a key.

Frame it for clients like this: AI search is entity SEO with more at stake.
Be the business the web keeps mentioning (reviews, directories, Reddit,
YouTube, press, "best X" lists) and answer the whole cluster of questions
around a topic, not just the head term.

### 6c. Search and crawling changes, Jun to Dec 2026: what an audit checks [P]

| Change (date) | What to check | FAT |
|---|---|---|
| Search Console **generative AI exclusion** toggle, "Exclude my site's links and content from Search generative AI features" (UK subset 3 Jun 2026, worldwide 31 Aug 2026). Covers AI Overviews, AI Mode and AI Overviews in Discover; no effect on training or classic ranking. Page-level controls due by Mar 2027 [S] | When AI visibility is zero but robots and snippets are fine, ask whether the site is set to exclude. Opting out may also drop the site from Top Stories inside AI Overviews [S] | Manual diagnostic (SKILL.md 1.24) |
| **Google-Agent** user-triggered fetcher (added 20 Mar 2026, guide 17 Nov 2026). Acts for users, generally ignores robots.txt, IPs in `user-triggered-agents.json`, may sign requests with Web Bot Auth (`Signature-Agent: g="https://agent.bot.goog"`) | WAF, ASN, AI-bot and CAPTCHA rules must let it through on search, filters, add-to-cart, booking and XHR/API endpoints, with no per-IP rate limit; proxies must keep the signature headers | `ai_search` agent readiness (P3); `ai_crawler_logs.py` counts it |
| `__usage_ai-training` shared training-preference token (planned early 2027, IETF aipref draft) | Recognise it in robots.txt as a usage preference, not a crawl block. Never an error | `ai_search` (info) |
| Crawler renames and additions: NotebookLM is `Google-GeminiNotebook` (16 Jul 2026), Google-Lens fetcher (27 Nov 2026), IP range files moved to `/crawling/ipranges` (11 Feb 2026) | Update allowlists and IP verification URLs | `ai_crawler_logs.py` |
| robots.txt error handling docs (2 Dec 2026): a **429** on robots.txt is documented alongside 5xx; crawling can pause | robots.txt must answer 200 (or 404 if absent) | `crawlability` robots.txt 429/5xx (P1) |
| Percent-encode non-ASCII robots.txt rule paths (23 Oct 2026) | Raw non-ASCII paths in rules | Manual (P3) |
| URL structure (23 Oct 2026): hyphens, not underscores, between words | Underscore slugs | `google_guidelines` (P3) |
| Generative AI content guidance (1 Oct 2026): cites rater guidelines 4.6.5 and 4.6.6, manual review "critical" including titles, meta descriptions, structured data and alt text; disclose automation. Merchant Center wants AI images tagged IPTC `TrainedAlgorithmicMedia` and AI-written product text labelled | Scaled-content tells; ecommerce AI imagery labelling | `google_guidelines` (AI leak, filler); IPTC check manual |
| User-generated spam guidance (26 Oct 2026): block indexing of link-shared content, monitor abuse in Search Console | Indexable user-shared or public-share URLs | Manual / `sitewide` |
| Site moves (17 Jun 2026): Change of Address for every subdomain variant, www and non-www | Migration checklist | Manual |
| 404 guidance expanded (27 Nov 2026): many 404s can be ignored | Don't over-flag legitimate 404s | Crawl triage |
| Search Console **AI Overviews and AI Mode** performance: impressions only from Jun 2026, **clicks and CTR from 1 Dec 2026**, plus Insights "query groups" | Report AI traffic separately from classic web results | GSC export, SKILL.md measurement step |
| `googsrc=ai-uk` on clicks from generative AI features, **UK users only** (1 Dec 2026). Google referrers are origin-only | Redirects and analytics must not strip `googsrc` for UK traffic. No AU equivalent | Manual |
| Bing Webmaster Tools **AI Performance** (preview 10 Feb 2026; Intents, Topics, Citation Share, Compare from 16 Jun 2026). Citations across Copilot and Bing AI summaries, no clicks; ChatGPT not a named partner | Verify the site in Bing Webmaster Tools and read AI Performance alongside GSC | SKILL.md measurement step |
| AMP docs (1 Jul 2026): viewer, AMP Cache and signed-exchange references removed; Search links straight to publisher AMP pages | Don't recommend AMP for cache or SXG benefits | Advice |
| Product and merchant listing: `hasAdultConsideration` (20 May 2026), `Product.category`, sale price dates via `validFrom`, `validThrough`, `priceValidUntil` (7 Jul 2026) | Suggest for ecommerce | Advice |
| VideoObject (24 Sep 2026): `creator` (or `author`), clarified `interactionStatistic` types | Validate on video pages | Advice |
| Discussion Forum and QAPage gained properties (24 Mar 2026) | Re-check forum markup | Advice |
| Aggregator, supplier and ecosystem carousels now appear in AI Mode and AI Overviews (3 to 4 Dec 2026), regional | Informational for AU (availability not confirmed) | None |
| Ranking section in Search Central (24 Nov 2026) | Reference only | None |

### 6d. Other answer engines: crawlers and controls

| Engine | Search / index (obeys robots.txt) | User-triggered (robots may not apply) | Training | Agent |
|---|---|---|---|---|
| OpenAI | `OAI-SearchBot` | `ChatGPT-User`, `OAI-AdsBot` (checks ChatGPT ad landing pages) | `GPTBot` | ChatGPT agent signs requests (RFC 9421, `Signature-Agent: "https://chatgpt.com"`) |
| Anthropic | `Claude-SearchBot` | `Claude-User` | `ClaudeBot` (all three honour robots.txt and Crawl-delay; aipref "no AI training" recognised since 30 Oct 2026) | `Claude-Agent` token in a normal browser user agent |
| Perplexity | `PerplexityBot` | `Perplexity-User` (generally ignores robots.txt) | none | none |
| Google | `Googlebot` plus the Search Console toggle | `Google-GeminiNotebook` | `Google-Extended` (robots token only) | `Google-Agent` |

- Blocking a **user-triggered** fetcher or an agent in robots.txt is mostly
  ineffective (they act for a person and may ignore it). FAT reports it as
  info, not as a visibility loss.
- Cloudflare **managed robots.txt** adds `Content-signal: search=yes,
  ai-train=no, use=reference` style lines and AI-bot disallow blocks the
  owner may not know about. No major engine has confirmed honouring
  Content-signal. FAT reports both as info (`ai_search`).
- Cloudflare Bot Fight Mode can't be bypassed with WAF rules, so it can still
  challenge PerplexityBot and Google-Agent.
- **llms.txt**: Ahrefs (May 2026, ~137k sites) found 97% of files got zero
  requests; SE Ranking (~300k domains) found no correlation with citations.
  No engine documents reading it. Optional, never scored.
- **IndexNow** helps Bing and Copilot freshness (Google doesn't take part). A
  ChatGPT effect is unverified; don't claim one.
- **Agentic commerce**: Google UCP (Jan 2026, select US merchants via
  Merchant Center) and OpenAI's Agentic Commerce Protocol. Neither is
  confirmed for AU merchants: for AU sites a healthy Merchant Center feed is
  the prerequisite.
- **WebMCP** (`navigator.modelContext`, Chrome origin trial M149 to M156) and
  **NLWeb** (`/ask`, `/mcp`) are early. FAT detects them as info, never flags
  their absence.

### Evidenced vs folklore (Dec 2026)

- **Evidenced (primary sources):** robots access for the search bots
  (OAI-SearchBot, Claude-SearchBot, PerplexityBot); for Google, Googlebot
  plus the Search Console toggle; being indexed and snippet-eligible;
  Merchant Center and Business Profile feeds; not blocking agent traffic at
  the WAF or CAPTCHA; measuring AI traffic in GSC and Bing Webmaster Tools.
- **Folklore or unproven:** llms.txt, "AI-specific" schema, chunking or
  rewriting content "for AI", IndexNow as a ChatGPT lever, NLWeb or WebMCP
  as ranking factors, and paid "mentions" (Google now names these as spam).

---

## 7. Wording rules for client reports

Google's third-party SEO tools guidance (5 Jun 2026) [P] says tools "don't
have access to our internal ranking data". So in reports:

- Say "consistent with the pattern Google's spam policies describe", never
  "Google has penalised you" (unless there's a Manual Action in GSC).
- Say "likely contributed", not "caused", when lining a drop up with an
  update.
- Never promise rankings or rich results.

---

## Sources

- Search Central changelog: https://developers.google.com/search/updates
- Status dashboard history: https://status.search.google.com/products/rGHU1u87FJnkP6W2GwMi/history
- Spam policies: https://developers.google.com/search/docs/essentials/spam-policies
- AI optimisation guide (the old AI features page redirects here): https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- Generative AI controls (Search Console toggle): https://developers.google.com/search/docs/fundamentals/gen-ai-controls
- Attribution and factuality: https://developers.google.com/search/docs/fundamentals/gen-ai-attribution-factuality
- Google-Agent: https://developers.google.com/crawling/docs/crawlers-fetchers/allow-google-agent
- Google-Extended: https://developers.google.com/crawling/docs/google-extended
- Crawling changelog: https://developers.google.com/crawling/docs/changelog
- Generative AI content: https://developers.google.com/search/docs/fundamentals/using-gen-ai-content
- Identify Google Search traffic (googsrc): https://developers.google.com/search/docs/monitor-debug/identify-google-search-traffic
- Search generative AI insights in GSC: https://developers.google.com/search/blog/2026/12/search-generative-ai-insights
- Back button hijacking FAQ: https://developers.google.com/search/docs/essentials/spam-policies#back-button-hijacking-faq
- Ranking docs: https://developers.google.com/search/docs/ranking
- OpenAI bots: https://developers.openai.com/api/docs/bots
- Anthropic bots: https://support.claude.com/en/articles/8896518
- Perplexity bots: https://docs.perplexity.ai/guides/bots
- Cloudflare managed robots.txt: https://developers.cloudflare.com/bots/additional-configurations/managed-robots-txt
- Bing AI Performance: https://blogs.bing.com/search/June-2026/New-AI-Visibility-Insights-in-Bing-Webmaster-Tools-Intents-Topics-Citation-Share-Compare
- web.dev agent-friendly sites: https://web.dev/articles/ai-agent-site-ux
- Lighthouse accessibility for agents: https://developer.chrome.com/docs/lighthouse/agentic-browsing/accessibility-for-agents
- Google UCP: https://developers.google.com/merchant/ucp
- Ahrefs llms.txt study: https://ahrefs.com/blog/llmstxt-study/
- AI optimisation guide: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- Robots meta: https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag
- Snippets: https://developers.google.com/search/docs/appearance/snippet
- Favicon: https://developers.google.com/search/docs/appearance/favicon-in-search
- Review snippet: https://developers.google.com/search/docs/appearance/structured-data/review-snippet
- Favorites (formerly Preferred sources): https://developers.google.com/search/docs/appearance/favorites
- Third-party SEO: https://developers.google.com/search/docs/fundamentals/third-party-seo
- Rater Guidelines PDF: https://guidelines.raterhub.com/searchqualityevaluatorguidelines.pdf
- Thematic search patent: https://patents.google.com/patent/US12158907B1/en
- Surfer fan-out study: https://searchengineland.com/ai-overview-fan-out-rankings-boost-citation-odds-study-466426
- Ahrefs brand correlation: https://ahrefs.com/blog/ai-overview-brand-correlation/
- Semrush most-cited domains: https://www.semrush.com/blog/most-cited-domains-ai/
- iPullRank query fan-out: https://ipullrank.com/expanding-queries-with-fanout
- BrightLocal ChatGPT sources: https://www.brightlocal.com/research/uncovering-chatgpt-search-sources/
- TypeSafe API: https://docs.typesafe.ai/api
- TypeSafe models and limits: https://docs.typesafe.ai/models
- OpenJev: https://github.com/GitHub30/OpenJev
- Open-weights Jev alternatives: https://rohitraj.tech/notes/jev-alternatives-open-weights-decision-models-2026
