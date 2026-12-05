"""AI Search / Generative Engine Optimization (GEO) audit module.

With AI Overviews now appearing on an estimated 30-40% of queries and ChatGPT /
Perplexity / Gemini / Claude surfacing citations, visibility in answer engines is
its own discipline. The most common reason a site is invisible to AI is a
robots.txt that blocks the AI crawlers. This module audits AI-search readiness
from afar:

- AI-crawler posture in robots.txt, grouped the way the engines document
  them (Dec 2026): search/index bots (OAI-SearchBot, Claude-SearchBot,
  PerplexityBot), user-triggered fetchers (ChatGPT-User, Claude-User,
  Perplexity-User, OAI-AdsBot, Google-GeminiNotebook), agents (Google-Agent,
  Claude-Agent) and training tokens (GPTBot, ClaudeBot, Google-Extended, CCBot,
  ...). Only blocked search/index bots cost points.
- Cloudflare managed robots.txt blocks and Content-signal lines (info)
- an optional `llms.txt` manifest (quality checked, never scored: no engine
  documents reading it)
- agent readiness: bot challenges on transactional pages, clickable
  non-semantic elements, unlabelled inputs; WebMCP / NLWeb detected as info
- extraction-readiness of the page (concise lead answer, Q&A, lists, tables,
  clear headings)
- entity clarity (Organization/Person + sameAs to Wikipedia/Wikidata)

Network fetches (robots.txt / llms.txt) are guarded and optional: pass
``robots_txt=`` / ``llms_txt=`` to analyse() to avoid I/O (used by tests).
"""

from __future__ import annotations

import re
import urllib.parse
import urllib.request

# Search/index crawlers that obey robots.txt and decide whether an engine can
# cite you. Blocking these is a real AI-search visibility loss (scored, P1).
# Google is not here: AI Overviews and AI Mode use Googlebot plus the Search
# Console generative AI setting, not a separate bot.
SEARCH_BOTS = {
    "OAI-SearchBot": "oai-searchbot",
    "Claude-SearchBot": "claude-searchbot",
    "PerplexityBot": "perplexitybot",
}
ANSWER_BOTS = SEARCH_BOTS  # backwards-compatible name
# User-triggered fetchers act for a person (a link pasted into a chat, an ad
# landing-page check). The vendors say robots.txt may not apply, so blocking
# them is mostly ineffective: reported as info, never a visibility loss.
USER_BOTS = {
    "ChatGPT-User": "chatgpt-user",
    "OAI-AdsBot": "oai-adsbot",
    "Claude-User": "claude-user",
    "Perplexity-User": "perplexity-user",
    "Google-GeminiNotebook": "google-gemininotebook",
}
# Agents browse and act (search, filter, add to cart, book). Google-Agent
# generally ignores robots.txt and may sign requests with Web Bot Auth;
# Claude-Agent is a token inside a normal browser user agent. What blocks them
# is a WAF rule or CAPTCHA, not robots.txt.
AGENT_BOTS = {
    "Google-Agent": "google-agent",
    "Claude-Agent": "claude-agent",
}
# Training/opt-out tokens: blocking these is a common, legitimate, deliberate
# choice (Cloudflare/WP one-click) and does NOT affect AI-answer citability, so
# it's reported informationally, never as a problem that tanks the score.
# Google-Extended controls training and grounding for Google's generative AI
# outside Search; it does not control AI Overviews or AI Mode and has no user
# agent of its own (Google, 24 Nov 2026).
TRAINING_BOTS = {
    "GPTBot": "gptbot",
    "ClaudeBot": "claudebot",
    "anthropic-ai": "anthropic-ai",
    "Google-Extended": "google-extended",
    "CCBot": "ccbot",
    "Bytespider": "bytespider",
    "Amazonbot": "amazonbot",
    "Applebot-Extended": "applebot-extended",
    "Meta-ExternalAgent": "meta-externalagent",
}
AI_BOTS = {**SEARCH_BOTS, **USER_BOTS, **AGENT_BOTS, **TRAINING_BOTS}
BOT_GROUPS = {
    "search_index": list(SEARCH_BOTS),
    "user_triggered": list(USER_BOTS),
    "agent": list(AGENT_BOTS),
    "training": list(TRAINING_BOTS),
}
# Usage-preference tokens (not crawlers): Google plans to honour the shared
# IETF aipref training token in early 2027. A preference, never an error.
USAGE_PREFERENCE_TOKENS = ("__usage_ai-training",)


