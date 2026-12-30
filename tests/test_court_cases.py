import datetime as dt
import json
import os
import tempfile
import unittest

import court_cases as cc

TEXT = """United States Judicial Panel on Multidistrict Litigation Report Date: 12/1/2026
District Judge (Title) Docket No.   Litigation Actions Now
Pending
Total Actions
(Historical)
FLS Robin L. Rosenberg (U.S. District Judge) MDL -2924   IN RE: Zantac (Ranitidine) Products Liability Litigation 1,030 15,018
PAE Harvey Bartle, III (Sr. District Judge) MDL -2848   IN RE: Zostavax (Zoster Vaccine Live) Products Liability Litigation 826 2,665
NYS Paul A. Engelmayer (U.S. District Judge) MDL -3028   IN RE: ONE Apus Container Ship Incident on November 30, 2020 76 79
ILN Mary M. Rowland (U.S. District Judge) MDL -3060   IN RE: Hair Relaxer Marketing, Sales Practices, and Products
Liability Litigation 11,877 16,059
John R. Tunheim (Sr. District Judge) MDL -2998   IN RE: Pork Antitrust Litigation 51 54
NJ Somebody (U.S. District Judge) MDL -3999   IN RE: Glowkid Night Light Products Liability Litigation 40 41
CAN Someone (U.S. District Judge) MDL -3998   IN RE: Acme Corporation Very Long Named Widget Products Liability Litigation 40 41
FLS Federico A. Moreno (Sr. District Judge) MDL -2599   IN RE: Takata Airbag Products Liability Litigation 8 350
"""


class CourtCasesTest(unittest.TestCase):
    def test_parse_wraps_and_commas(self):
        rows = {r["n"]: r for r in cc.parse_text(TEXT)}
        self.assertEqual(rows[2924]["pend"], 1030)
        self.assertEqual(rows[2924]["dist"], "FLS")
        self.assertEqual(rows[3060]["name"], "Hair Relaxer Marketing, Sales Practices, and Products Liability Litigation")
        self.assertEqual(rows[3060]["total"], 16059)
        self.assertEqual(rows[2998]["dist"], "")

    def test_pick_family_cases(self):
        cases, new = cc.pick(cc.parse_text(TEXT))
        ns = [c["n"] for c in cases]
        self.assertEqual(ns[0], 3060)                  # most lawsuits first
        self.assertIn(2924, ns)
        self.assertNotIn(2848, ns)                     # vaccines left out
        self.assertNotIn(2998, ns)                     # not a product case
        self.assertNotIn(2599, ns)                     # under 10 pending
        self.assertNotIn(3998, ns)                     # unknown and too long a name to match safely
        z = [c for c in cases if c["n"] == 2924][0]
        self.assertIn("zantac", z["terms"])
        self.assertIn("zantac 360", z["not"])
        self.assertEqual(z["court"], "the Southern District of Florida")
        g = [c for c in cases if c["n"] == 3999][0]
        self.assertEqual((g["label"], g["terms"], g["kind"]), ("Glowkid Night Light", ["glowkid night light"], "other"))
        self.assertEqual(len(new), 2)

    def test_named_new_cases_and_skips(self):
        text = ("SDNY A (U.S. District Judge) MDL -3190   IN RE: ByHeart, Inc., Infant Formula Marketing, Sales Practices, and Products Liability Litigation 120 120\n"
                "SC B (U.S. District Judge) MDL -3191   IN RE: Non-AFFF Firefighter Turnout Gear Marketing, Sales Practices, and Products Liability Litigation 50 50\n")
        cases, new = cc.pick(cc.parse_text(text))
        self.assertEqual([(c["label"], c["kind"]) for c in cases], [("ByHeart infant formula", "baby")])
        self.assertEqual(new, [])

    def test_every_described_case_says_what_is_claimed(self):
        for n, (label, kind, terms, nots, note) in list(cc.CASES.items()) + [(0, v) for _, v in cc.NAME_CASES]:
            self.assertTrue(note.startswith("The claims are about"), n)
            self.assertIn(kind, ("med", "device", "baby", "home", "car"))
            self.assertTrue(terms)
            self.assertNotIn(n, cc.SKIP)

    def test_real_pdf_layout(self):
        try:
            from reportlab.lib.pagesizes import letter, landscape
            from reportlab.pdfgen import canvas
        except ImportError:
            self.skipTest("reportlab not installed")
        import io
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=landscape(letter))
        y = 560
        for line in TEXT.strip().splitlines():
            c.setFont("Helvetica", 8)
            c.drawString(30, y, line)
            y -= 12
        c.save()
        rows = {r["n"]: r for r in cc.parse_text(cc.pdf_text(buf.getvalue()))}
        self.assertEqual(rows[3060]["pend"], 11877)
        self.assertEqual(rows[2924]["total"], 15018)

    def test_candidates_and_dates(self):
        now = dt.datetime(2026, 12, 30, 12, tzinfo=dt.timezone.utc)
        html = '<a href="/sites/jpml/files/Pending_MDL_Dockets_By_Actions_Pending-December-1-2026.pdf">x</a>'
        urls = cc.candidates(now, html)
        self.assertTrue(urls[0].endswith("December-1-2026.pdf"))
        self.assertEqual(len(urls), len(set(urls)))
        self.assertEqual(cc.report_date(urls[0]), "2026-12-01")
        self.assertTrue(any(u.endswith("October-1-2026.pdf") for u in urls))

    def test_fetch_falls_back_to_seed_and_keeps_good_list(self):
        now = dt.datetime(2026, 12, 30, 12, tzinfo=dt.timezone.utc)
        with tempfile.TemporaryDirectory() as d:
            cache = os.path.join(d, "court.json")
            def broken(url):
                raise OSError("blocked")
            out = cc.fetch(now, cache_path=cache, seed_path="data/court_seed.json", get=broken)
            self.assertGreaterEqual(len(out["cases"]), 30)
            self.assertEqual(out["report_date"], "2026-07-01")
            def junk(url):
                return b"%PDF-1.4 nothing here" if url.endswith(".pdf") else b""
            later = now + dt.timedelta(days=2)
            out2 = cc.fetch(later, cache_path=cache, seed_path="data/court_seed.json", get=junk)
            self.assertEqual(out2["report_date"], "2026-07-01")   # a PDF that does not parse never replaces the list
            sj = cc.site_json(out2, later)
            self.assertTrue(all(c["t"] and c["m"] for c in sj["c"]))

    def test_fetch_uses_new_report(self):
        now = dt.datetime(2026, 12, 30, 12, tzinfo=dt.timezone.utc)
        orig = cc.pdf_text
        big = "\n".join(f"NJ J (U.S. District Judge) MDL -{n}   IN RE: X Products Liability Litigation {100 + i} {200 + i}" for i, n in enumerate(list(cc.CASES)[:20]))
        cc.pdf_text = lambda data: big
        try:
            with tempfile.TemporaryDirectory() as d:
                def get(url):
                    if url == cc.INDEX_URL:
                        return b'Pending_MDL_Dockets_By_Actions_Pending-December-1-2026.pdf'
                    return b"%PDF-1.7" if url.endswith("December-1-2026.pdf") else (_ for _ in ()).throw(OSError())
                out = cc.fetch(now, cache_path=os.path.join(d, "c.json"), get=get)
                self.assertEqual(out["report_date"], "2026-12-01")
                self.assertEqual(len(out["cases"]), 20)
        finally:
            cc.pdf_text = orig


if __name__ == "__main__":
    unittest.main()
