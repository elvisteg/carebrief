import datetime as dt
import json
import os
import tempfile
import unittest

import fda_warnings

XML = b"""<rss><channel>
<item><title>Conopco Inc. d/b/a Unilever - 738945 - 11/24/2026 - U.S. Food and Drug Administration (.gov)</title><link>https://example.org/a</link></item>
<item><title>Old Co LLC - 100001 - 01/02/2023 - U.S. Food and Drug Administration (.gov)</title><link>https://example.org/b</link></item>
<item><title>FDA hits API makers with warning letters - Fierce Pharma</title><link>https://example.org/c</link></item>
</channel></rss>"""


class WarningLettersTest(unittest.TestCase):
    def test_parse_and_keep(self):
        rows = fda_warnings.parse(XML)
        self.assertEqual([r["num"] for r in rows], ["738945", "100001"])
        self.assertEqual(rows[0]["key"], "conopco unilever")
        path = os.path.join(tempfile.mkdtemp(), "w.json")
        kept = fda_warnings.fetch(dt.datetime(2026, 12, 6, tzinfo=dt.timezone.utc), path, get=lambda url: XML)
        self.assertEqual([r["num"] for r in kept], ["738945"])  # older than two years is dropped
        self.assertEqual(len(json.load(open(path))), 1)

    def test_key(self):
        self.assertEqual(fda_warnings.key("Mylan Pharmaceuticals Inc., a Viatris Company"), "mylan pharmaceuticals a viatris")


if __name__ == "__main__":
    unittest.main()
