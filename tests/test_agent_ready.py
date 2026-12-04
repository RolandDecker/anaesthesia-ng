#!/usr/bin/env python3
"""Agent-readiness contract tests for the anaesthesia.ng build output.

Run after build.py and agentready.py:  python3 tests/test_agent_ready.py docs
Stdlib only; no network.
"""
import json
import os
import re
import sys
import unittest

DOCS = sys.argv[1] if len(sys.argv) > 1 else "docs"
SITE_URL = "https://anaesthesia.ng"
# page groups that legitimately have no markdown twin
MD_EXEMPT = ("404", "search", "styleguide", "opportunities", "post-vacancy",
             "articles", "clinical-notes", "news", "assets")


def read(rel):
    with open(os.path.join(DOCS, rel), encoding="utf-8") as f:
        return f.read()


def ld_blocks(html):
    return [json.loads(m) for m in re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]


class AgentReadiness(unittest.TestCase):
    def test_homepage_markdown_exists(self):
        md = read("index.md")
        self.assertGreater(len(md), 300)
        self.assertIn("anaesthesia.ng", md)
        self.assertIn("/library/", md)

    def test_homepage_head_metadata(self):
        html = read("index.html")
        self.assertIn('<meta property="og:image" content="%s/assets/og-default.png">' % SITE_URL, html)
        self.assertIn('lang=', html[:120])
        self.assertIn('rel="canonical"', html)
        self.assertIn('og:type', html)

    def test_homepage_jsonld_complete(self):
        blocks = ld_blocks(read("index.html"))
        self.assertTrue(blocks)
        orgs = [b for b in blocks if b.get("@type") == "Organization"]
        self.assertTrue(orgs)
        org = orgs[0]
        for key in ("name", "description", "url", "contactPoint", "address"):
            self.assertIn(key, org)
        self.assertIn("email", org["contactPoint"][0])
        self.assertEqual(org["address"]["@type"], "PostalAddress")
        self.assertTrue([b for b in blocks if b.get("@type") == "WebSite"])

    def test_llms_txt(self):
        txt = read("llms.txt")
        self.assertTrue(txt.startswith("# anaesthesia.ng"))
        self.assertIn("## When to use this site", txt)
        self.assertIn("Accept: text/markdown", txt)
        self.assertIn("/library/", txt)

    def test_every_content_page_has_markdown(self):
        missing = []
        for root, dirs, files in os.walk(DOCS):
            for fn in files:
                if fn != "index.html":
                    continue
                rel = os.path.relpath(os.path.join(root, fn), DOCS)
                parts = rel.split(os.sep)
                if len(parts) == 1:
                    target = os.path.join(DOCS, "index.md")
                    if not os.path.exists(target) or os.path.getsize(target) < 60:
                        missing.append(rel)
                    continue
                top = parts[0]
                if top in MD_EXEMPT:
                    continue
                md = os.path.join(root, "index.md")
                if not os.path.exists(md) or os.path.getsize(md) < 60:
                    missing.append(rel)
        self.assertEqual(missing, [])

    def test_og_image_asset(self):
        size = os.path.getsize(os.path.join(DOCS, "assets", "og-default.png"))
        self.assertGreater(size, 5000)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], exit=False, verbosity=2)