def parse_robots(robots_text):
    """Parse robots.txt into [(agents:set[str], rules:list[(kind, path)])]."""
    groups = []
    current_agents = set()
    current_rules = []
    started_rules = False
    for raw in robots_text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        field, value = (p.strip() for p in line.split(":", 1))
        field = field.lower()
        if field == "user-agent":
            if started_rules and current_agents:
                groups.append((current_agents, current_rules))
                current_agents = set()
                current_rules = []
                started_rules = False
            current_agents.add(value.lower())
        elif field in ("allow", "disallow"):
            started_rules = True
            current_rules.append((field, value))
    if current_agents:
        groups.append((current_agents, current_rules))
    return groups


def bot_posture(robots_text, agent_token):
    """Return 'allowed' | 'blocked' | 'partial' for one bot token.

    Specific user-agent group wins over '*'. A group is 'blocked' when it
    disallows the site root with no overriding allow.
    """
    if not robots_text:
        return "allowed"  # no robots.txt → everything allowed
    groups = parse_robots(robots_text)

    def evaluate(rules):
        disallow_root = any(
            k == "disallow" and v.strip() in ("/", "/*") for k, v in rules
        )
        allow_root = any(k == "allow" and v.strip() in ("/", "/*") for k, v in rules)
        disallow_any = any(k == "disallow" and v.strip() for k, v in rules)
        if disallow_root and not allow_root:
            return "blocked"
        if disallow_any and not disallow_root:
            return "partial"
        return "allowed"

    specific = [rules for agents, rules in groups if agent_token in agents]
    if specific:
        return evaluate(specific[0])
    wildcard = [rules for agents, rules in groups if "*" in agents]
    if wildcard:
        return evaluate(wildcard[0])
    return "allowed"


def ai_bot_report(robots_text):
    return {label: bot_posture(robots_text, token) for label, token in AI_BOTS.items()}


def extraction_readiness(html):
    """Heuristic signals that AI engines can cleanly extract + cite the page."""
    low = html.lower()
    return {
        "has_faq": bool(
            re.search(r"<details", low)
            or re.search(r'"@type"\s*:\s*"faqpage"', low)
            or re.search(r"frequently asked", low)
        ),
        "has_lists": low.count("<li") >= 3,
        "has_tables": "<table" in low,
        "has_headings": len(re.findall(r"<h[2-3][\s>]", low)) >= 2,
        "has_definition_or_summary": bool(
            re.search(
                r"<dl[\s>]|<summary|class=[\"'][^\"']*(?:summary|tl;dr|key-takeaway)",
                low,
            )
        ),
    }


def entity_clarity(html):
    has_org = bool(
        re.search(r'"@type"\s*:\s*"(organization|localbusiness)"', html, re.IGNORECASE)
    )
    has_sameas = '"sameas"' in html.lower()
    has_kg_link = bool(re.search(r"wikipedia\.org|wikidata\.org", html, re.IGNORECASE))
    return {
        "organization": has_org,
        "sameAs": has_sameas,
        "knowledge_graph_link": has_kg_link,
    }


def extract_entity_name(html):
    """Best-effort brand/entity name for a knowledge-graph lookup.

    Preference: JSON-LD Organization ``name`` → ``og:site_name`` → the part of
    ``<title>`` before a common separator. Returns "" when nothing usable.
    """
    m = re.search(
        r'"@type"\s*:\s*"(?:organization|localbusiness)"[^{}]*?"name"\s*:\s*"([^"]+)"',
        html,
        re.IGNORECASE | re.DOTALL,
    )
    if m:
        return m.group(1).strip()
    m = re.search(
        r'<meta[^>]+property=["\']og:site_name["\'][^>]+content=["\']([^"\']+)["\']',
        html,
        re.IGNORECASE,
    )
    if m:
        return m.group(1).strip()
    m = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
    if m:
        # Titles are usually "Page | Brand" or "Brand - Page"; take the shorter,
        # brand-looking side (fewest words) as a heuristic.
        parts = re.split(r"\s[|\-–—:]\s", m.group(1).strip())
        parts = [p.strip() for p in parts if p.strip()]
        if parts:
            return min(parts, key=lambda p: len(p.split()))
    return ""


