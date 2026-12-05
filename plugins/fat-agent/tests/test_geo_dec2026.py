"""Dec 2026 Google / GEO / AEO refresh: bot groups, Google-Extended, robots.txt
status, Cloudflare managed rules, agent readiness, Favorites, URL slugs, back
button app handoffs, crawler logs and the update timeline."""

import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import ai_crawler_logs as acl  # noqa: E402
import update_impact  # noqa: E402
from modules import ai_search as ai  # noqa: E402
from modules.ai_search import AISearchModule  # noqa: E402
from modules.crawlability import CrawlabilityModule  # noqa: E402
from modules.google_guidelines import GoogleGuidelinesModule  # noqa: E402


def _ai(html="<html></html>", robots="", llms=None):
    m = AISearchModule()
    a = m.analyse(html, url="", robots_txt=robots, llms_txt=llms, wikidata_hit=None)
    s = m.score(a)
    return a, s, {f["title"]: f for f in m.findings}


# ------------------------------------------------------------ bot groups
def test_google_extended_is_training_not_answer():
    assert "Google-Extended" in ai.TRAINING_BOTS
    assert "Google-Extended" not in ai.SEARCH_BOTS
    a, s, f = _ai(robots="User-agent: Google-Extended\nDisallow: /\n")
    assert a["blocked_answer_bots"] == []
    assert "Google-Extended" in a["blocked_training_bots"]
    assert not any(x["priority"] == "P1" for x in f.values())
    assert s["details"]["ai_crawler_access"]["score"] == 45


def test_claude_searchbot_block_is_p1():
    a, s, f = _ai(robots="User-agent: Claude-SearchBot\nDisallow: /\n")
    assert a["blocked_answer_bots"] == ["Claude-SearchBot"]
    assert any(x["priority"] == "P1" for x in f.values())
    assert s["details"]["ai_crawler_access"]["score"] == 30


def test_new_bot_tokens_known():
    for label in ("OAI-AdsBot", "Claude-User", "Perplexity-User", "Google-GeminiNotebook"):
        assert label in ai.USER_BOTS
    assert set(ai.AGENT_BOTS) == {"Google-Agent", "Claude-Agent"}
    assert set(ai.BOT_GROUPS) == {"search_index", "user_triggered", "agent", "training"}


def test_named_user_fetcher_block_is_info_not_loss():
    a, s, f = _ai(robots="User-agent: ChatGPT-User\nDisallow: /\n")
    assert a["blocked_user_bots"] == ["ChatGPT-User"]
    hit = [x for t, x in f.items() if "User-triggered AI fetchers" in t]
    assert hit and hit[0]["priority"] == "P3"
    assert s["details"]["ai_crawler_access"]["score"] == 45


def test_wildcard_block_does_not_raise_user_finding():
    a, _, f = _ai(robots="User-agent: *\nDisallow: /\n")
    assert a["blocked_user_bots"] == []
    assert not any("User-triggered" in t for t in f)


# ------------------------------------------------------------ llms.txt
def test_llms_absence_not_penalised_or_flagged():
    _, s, f = _ai(llms=None)
    assert s["details"]["llms_txt"] == {"score": 10, "max": 10}
    assert not any("llms.txt" in t for t in f)


def test_llms_quality_still_checked():
    _, _, f = _ai(llms="just text")
    assert any("llms.txt present but thin" in t for t in f)


# ------------------------------------------------------------ Cloudflare
CF_ROBOTS = """# BEGIN Cloudflare Managed content
User-agent: *
Content-Signal: search=yes, ai-train=no
Allow: /

User-agent: GPTBot
Disallow: /
# END Cloudflare Managed Content
"""


def test_cloudflare_managed_and_content_signal():
    rx = ai.robots_extras(CF_ROBOTS)
    assert rx["cloudflare_managed"] is True
    assert rx["content_signals"] == ["search=yes, ai-train=no"]
    _, _, f = _ai(robots=CF_ROBOTS)
    hit = [x for t, x in f.items() if "Cloudflare-managed" in t]
    assert hit and hit[0]["priority"] == "P3"


def test_usage_preference_token_recognised_not_error():
    rx = ai.robots_extras("User-agent: __usage_ai-training\nDisallow: /\n")
    assert rx["usage_preferences"] == ["__usage_ai-training"]
    _, _, f = _ai(robots="User-agent: __usage_ai-training\nDisallow: /\n")
    assert not any(x["priority"] in ("P0", "P1") for x in f.values())


# ------------------------------------------------------------ agent readiness
CHECKOUT = (
    '<form action="/checkout"><input type="text" name="card">'
    '<div class="g-recaptcha" data-sitekey="x"></div>'
    '<script src="https://www.google.com/recaptcha/api.js"></script>'
    '<div onclick="go()">Pay</div><div onclick="a()">A</div><span onclick="b()">B</span>'
    "</form>"
)


def test_agent_readiness_flags_challenge_on_checkout():
    a, _, f = _ai(html=CHECKOUT)
    ag = a["agent"]
    assert ag["transactional"] and ag["bot_challenge"]
    assert ag["clickable_non_semantic"] == 3
    assert ag["unlabelled_inputs"] == 1
    hit = [x for t, x in f.items() if t.startswith("Agent readiness")]
    assert hit and hit[0]["priority"] == "P3"


