"""Guides: every page builds, has one h1, a short title and description, valid structured data,
official sources, and is listed in urls.json for the sitemap."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, ROOT)
import build_guides  # noqa: E402


class GuidesTest(unittest.TestCase):
    def test_pages(self):
        for g in build_guides.G:
            html = build_guides.guide_page(g)
            self.assertEqual(html.count("<h1"), 1, g["slug"])
            title = re.search(r"<title>(.*?)</title>", html).group(1)
            self.assertLessEqual(len(title), 60, g["slug"])
            self.assertLessEqual(len(g["desc"]), 160, g["slug"])
            self.assertGreaterEqual(len(g["sources"]), 3, g["slug"])
            self.assertTrue(all(u.startswith("https://") for _, u in g["sources"]), g["slug"])
            for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
                json.loads(block)
            for r in g["related"]:
                self.assertIn(r, build_guides.BY, g["slug"])

    def test_urls_file_matches(self):
        data = json.load(open(os.path.join(ROOT, "site", "guides", "urls.json")))
        self.assertEqual(data["urls"], build_guides.urls())
        self.assertEqual(data["reviewed"], build_guides.REVIEWED)


if __name__ == "__main__":
    unittest.main()
