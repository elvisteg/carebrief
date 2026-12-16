import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import briefing  # noqa: E402


class ProWaitlist(unittest.TestCase):
    def test_pro_tag_does_not_change_topics(self):
        self.assertEqual(briefing.parse_topics("recalls,pro"), ["recalls"])
        self.assertEqual(briefing.parse_topics("pro"), list(briefing.DEFAULT_TOPICS))

    def test_waitlist_flags(self):
        self.assertTrue(briefing.is_pro("threats,recalls,pro"))
        self.assertTrue(briefing.is_pro("pro-only"))
        self.assertFalse(briefing.is_pro("threats,recalls"))
        self.assertTrue(briefing.wants_no_briefing("pro-only"))
        self.assertFalse(briefing.wants_no_briefing("threats,pro"))
        self.assertFalse(briefing.wants_no_briefing(""))


if __name__ == "__main__":
    unittest.main()