def test_agent_readiness_quiet_on_plain_page():
    a, _, f = _ai(html='<p>About us</p><script src="https://www.google.com/recaptcha/api.js"></script>')
    assert a["agent"]["bot_challenge"] and not a["agent"]["transactional"]
    assert not any(t.startswith("Agent readiness") for t in f)


def test_webmcp_and_nlweb_detected_as_info_only():
    a, _, f = _ai(html='<script>navigator.modelContext.provideContext({})</script><a href="/ask">Ask</a>')
    assert a["agent"]["webmcp"] and a["agent"]["nlweb"]
    assert not any(t.startswith("Agent readiness") for t in f)
    a2, _, _ = _ai(html="<p>x</p>")
    assert not a2["agent"]["webmcp"] and not a2["agent"]["nlweb"]


# ------------------------------------------------------------ robots.txt status
def _crawl(status):
    m = CrawlabilityModule()
    a = m.analyse("<html></html>", "https://x.example/", robots_txt="", robots_status=status)
    m.score(a)
    return a, m.findings


def test_robots_429_and_5xx_are_p1():
    for code in (429, 503):
        a, findings = _crawl(code)
        assert a["robots_status"] == code
        assert any(f["priority"] == "P1" and str(code) in f["title"] for f in findings)


def test_robots_200_and_404_fine():
    for code in (200, 404, None):
        _, findings = _crawl(code)
        assert not any("robots.txt answers" in f["title"] for f in findings)


# ------------------------------------------------------------ google_guidelines
def _gg(html, url="https://acme.example/services/"):
    m = GoogleGuidelinesModule()
    a = m.analyse(html, url=url, today=dt.date(2026, 12, 5))
    m.score(a)
    return a, {f["title"]: f for f in m.findings}


def test_legacy_preferred_source_button_flagged():
    _, f = _gg('<html><body><div class="google-add-preferred-source-btn"></div></body></html>')
    assert "Google 'Preferred source' button uses the old name" in f
    _, f2 = _gg(
        '<html><body><div class="google-add-preferred-source-btn"></div>'
        '<div class="google-favorites-btn" data-label="source"></div></body></html>'
    )
    assert "Google 'Preferred source' button uses the old name" not in f2


def test_underscore_slug_p3():
    _, f = _gg("<html></html>", url="https://acme.example/blocked_drains/")
    assert f["URL uses underscores between words"]["priority"] == "P3"
    _, f2 = _gg("<html></html>", url="https://acme.example/blocked-drains/")
    assert "URL uses underscores between words" not in f2


def test_back_button_app_handoff_not_flagged():
    handoff = (
        "<html><body><script>window.addEventListener('popstate', function(){"
        "window.location.href = 'intent://open#Intent;scheme=myapp;end'})</script></body></html>"
    )
    a, _ = _gg(handoff)
    assert a["back_button_hijack"] is False
    hijack = (
        "<html><body><script>window.addEventListener('popstate', function(){"
        "window.location.href = 'https://ads.example/more'})</script></body></html>"
    )
    a2, f2 = _gg(hijack)
    assert a2["back_button_hijack"] is True
    assert any("Back button hijacking" in t for t in f2)


# ------------------------------------------------------------ crawler logs
def _line(ua, status="200", path="/p"):
    return (
        '1.1.1.1 - - [01/Dec/2026:10:00:00 +0000] "GET %s HTTP/1.1" %s 10 "-" "%s"'
        % (path, status, ua)
    )


def test_logs_google_extended_not_listed():
    assert "Google-Extended" not in acl.AI_BOTS


def test_logs_claude_searchbot_is_answer_bot():
    stats, total, matched = acl.parse_lines([_line("Mozilla/5.0 (compatible; Claude-SearchBot/1.0)")])
    report = acl.build_report(stats, total, matched)
    assert report["answer_bots_seen"] == ["Claude-SearchBot"]


def test_logs_agent_refused_p2():
    ua = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling)"
    lines = [_line(ua, "403")] * 4
    stats, total, matched = acl.parse_lines(lines)
    report = acl.build_report(stats, total, matched)
    assert report["agent_bots_seen"] == ["Google-Agent"]
    assert any(
        f["priority"] == "P2" and "refused" in f["title"] for f in report["findings"]
    )


def test_logs_user_fetchers_grouped():
    stats, total, matched = acl.parse_lines(
        [_line("Mozilla/5.0 (compatible; Perplexity-User/1.0)"),
         _line("Mozilla/5.0 (compatible; Claude-User/1.0)")]
    )
    report = acl.build_report(stats, total, matched)
    assert set(report["user_bots_seen"]) == {"Perplexity-User", "Claude-User"}
    assert report["answer_bots_seen"] == []


# ------------------------------------------------------------ update timeline
def test_new_updates_in_timeline():
    rows = {name: (start, days, kind) for name, start, days, kind in update_impact.GOOGLE_UPDATES}
    assert rows["September 2026 spam update"] == ("2026-09-24", 14, "spam")
    assert rows["November 2026 core update"] == ("2026-11-10", 14, "core")
    assert rows["November 2024 core update"][1] == 24
    assert not any("December 2026" in n for n in rows)
