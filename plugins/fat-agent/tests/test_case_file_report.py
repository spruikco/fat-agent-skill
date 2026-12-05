"""Tests for case_file_report.py, the FAT Agent house-style HTML report."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from case_file_report import collect_findings, default_case_no, module_label, render

SCORES = {
    "page_url": "https://www.example.com/",
    "overall": {"score": 49, "grade": "D"},
    "seo": {"score": 68},
    "security": {"score": 13},
    "accessibility": {"score": 67},
    "performance": {"score": 43, "measured": False},
    "findings": [
        {"priority": "P1", "title": "Missing H1 heading", "description": "No H1.",
         "fix": "Add one.", "module": "seo"},
        {"priority": "P3", "title": "No llms.txt manifest", "description": "None \u2014 yet.",
         "fix": "Add `/llms.txt`.", "module": "ai_search"},
        {"priority": "P1", "title": "Missing LocalBusiness structured data",
         "description": "x", "fix": "y", "module": "local_seo"},
    ],
}
SITEWIDE = {
    "findings": [{"priority": "P2", "title": "Orphan pages", "description": "3 affected."}],
    "module_scores": {"sitewide": {"stats": {"pages": 40, "indexable": 30}}},
}
TAGS = {"findings": [{"priority": "P1", "title": "No analytics hits fired",
                      "description": "Nothing fired.", "fix": "Install GA4."}]}


class TestCollect:
    def test_merges_sources_worst_first(self):
        found = collect_findings(SCORES, SITEWIDE, TAGS, {})
        assert [f["priority"] for f in found] == ["P1", "P1", "P1", "P2", "P3"]
        assert module_label(found[-2]) == "Site-wide"

    def test_drop_removes_false_positives(self):
        found = collect_findings(SCORES, {}, {}, {"drop": ["localbusiness"]})
        assert all("LocalBusiness" not in f["title"] for f in found)

    def test_extra_findings_lead_and_dedupe(self):
        notes = {"extra_findings": [
            {"priority": "P0", "title": "Site is down", "module": "availability"},
            {"priority": "P2", "title": "missing h1 heading"},
        ]}
        found = collect_findings(SCORES, {}, {}, notes)
        assert found[0]["title"] == "Site is down"
        assert sum(f["title"].lower() == "missing h1 heading" for f in found) == 1

    def test_reprioritise(self):
        found = collect_findings(SCORES, {}, {}, {"reprioritise": {"missing h1": "P3"}})
        assert next(f for f in found if "H1" in f["title"])["priority"] == "P3"

    def test_unknown_priority_becomes_p3(self):
        found = collect_findings({"findings": [{"title": "Odd", "priority": "urgent"}]}, {}, {}, {})
        assert found[0]["priority"] == "P3"


class TestRender:
    def test_renders_house_style_and_sections(self):
        doc = render(SCORES, SITEWIDE, TAGS, {"plan": [{"when": "Today", "title": "Go",
                                                        "items": ["Do `x`"]}]})
        assert doc.startswith("<!DOCTYPE html>")
        for needle in ("Bowlby+One", "Special+Elite", "The verdict", "Priority evidence",
                       "The rest of the file", "What to do, in order", "fatagent.app",
                       "example.com", "<code>x</code>", "40"):
            assert needle in doc, needle
        assert "data:image/webp;base64," in doc  # bundled artwork is embedded

    def test_no_em_dashes_and_code_spans(self):
        doc = render(SCORES, {}, {}, {})
        assert "\u2014" not in doc
        assert "<code>/llms.txt</code>" in doc

    def test_escapes_html_in_findings(self):
        scores = dict(SCORES, findings=[{"priority": "P1", "title": "<script>alert(1)</script>",
                                         "description": "<img src=x>", "evidence": ["<b>"]}])
        doc = render(scores, {}, {}, {"client": "A & B <Co>"})
        assert "<script>alert(1)</script>" not in doc and "<img src=x>" not in doc
        assert "A &amp; B &lt;Co&gt;" in doc

    def test_clean_site_and_missing_scores(self):
        doc = render({"page_url": "https://example.com/", "findings": []}, {}, {}, {})
        assert "Nothing urgent on file." in doc and "not scored" in doc
        assert "Priority evidence" not in doc

    def test_case_number(self):
        import datetime
        assert default_case_no("acme-tyres.com.au", datetime.date(2026, 11, 12)) == "ACME-261112"