def validate_llms_txt(content):
    """Structural quality of an llms.txt (beyond mere presence).

    The emerging spec is Markdown: an H1 title, a short summary (blockquote or
    lead paragraph), and curated sections of Markdown links to key pages.
    """
    if not content:
        return {"present": False}
    lines = content.splitlines()
    has_title = any(re.match(r"#\s+\S", line) for line in lines)
    has_summary = any(line.lstrip().startswith(">") for line in lines) or bool(
        re.search(r"^\s*[A-Za-z][^#>\n]{40,}", content, re.MULTILINE)
    )
    targets = [t.strip() for t in re.findall(r"\[[^\]]+\]\(([^)]+)\)", content)]
    link_count = len(targets)
    unique_link_count = len(set(targets))
    section_count = len(re.findall(r"^##\s+\S", content, re.MULTILINE))
    return {
        "present": True,
        "has_title": has_title,
        "has_summary": has_summary,
        "link_count": link_count,
        "unique_link_count": unique_link_count,
        "section_count": section_count,
        "well_formed": has_title and link_count >= 3,
    }


def _named(robots_text, token):
    """True when robots.txt has a user-agent group naming this token."""
    return any(token in agents for agents, _ in parse_robots(robots_text or ""))


def robots_extras(robots_text):
    """Signals in robots.txt beyond allow/disallow.

    - Cloudflare's managed robots.txt wraps its AI-bot block in a
      "BEGIN Cloudflare Managed content" comment; owners often don't know it
      is there.
    - ``Content-signal:`` lines (Cloudflare's search / ai-input / ai-train
      vocabulary). No major engine has confirmed honouring them.
    - Usage-preference tokens such as ``__usage_ai-training`` (IETF aipref,
      Google support planned for early 2027): preferences, not crawl blocks.
    """
    text = robots_text or ""
    signals = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        m = re.match(r"content-signal\s*:\s*(.+)$", line, re.IGNORECASE)
        if m:
            signals.append(m.group(1).strip())
    low = text.lower()
    prefs = [t for t in USAGE_PREFERENCE_TOKENS if t in low]
    return {
        "cloudflare_managed": bool(
            re.search(r"cloudflare\s+managed\s+(?:content|robots)", low)
        ),
        "content_signals": signals[:5],
        "usage_preferences": prefs,
    }


_CHALLENGE_RE = re.compile(
    r"google\.com/recaptcha|recaptcha/api\.js|grecaptcha|\bg-recaptcha\b|"
    r"hcaptcha\.com|\bh-captcha\b|challenges\.cloudflare\.com/turnstile|\bcf-turnstile\b",
    re.IGNORECASE,
)
_TRANSACTION_RE = re.compile(
    r"add[\s_-]?to[\s_-]?cart|checkout|add[\s_-]?to[\s_-]?bag|book[\s_-]?now|"
    r"make a booking|reserve (?:a|your) (?:table|spot|seat)|request a quote|"
    r'action=["\'][^"\']*(?:cart|checkout|book|reserv)',
    re.IGNORECASE,
)


def _unlabelled_inputs(html):
    """Visible form fields with no label, aria-label/labelledby or title."""
    try:
        from modules.accessibility import _strip_hidden

        visible = _strip_hidden(html)
    except Exception:  # pragma: no cover - helper moved
        visible = html
    fors = set(re.findall(r'<label[^>]+for=["\']([^"\']+)', visible, re.IGNORECASE))
    count = 0
    for inp in re.findall(r"<(?:input|select|textarea)\b[^>]*>", visible, re.IGNORECASE):
        if re.search(r'type=["\']?(?:hidden|submit|button|image|reset)\b', inp, re.IGNORECASE):
            continue
        idm = re.search(r'\bid=["\']([^"\']+)', inp, re.IGNORECASE)
        if re.search(r"aria-label\b|aria-labelledby|\btitle=", inp, re.IGNORECASE):
            continue
        if idm and idm.group(1) in fors:
            continue
        count += 1
    return count


def agent_readiness(html):
    """Can a browser agent (Google-Agent, ChatGPT agent, Claude) use the page?

    Agents read screenshots, the DOM and the accessibility tree (Google's AI
    optimisation guide, web.dev "Build agent-friendly websites"). The usual
    blockers are bot challenges on the transaction itself, controls that are
    divs with click handlers, and unlabelled fields.
    """
    low = html.lower()
    clickable = 0
    for tag in re.findall(r"<(?:div|span)\b[^>]*\bonclick\s*=[^>]*>", html, re.IGNORECASE):
        if not re.search(r"\brole=|\btabindex=", tag, re.IGNORECASE):
            clickable += 1
    hrefs = re.findall(r'href=["\']([^"\']+)["\']', html, re.IGNORECASE)
    return {
        "transactional": bool(_TRANSACTION_RE.search(html)),
        "bot_challenge": bool(_CHALLENGE_RE.search(html)),
        "clickable_non_semantic": clickable,
        "unlabelled_inputs": _unlabelled_inputs(html),
        # Detected as info only; absence is never a finding.
        "webmcp": "navigator.modelcontext" in low,
        "nlweb": bool(
            "nlweb" in low
            or any(re.search(r"(?:^|/)(?:ask|mcp)/?(?:\?|$)", h) for h in hrefs)
        ),
    }


from modules import register_module  # noqa: E402
from modules.base import AuditModule  # noqa: E402


@register_module
class AISearchModule(AuditModule):
    MODULE_ID = "ai_search"
    DISPLAY_NAME = "AI Search / GEO"
    ALWAYS_ENABLED = True

    @classmethod
    def detect(cls, html: str) -> bool:
        return True

    def _fetch(self, url, path, timeout=8):
        try:
            base = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url))
            req = urllib.request.Request(
                urllib.parse.urljoin(base + "/", path),
                headers={"User-Agent": "fat-agent-aisearch/1.0"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status != 200:
                    return None
                return resp.read().decode("utf-8", errors="replace")
        except Exception:
            return None

    def _wikidata_lookup(self, name, timeout=8):
        """Return True/False if ``name`` matches a Wikidata entity, None on error.

        Uses the public wbsearchentities endpoint (no key). Network errors and
        rate limits return None so the check degrades to 'unknown', never a
        false 'no entity'.
        """
        if not name:
            return None
        try:
            params = urllib.parse.urlencode(
                {
                    "action": "wbsearchentities",
                    "search": name,
                    "language": "en",
                    "format": "json",
                    "limit": 5,
                    "type": "item",
                }
            )
            req = urllib.request.Request(
                "https://www.wikidata.org/w/api.php?" + params,
                headers={"User-Agent": "fat-agent-aisearch/1.0"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status != 200:
                    return None
                import json as _json

                data = _json.loads(resp.read().decode("utf-8", errors="replace"))
                return len(data.get("search") or []) > 0
        except Exception:
            return None

    def analyse(self, html: str, url: str = "", headers: dict = None, **kwargs) -> dict:
        robots_txt = kwargs.get("robots_txt")
        llms_txt = kwargs.get("llms_txt")
        if robots_txt is None and url:
            robots_txt = self._fetch(url, "robots.txt")
        if llms_txt is None and url:
            llms_txt = self._fetch(url, "llms.txt")

        report = ai_bot_report(robots_txt or "")
        blocked = [b for b, p in report.items() if p == "blocked"]

        entity_name = extract_entity_name(html)
        # Wikidata is a live lookup; tests inject ``wikidata_hit`` to avoid I/O.
        wikidata_hit = kwargs.get("wikidata_hit")
        if wikidata_hit is None and url and entity_name:
            wikidata_hit = self._wikidata_lookup(entity_name)

        return {
            "robots_available": robots_txt is not None,
            "ai_bots": report,
            "blocked_bots": blocked,
            "blocked_answer_bots": [b for b in blocked if b in SEARCH_BOTS],
            # only bots the file names explicitly: a wildcard block is already
            # covered by the search-bot finding
            "blocked_user_bots": [
                b
                for b in blocked
                if (b in USER_BOTS or b in AGENT_BOTS) and _named(robots_txt, AI_BOTS[b])
            ],
            "blocked_training_bots": [b for b in blocked if b in TRAINING_BOTS],
            "bot_groups": BOT_GROUPS,
            "robots_extras": robots_extras(robots_txt or ""),
            "agent": agent_readiness(html),
            "llms_txt": bool(llms_txt),
            "llms_validation": validate_llms_txt(
                llms_txt if isinstance(llms_txt, str) else ""
            ),
            "extraction": extraction_readiness(html),
            "entity": entity_clarity(html),
            "entity_name": entity_name,
            "wikidata_entity": wikidata_hit,
        }

    def score(self, analysis: dict) -> dict:
        total = 0
        details = {}

        # Only blocked ANSWER bots cost citability points; blocking training/opt-out
        # bots is a legitimate choice and is not penalised.
        blocked_answer = analysis.get("blocked_answer_bots", analysis["blocked_bots"])
        access_pts = max(0, 45 - 15 * len(blocked_answer))
        details["ai_crawler_access"] = {"score": access_pts, "max": 45}
        total += access_pts

        # llms.txt is optional: no engine documents reading it (Google says it
        # neither helps nor hurts), so its absence is never penalised. The
        # bucket stays for score-shape parity.
        llms_pts = 10
        details["llms_txt"] = {"score": llms_pts, "max": 10}
        total += llms_pts

        ex = analysis["extraction"]
        ex_pts = sum(5 for v in ex.values() if v)
        details["extraction_readiness"] = {"score": ex_pts, "max": 25}
        total += ex_pts

        ent = analysis["entity"]
        ent_pts = (
            (8 if ent["organization"] else 0)
            + (6 if ent["sameAs"] else 0)
            + (6 if ent["knowledge_graph_link"] else 0)
        )
        details["entity_clarity"] = {"score": ent_pts, "max": 20}
        total += ent_pts

        self._findings(analysis)
        return {"total": total, "max": 100, "details": details}

    def _findings(self, a: dict):
        if a.get("blocked_answer_bots"):
            self.add_finding(
                priority="P1",
                title=f"AI answer engines blocked in robots.txt: {', '.join(a['blocked_answer_bots'])}",
                description="These search/index crawlers are disallowed at the site root, so your "
                "content can't be cited in ChatGPT search, Claude or Perplexity answers. Blocking "
                "them is the most common cause of AI-search invisibility. (Google's AI Overviews "
                "and AI Mode use Googlebot and the Search Console generative AI setting instead.)",
                fix="Allow OAI-SearchBot, Claude-SearchBot and PerplexityBot in robots.txt if you "
                "want to be citable in AI answers. Training bots can stay blocked.",
                effort="low",
            )
        if a.get("blocked_training_bots"):
            self.add_finding(
                priority="P3",
                title=f"AI training bots blocked (deliberate opt-out?): {', '.join(a['blocked_training_bots'])}",
                description="These training/opt-out crawlers are disallowed. This is a common, "
                "legitimate choice and does NOT affect whether you're cited in AI answers — flagged "
                "only so you can confirm it's intentional.",
                fix="No action needed if this is your data-licensing/opt-out policy. Allow them only "
                "if you want your content used for model training.",
                effort="low",
            )
        if a.get("blocked_user_bots"):
            self.add_finding(
                priority="P3",
                title="User-triggered AI fetchers named in robots.txt: "
                + ", ".join(a["blocked_user_bots"]),
                description="These fetchers act for a person (a link pasted into a chat, an "
                "agent completing a task, an ad landing-page check). Their operators say "
                "robots.txt may not apply, so the block is mostly ineffective. It is not a "
                "visibility loss, and not the right control.",
                fix="Remove the rules if they were copied from a blocklist. To stop agents, use "
                "a WAF rule; to welcome them, make sure the WAF and CAPTCHA let verified agents "
                "(Web Bot Auth signatures) through.",
                effort="low",
            )
        rx = a.get("robots_extras") or {}
        if rx.get("cloudflare_managed") or rx.get("content_signals"):
            bits = []
            if rx.get("cloudflare_managed"):
                bits.append("a Cloudflare managed robots.txt block")
            if rx.get("content_signals"):
                bits.append("Content-signal: " + "; ".join(rx["content_signals"]))
            self.add_finding(
                priority="P3",
                title="Cloudflare-managed AI rules in robots.txt (confirm they're intended)",
                description="robots.txt carries " + " and ".join(bits) + ". Cloudflare "
                "injects these from the dashboard, so the site owner often doesn't know they "
                "exist. No major answer engine has confirmed honouring Content-signal; the "
                "disallow rules in the managed block do apply to the bots they name.",
                fix="Check Cloudflare > Security > Bots > managed robots.txt and keep only what "
                "the business has decided. No change is needed if it matches policy.",
                effort="low",
            )
        ag = a.get("agent") or {}
        agent_issues = []
        if ag.get("transactional") and ag.get("bot_challenge"):
            agent_issues.append(
                "a CAPTCHA or bot challenge (reCAPTCHA, hCaptcha or Turnstile) on a "
                "cart, checkout or booking page"
            )
        if ag.get("clickable_non_semantic", 0) >= 3:
            agent_issues.append(
                f"{ag['clickable_non_semantic']} clickable div/span elements with no role "
                "or tabindex"
            )
        if ag.get("transactional") and ag.get("unlabelled_inputs", 0):
            agent_issues.append(f"{ag['unlabelled_inputs']} unlabelled form field(s)")
        if agent_issues:
            self.add_finding(
                priority="P3",
                title="Agent readiness: AI agents may not complete tasks here",
                description="Browser agents (Google-Agent, ChatGPT agent, Claude) read the "
                "DOM and accessibility tree and act for users. Found " + "; ".join(agent_issues)
                + ". Google's guide says to let verified agents through WAF and CAPTCHA rules "
                "and to use real buttons, links and labels.",
                fix="Use <button>/<a href> for controls and <label> for fields. Exempt "
                "verified agents (Web Bot Auth signed Google-Agent and ChatGPT agent requests) "
                "from bot challenges and per-IP rate limits on search, cart, checkout and "
                "booking endpoints.",
                effort="medium",
            )
        ex = a["extraction"]
        if not (ex["has_faq"] or ex["has_definition_or_summary"]):
            self.add_finding(
                priority="P3",
                title="Low extraction-readiness for AI answers",
                description="The page lacks the structures AI engines lift most readily — a "
                "concise lead answer / summary, Q&A, or definition blocks.",
                fix="Add a concise summary or 'key takeaways' near the top and structure key "
                "points as Q&A or lists so answer engines can quote you cleanly.",
                effort="medium",
            )
        ent = a["entity"]
        if not ent["organization"]:
            self.add_finding(
                priority="P3",
                title="Weak entity signals for AI grounding",
                description="No Organization entity / `sameAs` found, so AI engines have little to "
                "ground and disambiguate your brand against.",
                fix="Add Organization schema with `sameAs` to your socials and, ideally, "
                "Wikipedia/Wikidata.",
                effort="low",
            )

        # llms.txt present but structurally weak — presence alone isn't enough.
        llms_v = a.get("llms_validation") or {}
        if llms_v.get("present") and not llms_v.get("well_formed"):
            missing = []
            if not llms_v.get("has_title"):
                missing.append("an H1 title")
            if llms_v.get("link_count", 0) < 3:
                missing.append("curated Markdown links to key pages (>=3)")
            if not llms_v.get("has_summary"):
                missing.append("a short summary")
            self.add_finding(
                priority="P3",
                title="llms.txt present but thin",
                description="An `/llms.txt` exists but is missing %s, so it gives AI "
                "engines little usable structure." % ", ".join(missing),
                fix="Structure llms.txt as Markdown: an H1 title, a one-paragraph or "
                "blockquote summary, then `## sections` of `[label](url)` links to your "
                "most important pages.",
                effort="low",
            )

        # llms.txt whose links keep pointing at the same URL (often the file
        # itself) gives AI engines no map of the site.
        if llms_v.get("present") and llms_v.get("link_count", 0) >= 3:
            uniq = llms_v.get("unique_link_count", llms_v["link_count"])
            if uniq * 2 <= llms_v["link_count"]:
                self.add_finding(
                    priority="P3",
                    title="llms.txt links repeat the same URLs",
                    description=f"{llms_v['link_count']} links in llms.txt point at "
                    f"only {uniq} distinct URL(s), so the curated list does not "
                    "actually map the site.",
                    fix="Point each llms.txt link at a distinct page or section "
                    "anchor (e.g. /pricing, /docs#install), not the same file.",
                    effort="low",
                )

        # Wikidata presence — the strongest off-site entity signal for AI grounding.
        # Only fire when the lookup actually ran (True/False); None = unknown, skip.
        if a.get("wikidata_entity") is False:
            name = a.get("entity_name") or "your brand"
            self.add_finding(
                priority="P3",
                title="No Wikidata entity found for '%s'" % name,
                description="A Wikidata (and ideally Wikipedia) entry is the strongest "
                "off-site grounding signal AI engines use to recognise and disambiguate "
                "a brand. None was found for the detected entity name.",
                fix="Establish notable, independently-sourced coverage, then create/claim "
                "a Wikidata item and link it from your Organization schema `sameAs`.",
                effort="high",
            )
