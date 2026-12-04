import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import signals  # noqa: E402
from signals import US_JURISDICTIONS, apply_official_counts, build_events, cluster_stories, parse_cdc_measles, disease_of, figures_of, find_countries, find_states, is_event_text, looks_english, tidy_post  # noqa: E402

NOW = datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc)


def item(title, source, hours, kind="Early signal", official=False, countries=None, summary="", social=False, origin=""):
    return {"social": social, "origin": origin, "title": title, "summary": summary, "source": source, "url": "https://x.test/" + title[:20].replace(" ", "-"),
            "category": "Alerts", "kind": kind, "official": official, "countries": countries or [],
            "country": (countries or [""])[0], "published": (NOW - timedelta(hours=hours)).isoformat()}


class Places(unittest.TestCase):
    def test_who_style_title(self):
        self.assertEqual(find_countries("Ebola disease - Democratic Republic of the Congo", "", "WHO"), ["Democratic Republic of the Congo"])

    def test_alias(self):
        self.assertEqual(find_countries("Cholera cases rise in DRC and Sudan"), ["Democratic Republic of the Congo", "Sudan"])

    def test_new_mexico_is_not_mexico(self):
        self.assertEqual(find_countries("Measles case confirmed in New Mexico"), ["United States"])

    def test_south_sudan_not_sudan(self):
        self.assertEqual(find_countries("Cholera in South Sudan"), ["South Sudan"])

    def test_turkey_the_bird(self):
        self.assertEqual(find_countries("Bird flu found on Turkey farms in Minnesota"), ["United States"])

    def test_nigeria_not_niger(self):
        self.assertEqual(find_countries("Lassa fever in Nigeria"), ["Nigeria"])

    def test_nothing_clear(self):
        self.assertEqual(find_countries("Outbreak spreads, officials say"), [])

    def test_summary_only_for_trusted_sources(self):
        self.assertEqual(find_countries("Measles update", "Cases in Vietnam", "BNO News"), [])
        self.assertEqual(find_countries("Measles update", "Cases in Vietnam", "WHO Disease Outbreak News"), ["Vietnam"])


class Figures(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(figures_of("Officials report 12 deaths and 1,250 confirmed cases"), {"deaths": 12, "cases": 1250})

    def test_year_is_not_a_count(self):
        self.assertEqual(figures_of("In 2025 cases rose"), {})

    def test_died(self):
        self.assertEqual(figures_of("At least 7 people died"), {"deaths": 7})


class Events(unittest.TestCase):
    def test_official_makes_confirmed(self):
        ev = build_events([item("Cholera - Peru", "WHO", 3, "Outbreak notice", True, ["Peru"]),
                           item("Cholera outbreak in Peru", "Blog", 9, countries=["Peru"])], NOW)
        self.assertEqual((len(ev), ev[0]["level"], ev[0]["sources"]), (1, "Confirmed", 2))

    def test_two_unofficial_is_corroborated(self):
        ev = build_events([item("Bird flu in Cambodia", "A", 3, countries=["Cambodia"]),
                           item("Avian influenza Cambodia farms", "B", 8, countries=["Cambodia"])], NOW)
        self.assertEqual(ev[0]["level"], "Corroborated")

    def test_one_blog_is_unconfirmed(self):
        ev = build_events([item("Mysterious cholera cluster", "A", 3, countries=["Chad"])], NOW)
        self.assertEqual((ev[0]["level"], ev[0]["trend"]), ("Unconfirmed", "New"))

    def test_multi_country_report_joins_both_events(self):
        ev = build_events([item("Cholera spreads in Sudan and Chad", "A", 3, countries=["Sudan", "Chad"])], NOW)
        self.assertEqual({e["country"] for e in ev}, {"Sudan", "Chad"})

    def test_old_reports_drop_out(self):
        self.assertEqual(build_events([item("Cholera in Peru", "A", 24 * 30, countries=["Peru"])], NOW), [])

    def test_no_disease_no_event(self):
        self.assertEqual(build_events([item("Hospital warns of shortage", "A", 3, countries=["Peru"])], NOW), [])

    def test_figures_prefer_official_source(self):
        ev = build_events([item("Cholera - Peru: 40 deaths", "WHO", 30, "Outbreak notice", True, ["Peru"]),
                           item("Cholera Peru: 90 deaths now", "Blog", 2, countries=["Peru"])], NOW)
        self.assertEqual((ev[0]["figures"]["deaths"], ev[0]["figures"]["official"]), (40, True))

    def test_trend_rising_and_quiet(self):
        rising = build_events([item("Cholera in Peru", "A", 80, countries=["Peru"]), item("Cholera Peru grows", "B", 5, countries=["Peru"]),
                               item("Cholera Peru cases up", "C", 9, countries=["Peru"])], NOW)
        self.assertEqual(rising[0]["trend"], "Rising")
        quiet = build_events([item("Cholera in Peru", "A", 24 * 10, countries=["Peru"])], NOW)
        self.assertEqual(quiet[0]["trend"], "Quiet")

    def test_disease_names(self):
        self.assertEqual(disease_of("H5N1 detected on farm"), "Avian influenza")


class Accuracy(unittest.TestCase):
    """Cases found in the first live data check."""

    def test_policy_story_is_not_an_event(self):
        title = "Africa CDC Welcomes Qatar's Decision to Lift Ebola-Related Travel and Visa Restrictions on Uganda"
        self.assertFalse(is_event_text(title, "Africa CDC"))
        self.assertEqual(build_events([item(title, "Africa CDC", 5, "Outbreak notice", True, ["Qatar", "Uganda"])], NOW), [])

    def test_research_posts_are_not_events(self):
        for t in ["Nature Comms: Protective effect of seasonal vaccines against H5N1", "Scientists report evidence that bred mosquitoes fend off dengue",
                  "Global Measles Vaccine Coverage Remains Fragile"]:
            self.assertFalse(is_event_text(t, "Blog"), t)

    def test_real_event_titles_pass(self):
        for t in ["Measles update: First death in Virginia", "Cholera outbreak in Peru", "Mexico: Zoo Closed Due to H5N1"]:
            self.assertTrue(is_event_text(t, "Blog"), t)

    def test_travel_notice_titles_are_trusted(self):
        self.assertTrue(is_event_text("Level 2 - Malaria in Panama", "CDC Travel Health Notices"))

    def test_global_notice_is_not_pinned_to_countries(self):
        self.assertEqual(find_countries("Level 1 - Global Dengue", "Cases in Colombia, Vietnam, Maldives", "CDC Travel Health Notices"), ["Global"])

    def test_h5n9_is_avian_influenza(self):
        self.assertEqual(disease_of("Japan reports 3rd H5N9 outbreak"), "Avian influenza")
        self.assertEqual(disease_of("HPAI detected on farm"), "Avian influenza")

    def test_unlocated_unofficial_report_makes_no_card(self):
        self.assertEqual(build_events([item("Measles cases rising", "Blog", 3)], NOW), [])
        self.assertEqual(len(build_events([item("Mpox cases rising in the Americas", "PAHO", 3, "Outbreak notice", True)], NOW)), 1)

    def test_opinion_pieces_are_not_events(self):
        self.assertFalse(is_event_text("Is Kennedy to Blame for the Return of Measles?", "Blog"))

    def test_one_personal_post_is_not_an_event(self):
        self.assertEqual(build_events([item("Cholera cases in Peru", "Mastodon", 3, countries=["Peru"], social=True, origin="a")], NOW), [])

    def test_two_authors_make_an_unconfirmed_event(self):
        ev = build_events([item("Cholera cases in Peru", "Mastodon", 3, countries=["Peru"], social=True, origin="a"),
                           item("Cholera outbreak Peru", "WordPress.com blogs", 5, countries=["Peru"], social=True, origin="b")], NOW)
        self.assertEqual((ev[0]["level"], ev[0]["sources"]), ("Unconfirmed", 2))
        self.assertIn("individuals", ev[0]["why"])

    def test_social_posts_never_corroborate(self):
        ev = build_events([item("Cholera cases in Peru", "Mastodon", 3, countries=["Peru"], social=True, origin="a"),
                           item("Cholera outbreak Peru", "Medium posts", 5, countries=["Peru"], social=True, origin="b"),
                           item("Cholera Peru reported", "A named blog", 6, countries=["Peru"])], NOW)
        self.assertEqual(ev[0]["level"], "Unconfirmed")  # one named source plus posts is still a single source

    def test_social_posts_join_an_official_event(self):
        ev = build_events([item("Cholera - Peru", "WHO", 4, "Outbreak notice", True, ["Peru"]),
                           item("Cholera cases in Peru", "Mastodon", 3, countries=["Peru"], social=True, origin="a")], NOW)
        self.assertEqual((ev[0]["level"], ev[0]["reports"]), ("Confirmed", 2))

    def test_congo_means_drc_but_republic_is_kept(self):
        self.assertEqual(find_countries("Ebola in Congo"), ["Democratic Republic of the Congo"])
        self.assertEqual(find_countries("Cases in the Republic of the Congo"), ["Republic of the Congo"])

    def test_related_official_notice(self):
        ev = build_events([item("Ebola disease: Multi-country outbreak 2026", "ECDC", 20, "Outbreak notice", True, ["Global"]),
                           item("Ebola deaths rise in DR Congo", "A", 3, countries=["Democratic Republic of the Congo"]),
                           item("Ebola in DR Congo worst outbreak", "B", 4, countries=["Democratic Republic of the Congo"])], NOW)
        drc = [e for e in ev if e["country"].startswith("Democratic")][0]
        self.assertEqual((drc["level"], drc["related"]["source"]), ("Corroborated", "ECDC"))

    def test_post_tidying_and_language(self):
        self.assertEqual(tidy_post("# Ebola deaths surpass 6,000 https://example.com/x"), "Ebola deaths surpass 6,000")
        self.assertEqual(tidy_post("Ebola deaths surpass 6,000 in DR Congo aljazeera.com/amp/news/2026/11 /29"), "Ebola deaths surpass 6,000 in DR Congo")
        self.assertTrue(looks_english("Reports of a cholera outbreak in Peru"))
        self.assertFalse(looks_english("Ebola no Congo: a guerra não é mau tempo"))

    def test_there_are_52_jurisdictions(self):
        self.assertEqual(len(US_JURISDICTIONS), 52)
        self.assertEqual(len(set(US_JURISDICTIONS)), 52)

    def test_every_jurisdiction_is_found_by_name(self):
        for name in US_JURISDICTIONS:
            if name == "Washington":
                continue  # needs "Washington State"
            self.assertEqual(find_states(f"Measles case in {name}"), [name], name)
        self.assertEqual(find_states("Measles case in Washington State"), ["Washington"])

    def test_bare_washington_is_not_a_state(self):
        self.assertEqual(find_states("Washington announces new vaccine policy"), [])

    def test_dc_and_puerto_rico(self):
        self.assertEqual(find_states("Cases rise in Washington, D.C."), ["District of Columbia"])
        self.assertEqual(find_states("Dengue emergency in Puerto Rico"), ["Puerto Rico"])

    def test_postal_codes_and_order(self):
        self.assertEqual(find_states("Measles in Lubbock, TX and Clovis, NM"), ["Texas", "New Mexico"])
        self.assertEqual(find_states("Cases in Texas then Ohio"), ["Texas", "Ohio"])

    def test_cities_and_counties_imply_a_state(self):
        self.assertEqual(find_states("Measles outbreak grows in Lubbock"), ["Texas"])
        self.assertEqual(find_states("Cases confirmed in Gaines County"), ["Texas"])
        self.assertEqual(find_states("Albuquerque clinic reports mumps"), ["New Mexico"])

    def test_ambiguous_or_foreign_places_are_not_guessed(self):
        self.assertEqual(find_states("Outbreak in Springfield"), [])
        self.assertEqual(find_states("Cases in Washington County"), [])
        self.assertEqual(find_states("Paris hospital reports measles"), [])
        self.assertEqual(find_states("Measles in Houston and Mexico City"), [])  # non-US country named: do not guess

    def test_named_state_beats_place_lookup(self):
        self.assertEqual(find_states("Houston, Ohio school closes"), ["Ohio"])

    def test_ap_style_dotted_codes(self):
        self.assertEqual(find_states("Measles spreads to Eddy County, N.M. - report"), ["New Mexico"])

    def test_ambiguous_codes_at_end_of_phrase(self):
        self.assertEqual(find_states("Measles case reported in Portland, OR"), ["Oregon"])
        self.assertEqual(find_states("Outbreak in Fort Wayne, IN."), ["Indiana"])

    def test_words_are_not_postal_codes(self):
        self.assertEqual(find_states("Report, IN brief: measles, OR mumps, ME too"), [])

    def test_us_events_collect_states(self):
        a = item("Measles in Texas", "A", 3, countries=["United States"]); a["states"] = ["Texas"]
        b = item("Measles in Texas and New Mexico", "B", 4, countries=["United States"]); b["states"] = ["Texas", "New Mexico"]
        ev = build_events([a, b], NOW)
        self.assertEqual(ev[0]["states"], ["Texas", "New Mexico"])

    def test_us_events_split_by_state(self):
        def r(title, src, h, states, official=False):
            x = item(title, src, h, countries=["United States"], official=official); x["states"] = states; return x
        rows = [r("Measles in Texas", "A", 3, ["Texas"]), r("Measles outbreak Texas grows", "B", 5, ["Texas"]),
                r("Measles in Ohio", "C", 4, ["Ohio"]),
                r("CDC: 6,000 measles cases nationwide", "CDC", 6, [], official=True)]
        ev = build_events(rows, NOW)
        by = {(e["scope"], e["state"]): e for e in ev if e["disease"] == "Measles"}
        self.assertEqual(set(by), {("national", ""), ("state", "Texas"), ("state", "Ohio")})
        self.assertEqual(by[("state", "Texas")]["reports"], 2)
        self.assertEqual(by[("state", "Texas")]["level"], "Corroborated")  # 2 outlets, no official report about Texas
        self.assertIsNone(by[("state", "Texas")]["figures"])  # the national CDC figure must not land on a state
        self.assertEqual(by[("national", "")]["level"], "Confirmed")
        self.assertIn("related", by[("state", "Texas")])  # points to the official national notice
        self.assertEqual(by[("state", "Ohio")]["level"], "Unconfirmed")  # a single outlet

    def test_non_us_events_have_no_states(self):
        self.assertEqual(build_events([item("Cholera in Peru", "A", 3, countries=["Peru"])], NOW)[0]["states"], [])

    def test_active_events_sort_before_quiet(self):
        ev = build_events([item("Cholera - Peru", "WHO", 24 * 15, "Outbreak notice", True, ["Peru"]),
                           item("Measles cases up in Chad", "A", 3, countries=["Chad"])], NOW)
        self.assertEqual([e["disease"] for e in ev], ["Measles", "Cholera"])



class PerStateFeeds(unittest.TestCase):
    def test_per_state_feed_expands_to_52(self):
        from fetch_news import expand_feeds
        feed = {"name": "US news by state", "per_state": True, "query": '"{}" outbreak', "url": "https://x.test/?q={query}"}
        out = expand_feeds([feed, {"name": "Plain", "url": "u"}])
        states = [f for f in out if f["name"].startswith("US news by state")]
        self.assertEqual(len(states), 52)
        self.assertEqual(len({f["name"] for f in states}), 52)
        self.assertIn("%22New%20Mexico%22%20outbreak", [f["url"].split("q=")[1] for f in states][31])
        self.assertEqual(out[-1]["name"], "Plain")


class TopStories(unittest.TestCase):
    def story(self, id_, title, source, hours, category="Policy", image="", official=False):
        return {"id": id_, "title": title, "source": source, "url": "https://x/" + id_, "category": category, "kind": "",
                "published": (NOW - timedelta(hours=hours)).isoformat(), "image": image, "official": official}

    def test_same_story_from_two_outlets_is_grouped(self):
        a = self.story("a", "Federal agency proposes updated payment rule for outpatient care", "Policy Desk", 6)
        b = self.story("b", "Agency proposes new outpatient care payment rule", "Health Wire", 3)
        c = self.story("c", "Rural hospital opens a shared specialty clinic", "Hospital Weekly", 2, "Hospitals")
        cluster_stories([a, b, c], NOW)
        self.assertEqual(a["coverage"], 2)
        self.assertEqual(b["dup_of"], "a")      # the first to report stays visible
        self.assertEqual(a["dup_of"], "")
        self.assertEqual(a["also"][0]["source"], "Health Wire")
        self.assertEqual(c["coverage"], 1)

    def test_unrelated_headlines_are_not_grouped(self):
        a = self.story("a", "Insurers outline plans for next year coverage options", "A", 5, "Insurance")
        b = self.story("b", "Regulators review a new therapy for a rare condition", "B", 5, "Drugs")
        cluster_stories([a, b], NOW)
        self.assertEqual((a["coverage"], b["coverage"], b["dup_of"]), (1, 1, ""))

    def test_same_outlet_or_far_apart_in_time_is_not_grouped(self):
        a = self.story("a", "State lawmakers weigh new price transparency rules", "Same", 5)
        b = self.story("b", "State lawmakers weigh new price transparency rules again", "Same", 4)
        c = self.story("c", "State lawmakers weigh new price transparency rules", "Other", 200)
        cluster_stories([a, b, c], NOW)
        self.assertTrue(a["dup_of"] == b["dup_of"] == c["dup_of"] == "")

    def test_more_coverage_and_freshness_rank_higher(self):
        wide = self.story("a", "Congress passes major hospital funding bill after long debate", "A", 10)
        wide2 = self.story("b", "Hospital funding bill passes Congress after long debate", "B", 9)
        wide3 = self.story("c", "Congress passes hospital funding bill following long debate", "C", 8)
        solo = self.story("d", "Clinic adds weekend hours for patients in town", "D", 1)
        stale = self.story("e", "Clinic updates waiting room furniture for patients in town", "E", 70)
        cluster_stories([wide, wide2, wide3, solo, stale], NOW)
        self.assertEqual(wide["coverage"], 3)
        self.assertGreater(wide["score"], solo["score"])
        self.assertGreater(solo["score"], stale["score"])

    def test_alerts_are_left_alone(self):
        a = self.story("a", "Sample recall one lot of generic pain reliever withdrawn", "FDA", 3, "Alerts")
        b = self.story("b", "Sample recall one lot of generic pain reliever withdrawn nationwide", "Local", 2, "Alerts")
        cluster_stories([a, b], NOW)
        self.assertEqual((a["dup_of"], b["dup_of"], a["coverage"]), ("", "", 1))


class OfficialFeeds(unittest.TestCase):
    def test_canonical_keeps_identifying_queries_and_drops_tracking(self):
        from fetch_news import canonical
        a = canonical("https://tools.cdc.gov/api/embed/downloader/download.asp?m=285676&c=766713")
        b = canonical("https://tools.cdc.gov/api/embed/downloader/download.asp?m=285676&c=766294")
        self.assertNotEqual(a, b)  # two CDC items that differ only by query are different items
        self.assertEqual(canonical("https://Example.com/story/?utm_source=x&utm_medium=y"), canonical("https://example.com/story"))
        self.assertEqual(canonical("https://example.com/s?id=4&utm_campaign=z"), canonical("https://example.com/s?id=4"))

    def test_feeds_json_is_valid(self):
        import json
        feeds = json.loads((Path(__file__).resolve().parent.parent / "feeds.json").read_text())
        names = [f["name"] for f in feeds]
        self.assertEqual(len(names), len(set(names)), "duplicate feed names")
        for f in feeds:
            self.assertTrue(f["url"].startswith("http") or f["url"].startswith("/"), f["name"])
            self.assertIn(f["category"], {"Alerts", "Policy", "Hospitals", "Health Tech", "Insurance", "Drugs", "Voices"}, f["name"])
            if f.get("per_state"):
                self.assertIn("{query}", f["url"])
                self.assertIn("{}", f["query"])

    def test_cdc_measles_page_is_parsed(self):
        html = "<main><p>Updated on November 25, 2026.</p><p>As of November 24, 2026, <b>6,039</b> confirmed* measles cases were reported in the United States in 2026.</p></main>"
        self.assertEqual(parse_cdc_measles(html), {"cases": 6039, "as_of": "2026-11-24"})
        self.assertIsNone(parse_cdc_measles("<p>Page redesigned, no count here</p>"))

    def test_official_count_replaces_a_news_figure_on_the_national_card_only(self):
        a = item("Measles: 6,000 cases per Local News", "Local News", 2, countries=["United States"]); a["states"] = ["Texas"]
        b = item("Measles cases in Texas grow", "Other News", 3, countries=["United States"]); b["states"] = ["Texas"]
        ev = build_events([a, b], NOW)
        apply_official_counts(ev, {"Measles": {"cases": 6039, "as_of": "2026-11-24", "source": "CDC", "url": "https://cdc.gov/x"}})
        by = {e["scope"]: e for e in ev}
        self.assertEqual(by["national"]["figures"]["cases"], 6039)
        self.assertTrue(by["national"]["figures"]["official"])
        self.assertNotEqual((by["state"]["figures"] or {}).get("cases"), 6039)  # a national count is never put on a state

    def test_figures_with_a_disease_word(self):
        self.assertEqual(figures_of("CDC: 5,412 confirmed measles cases and 6 deaths in 2026"), {"cases": 5412, "deaths": 6})
        self.assertEqual(figures_of("1,048 dengue cases reported in Florida"), {"cases": 1048})
        self.assertEqual(figures_of("In 2026 cases rose, 12 states reported cases"), {})

    def test_figures_never_come_from_social_posts(self):
        social = item("Measles: 6,000 cases now, wow", "Mastodon", 1, social=True, origin="u1", countries=["United States"])
        news = item("Measles outbreak grows in Texas", "Local News", 2, countries=["United States"])
        other = item("Measles continues to spread in Ohio", "Other News", 3, countries=["United States"])
        ev = [e for e in build_events([social, news, other], NOW) if e["scope"] == "national"][0]
        self.assertIsNone(ev["figures"])
        news2 = item("CDC confirms 5,412 measles cases this year", "CDC", 4, countries=["United States"], official=True)
        ev = [e for e in build_events([social, news, other, news2], NOW) if e["scope"] == "national"][0]
        self.assertEqual(ev["figures"]["cases"], 5412)
        self.assertTrue(ev["figures"]["official"])

    def test_official_notice_makes_a_confirmed_state_card(self):
        a = item("Wisconsin DHS reports measles outbreak in Dane County", "Wisconsin DHS", 5, kind="Outbreak notice", official=True, countries=["United States"])
        a["states"] = ["Wisconsin"]
        b = item("Measles cases rise in Madison", "Local News", 6, countries=["United States"]); b["states"] = ["Wisconsin"]
        ev = {(e["scope"], e["state"]): e for e in build_events([a, b], NOW)}
        self.assertEqual(ev[("state", "Wisconsin")]["level"], "Confirmed")


class Guidance(unittest.TestCase):
    DOC = {"publish_unreviewed": False, "diseases": {
        "Measles": {"prevention": ["MMR"], "reviewed": None},
        "Dengue": {"prevention": ["Repellent"], "reviewed": {"by": "A. Doctor, MD", "on": "2026-12-01"}}}}

    def _events(self):
        return [{"disease": "Measles", "level": "Confirmed"}, {"disease": "Measles", "level": "Corroborated"},
                {"disease": "Dengue", "level": "Confirmed"}, {"disease": "Cholera", "level": "Confirmed"}, {"disease": "Measles", "level": "Unconfirmed"}]

    def test_hidden_until_reviewed(self):
        ev = self._events()
        shown = signals.attach_guidance(ev, self.DOC)
        self.assertEqual(list(shown), ["Dengue"])
        self.assertEqual([e["has_guidance"] for e in ev], [False, False, True, False, False])

    def test_publish_switch_shows_all_but_confirmed_and_corroborated_cards(self):
        ev = self._events()
        shown = signals.attach_guidance(ev, {**self.DOC, "publish_unreviewed": True})
        self.assertEqual(set(shown), {"Measles", "Dengue"})
        self.assertEqual([e["has_guidance"] for e in ev], [True, True, True, False, False])

    def test_shipped_guidance_is_well_formed(self):
        import json
        from pathlib import Path
        root = Path(__file__).resolve().parent.parent / "data"
        doc = json.loads((root / "guidance.json").read_text())
        for name, g in doc["diseases"].items():
            self.assertIn(name, [d for d, _ in signals.DISEASES], name)
            self.assertTrue(g.get("prevention") or g.get("sick"), name)
            for l in g.get("links", []):
                self.assertTrue(l["url"].startswith("https://www.cdc.gov/"), l)
        states = json.loads((root / "state_health.json").read_text())
        self.assertEqual(set(states), set(signals.US_JURISDICTIONS))


class Wastewater(unittest.TestCase):
    def test_levels_median_and_trend(self):
        import wastewater
        rows = []
        for c in ["High", "Very High", "Moderate"]:
            rows.append({"state_territory": "Ohio", "pathogen_target": "SARS-CoV-2", "site_wval_category": c, "week_end": "2026-11-21T00:00:00.000"})
        for c in ["Low", "Low", "Moderate"]:
            rows.append({"state_territory": "Ohio", "pathogen_target": "SARS-CoV-2", "site_wval_category": c, "week_end": "2026-11-14T00:00:00.000"})
        rows.append({"state_territory": "Atlantis", "pathogen_target": "RSV", "site_wval_category": "High", "week_end": "2026-11-21"})
        st, nat, wk = wastewater.summarize_levels(rows)
        self.assertEqual(wk, "2026-11-21")
        self.assertEqual(st["Ohio"]["COVID-19"]["level"], "High")
        self.assertEqual(st["Ohio"]["COVID-19"]["high"], 2)
        self.assertEqual(st["Ohio"]["COVID-19"]["trend"], "rising")
        self.assertNotIn("Atlantis", st)
        self.assertEqual(nat["COVID-19"]["sites"], 3)

    def test_even_split_rounds_down(self):
        import wastewater
        self.assertEqual(wastewater._median_cat(["Low", "High"]), "Low")

    def test_detections_window_and_targets(self):
        import wastewater
        rows = [
            {"state_territory": "ca", "site": "1", "counties_served": "Alameda", "sample_collect_date": "2026-11-20", "pcr_target": "hmpxv clade ii", "pcr_target_detect": "yes"},
            {"state_territory": "ca", "site": "2", "counties_served": "Kern", "sample_collect_date": "2026-11-20", "pcr_target": "nvo", "pcr_target_detect": "yes"},
            {"state_territory": "ca", "site": "3", "counties_served": "Yolo", "sample_collect_date": "2026-11-22", "pcr_target": "hmpxv clade i", "pcr_target_detect": "no"},
            {"state_territory": "tx", "site": "9", "counties_served": "Harris", "sample_collect_date": "2026-10-01", "pcr_target": "hmpxv clade i", "pcr_target_detect": "yes"},
            {"state_territory": "tx", "site": "8", "counties_served": "Bexar", "sample_collect_date": "2026-11-24", "pcr_target": "hmpxv clade i", "pcr_target_detect": "yes"},
        ]
        st, nat = wastewater.summarize_detections("Mpox", rows)
        self.assertEqual(st["California"]["detected_sites"], 1)   # the broad orthopox test does not count
        self.assertEqual(st["California"]["sites"], 2)
        self.assertEqual(st["Texas"]["detected_sites"], 1)        # the October hit is outside 21 days
        self.assertTrue(st["Texas"].get("clade_i"))
        self.assertEqual(nat["states_detected"], ["California", "Texas"])
        self.assertEqual(st["Texas"]["counties"], ["Bexar"])

    def test_attach_state_and_national(self):
        import wastewater
        ww = {"states": {"Ohio": {"Measles": {"kind": "detect"}}}, "national": {"Measles": {"kind": "detect", "x": 1}}}
        ev = [{"country": "United States", "scope": "state", "state": "Ohio", "disease": "Measles"},
              {"country": "United States", "scope": "national", "disease": "Measles"},
              {"country": "Peru", "disease": "Measles"}]
        wastewater.attach(ev, ww)
        self.assertEqual(ev[0]["ww"], {"kind": "detect"})
        self.assertEqual(ev[1]["ww"]["x"], 1)
        self.assertNotIn("ww", ev[2])


class RecallsAndLeadTime(unittest.TestCase):
    def test_recalls_linked_to_foodborne_cards(self):
        now = datetime(2026, 11, 30, tzinfo=timezone.utc)
        items = [{"kind": "Recall", "title": "Company recalls cheese due to possible Listeria contamination", "summary": "", "url": "u1", "source": "FDA", "published": "2026-11-28T00:00:00+00:00"},
                 {"kind": "Recall", "title": "Pain reliever lot withdrawn", "summary": "", "url": "u2", "source": "FDA", "published": "2026-11-28T00:00:00+00:00"},
                 {"kind": "Recall", "title": "Old Listeria recall", "summary": "", "url": "u3", "source": "FDA", "published": "2026-08-01T00:00:00+00:00"}]
        ev = [{"country": "United States", "disease": "Listeria"}, {"country": "United States", "disease": "Measles"}]
        signals.attach_recalls(ev, items, now)
        self.assertEqual([r["url"] for r in ev[0]["recalls"]], ["u1"])
        self.assertNotIn("recalls", ev[1])

    def test_lead_time_kept_across_runs(self):
        hist = {}
        e1 = {"id": "a", "disease": "Measles", "first_seen": "2026-11-20T00:00:00+00:00", "first_official": None, "last_seen": "x"}
        signals.update_history([e1], hist)
        self.assertNotIn("lead_days", e1)
        # Next run: the earliest report fell out of the window, and an official notice appeared.
        e2 = {"id": "a", "disease": "Measles", "first_seen": "2026-11-22T00:00:00+00:00", "first_official": "2026-11-23T12:00:00+00:00", "last_seen": "y"}
        signals.update_history([e2], hist)
        self.assertEqual(e2["lead_days"], 3)
        self.assertEqual(e2["first_report"], "2026-11-20T00:00:00+00:00")

    def test_no_lead_when_official_came_first(self):
        e = {"id": "b", "disease": "Dengue", "first_seen": "2026-11-20T00:00:00+00:00", "first_official": "2026-11-20T00:00:00+00:00"}
        signals.update_history([e], {})
        self.assertNotIn("lead_days", e)

    def test_no_lead_for_events_already_official_when_first_seen(self):
        hist = {}
        e = {"id": "c", "disease": "Measles", "first_seen": "2026-11-01T00:00:00+00:00", "first_official": "2026-11-10T00:00:00+00:00"}
        signals.update_history([e], hist)
        self.assertNotIn("lead_days", e)

    def test_no_lead_for_seasonal_viruses(self):
        hist = {}
        e1 = {"id": "d", "disease": "COVID-19", "first_seen": "2026-11-01T00:00:00+00:00", "first_official": None}
        signals.update_history([e1], hist)
        e2 = {"id": "d", "disease": "COVID-19", "first_seen": "2026-11-01T00:00:00+00:00", "first_official": "2026-11-10T00:00:00+00:00"}
        signals.update_history([e2], hist)
        self.assertNotIn("lead_days", e2)


class Scams(unittest.TestCase):
    def test_topics(self):
        cases = {
            "Woman sentenced in Medicare fraud scheme": "Insurance and Medicare",
            "Warning on counterfeit Ozempic sold online": "Drugs and supplements",
            "Police bust food fraud ring selling fake olive oil": "Food",
            "Clinic owner charged in health care fraud kickback scheme": "Medical care",
            "Scammers pretend to be your health insurance company": "Insurance and Medicare",
        }
        for text, topic in cases.items():
            self.assertEqual(signals.scam_topic(text), topic, text)

    def test_unrelated_crime_and_scams_are_dropped(self):
        for text in ["Florida businessman sentenced for tax evasion", "How to avoid charity scams on Giving Tuesday",
                     "Facebook Marketplace scam targets shoppers", "Fake food delivery ruse before deadly shooting",
                     "Hospital opens new cancer wing",
                     "Former lodge owner pleads not guilty to arson, insurance fraud charges",
                     "Insurance fraud investigation recovers classic Harley-Davidson",
                     "Indictment against man for crop insurance fraud",
                     "Fake Pills: Confronting Vicki walkthrough in Grand Theft Auto 6",
                     "Father and son plead guilty in $600M Covid tax fraud scheme"]:
            self.assertEqual(signals.scam_topic(text), "", text)


class Clinical(unittest.TestCase):
    def test_er_state_rows_only(self):
        import surveillance
        rows = [{"week_end": "2026-11-21T00:00:00.000", "geography": "Ohio", "county": "All", "percent_visits_influenza": "1.67",
                 "ed_flu_level": "Low", "ed_trends_influenza": "Increasing", "ed_covid_level": "Data Unavailable"},
                {"week_end": "2026-11-21T00:00:00.000", "geography": "Ohio", "county": "Athens", "ed_flu_level": "High"},
                {"week_end": "2026-11-21T00:00:00.000", "geography": "United States", "county": "All", "ed_rsv_level": "Moderate", "ed_trends_rsv": "No Change"}]
        out = surveillance.summarize_ed(rows)
        self.assertEqual(out["Ohio"]["Influenza"], {"level": "Low", "trend": "rising", "pct": 1.67, "week_end": "2026-11-21"})
        self.assertNotIn("COVID-19", out["Ohio"])
        self.assertEqual(out["US"]["RSV"]["trend"], "steady")

    def test_hosp_change(self):
        import surveillance
        rows = [{"jurisdiction": "OH", "weekendingdate": "2026-11-21", "totalconfflunewadm": "347.0", "totalconfflunewadmper100k": "2.95", "totalconfflunewadmper100klevel": "Low"},
                {"jurisdiction": "OH", "weekendingdate": "2026-11-14", "totalconfflunewadm": "235.0", "totalconfflunewadmper100klevel": "Low"},
                {"jurisdiction": "OH", "weekendingdate": "2026-11-21", "totalconfrsvnewadm": "16.0", "totalconfrsvnewadmper100klevel": "Very Low"},
                {"jurisdiction": "AS", "weekendingdate": "2026-11-21", "totalconfflunewadmper100klevel": "Low"}]
        out = surveillance.summarize_hosp(rows)
        self.assertEqual(out["Ohio"]["Influenza"]["change_pct"], 48)
        self.assertEqual(out["Ohio"]["Influenza"]["admissions"], 347)
        self.assertIsNone(out["Ohio"]["RSV"]["change_pct"])   # too few admissions last week to compare
        self.assertNotIn("", out)

    def test_attach_only_respiratory_us_cards(self):
        import surveillance
        data = {"states": {"Ohio": {"er": {"Influenza": {"level": "Low"}}}}, "national": {"hosp": {"COVID-19": {"level": "Very Low"}}}}
        ev = [{"country": "United States", "scope": "state", "state": "Ohio", "disease": "Influenza"},
              {"country": "United States", "scope": "national", "disease": "COVID-19"},
              {"country": "United States", "scope": "national", "disease": "Measles"}]
        surveillance.attach(ev, data)
        self.assertEqual(ev[0]["clinical"], {"er": {"level": "Low"}})
        self.assertEqual(ev[1]["clinical"], {"hosp": {"level": "Very Low"}})
        self.assertNotIn("clinical", ev[2])


class StatePages(unittest.TestCase):
    def test_state_page_rewrites(self):
        import pages
        tpl = ('<html><head><title>Sanivius – X</title><meta name="description" content="old"></head><body>'
               '<a href="./">home</a><a href="about.html">a</a><a href="#alert-signup">s</a><a href="https://x.org/about.html">e</a></body></html>')
        out = pages.state_page(tpl, "New Mexico")
        self.assertIn("<title>New Mexico health threats – Sanivius</title>", out)
        self.assertIn('<meta name="sanivius-state" content="New Mexico">', out)
        self.assertIn('<meta name="sanivius-root" content="../../">', out)
        self.assertIn('states/new-mexico/"', out)
        self.assertIn('href="../../"', out)
        self.assertIn('href="../../about.html"', out)
        self.assertIn('href="#alert-signup"', out)
        self.assertIn('href="https://x.org/about.html"', out)
        self.assertNotIn('content="old"', out)

    def test_slugs_unique(self):
        import pages
        self.assertEqual(len({pages.slug(s) for s in signals.US_JURISDICTIONS}), 52)
        self.assertEqual(pages.slug("District of Columbia"), "district-of-columbia")


class Timeline(unittest.TestCase):
    def ev(self, **kw):
        e = {"id": "m1", "disease": "Measles", "country": "United States", "scope": "national", "level": "Corroborated",
             "reports": 5, "figures": {"cases": 40, "official": False}, "states": ["Texas"],
             "first_seen": "2026-11-20T10:00:00+00:00", "first_source": "Local News", "first_official": None, "new_24h": 0}
        e.update(kw)
        return e

    def run_day(self, hist, day, **kw):
        now = datetime(2026, 11, day, 15, tzinfo=timezone.utc)
        e = self.ev(**kw)
        signals.update_history([e], hist)
        signals.track_changes([e], hist, now)
        return e

    def test_first_run_has_milestones_but_no_changes(self):
        hist = {}
        e = self.run_day(hist, 28, new_24h=0)
        self.assertEqual([x["text"] for x in e["timeline"]], ["First report (Local News)"])
        self.assertEqual(e["since_yesterday"], [])

    def test_changes_logged_and_compared_with_yesterday(self):
        hist = {}
        self.run_day(hist, 28)
        e = self.run_day(hist, 29, level="Confirmed", first_official="2026-11-29T09:00:00+00:00", first_official_source="CDC",
                         states=["Texas", "New Mexico"], figures={"cases": 52, "official": True}, new_24h=3)
        texts = [x["text"] for x in e["timeline"]]
        self.assertEqual(texts[0], "First report (Local News)")
        self.assertIn("First report from an official agency (CDC)", texts)
        self.assertIn("Label changed from Corroborated to Confirmed", texts)
        self.assertIn("First report from New Mexico", texts)
        self.assertIn("Reported cases: 52 (was 40) — official figure", texts)
        self.assertEqual(e["since_yesterday"][0], "3 new reports in the last 24 hours")
        self.assertIn("label changed from Corroborated to Confirmed", e["since_yesterday"])
        self.assertIn("first reports from New Mexico", e["since_yesterday"])
        self.assertIn("reported cases 52 (was 40)", e["since_yesterday"])

    def test_lower_unofficial_count_is_not_logged(self):
        hist = {}
        self.run_day(hist, 28)
        e = self.run_day(hist, 29, figures={"cases": 30, "official": False})
        self.assertFalse(any("Reported cases" in x["text"] for x in e["timeline"]))

    def test_snapshots_pruned(self):
        hist = {}
        self.run_day(hist, 1)
        now = datetime(2027, 3, 1, tzinfo=timezone.utc)
        e = self.ev()
        signals.track_changes([e], hist, now)
        self.assertEqual(list(hist["m1"]["snaps"]), ["2027-03-01"])


class SocialRisks(unittest.TestCase):
    def test_topics(self):
        cases = {
            "Six dead in US military airstrike on alleged drug boat": "Conflict and war",
            "Six killed in Bangladesh amid unrest over exiled leader": "Protests and unrest",
            "University of Rochester hospital workers authorize strike": "Strikes",
            "Activist wounded in D.C. mass shooting": "Crime and gang violence",
            "Microsoft apologises for global outage affecting millions": "Outages and cyberattacks",
            "Parts of Hammond under boil water advisory": "Pollution and environment",
            "Afghanistan - Level 4: Do Not Travel": "Travel advisory",
            "Orange earthquake (Magnitude 7.4M) in United States": "Disasters",
        }
        for text, topic in cases.items():
            self.assertEqual(signals.social_topic(text), topic, text)

    def test_not_current_risks(self):
        for text in ["Oxford marks 5 years since high school mass shooting", "Mourners mark 6 months since deadly chemical spill",
                     "Duterte camp: drug war death toll too low for ICC", "Chiefs strike back in fourth quarter",
                     "Lightning strike sparks house fire", "California eases smog rules for classic cars",
                     "Japan - Level 1: Exercise Normal Precautions", "Carjacking suspect cited Grand Theft Auto VI",
                     "Stocks rally as trade war fears ease", "Attempted carjacking suspect sentenced to 3-10 years",
                     "Deadly carjacking suspect pleads not guilty", "Bank fined over accountability failures linked to cyberattack",
                     "Sheriff shares new details on 2025 mass shooting", "Vietnam Spotlight Podcast: oil spill concerns"]:
            self.assertEqual(signals.social_topic(text), "", text)


class HealthLink(unittest.TestCase):
    def test_health_link(self):
        self.assertTrue(signals.health_link("University of Rochester hospital workers authorize strike"))
        self.assertTrue(signals.health_link("Six killed in Bangladesh amid unrest"))
        self.assertTrue(signals.health_link("Boil water notice issued for Crediton"))
        self.assertFalse(signals.health_link("Edmonton transit workers ask for strike vote"))
        self.assertFalse(signals.health_link("Canadian government targeted in AI cyberattack"))

    def test_every_topic_has_impact(self):
        for name, _ in signals.SOCIAL_TOPICS:
            self.assertTrue(signals.HEALTH_IMPACT.get(name), name)


class Local(unittest.TestCase):
    def test_counties_and_cities(self):
        import local
        self.assertEqual(local.find_local("Measles case confirmed in Harris County", ["Texas"]), (["TX|Harris County"], []))
        self.assertEqual(local.find_local("Houston hospital reports flu surge", ["Texas"]), ([], ["TX|Houston"]))
        self.assertEqual(local.find_local("Boil water notice in Jackson, Mississippi", ["Mississippi"]), ([], ["MS|Jackson"]))
        self.assertEqual(local.find_local("Jackson says vaccine rules will change", ["Mississippi"]), ([], []))
        self.assertEqual(local.find_local("Austin Smith named health director", ["Texas"]), ([], []))
        self.assertEqual(local.find_local("City of Austin issues air quality alert", ["Texas"]), ([], ["TX|Austin"]))
        self.assertEqual(local.find_local("San Juan reports dengue rise", ["Puerto Rico"]), (["PR|San Juan Municipio"], []))
        self.assertEqual(local.find_local("Harris County outbreak", ["Ohio"]), ([], []))

    def test_county_key(self):
        import local
        self.assertEqual(local.county_key("Orleans Parish"), "orleans")
        self.assertEqual(local.county_key("Harris"), "harris")
        self.assertEqual(local.county_key("Aleutians West Census Area"), "aleutians west")

    def test_wastewater_counties(self):
        import wastewater
        lv = [{"state_territory": "Texas", "counties_served": "Harris,Fort Bend", "site": "1", "population_served": "500000", "pathogen_target": "SARS-CoV-2", "site_wval_category": "High"}]
        det = {"Measles": [{"state_territory": "tx", "site": "1", "counties_served": "Harris", "sample_collect_date": "2026-11-20", "pcr_target": "mev_wt", "pcr_target_detect": "yes"}]}
        out = wastewater.summarize_counties(lv, det)
        self.assertEqual(out["Texas"]["harris"][0], {"site": "1", "COVID-19": "High", "pop": 500000, "Measles detected": "2026-11-20"})
        self.assertEqual(out["Texas"]["fort bend"][0]["COVID-19"], "High")


class Hazards(unittest.TestCase):
    LOCAL = {"counties": {"CO": [["Denver County", "08031", 1], ["Boulder County", "08013", 1]], "CA": [["Los Angeles County", "06037", 1]]}}

    def alert(self, event, same, severity="Severe", certainty="Likely", status="Actual", mtype="Alert"):
        return {"properties": {"event": event, "geocode": {"SAME": same}, "severity": severity, "certainty": certainty, "status": status,
                               "messageType": mtype, "sent": "2026-12-01T05:00:00-07:00", "expires": "2026-12-02T05:00:00-07:00",
                               "headline": event, "instruction": "Avoid travel."}}

    def test_nws_grouped_by_state_and_event(self):
        import hazards
        now = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
        feats = [self.alert("Winter Storm Warning", ["008031"]), self.alert("Winter Storm Warning", ["008013"]),
                 self.alert("Flood Watch", ["006037"], severity="Moderate", certainty="Possible"),
                 self.alert("Small Craft Advisory", ["006037"]), self.alert("Heat Advisory", ["006037"], severity="Minor")]
        items = {i["title"].split(" in ")[0]: i for i in hazards.summarize_nws(feats, self.LOCAL, now)}
        self.assertEqual(set(items), {"Winter Storm Warning", "Flood Watch", "Heat Advisory"})
        w = items["Winter Storm Warning"]
        self.assertEqual((w["status"], w["risk"], w["topic"]), ("Confirmed", "High", "Snow and ice storms"))
        self.assertEqual(w["counties"], ["CO|Boulder County", "CO|Denver County"])
        self.assertEqual(w["states"], ["Colorado"])
        self.assertEqual((items["Flood Watch"]["status"], items["Flood Watch"]["risk"]), ("Possible", "Low"))
        self.assertEqual(items["Heat Advisory"]["risk"], "Low")

    def test_gdacs_levels(self):
        import hazards
        now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        feats = [{"properties": {"eventtype": "TC", "alertlevel": "Red", "name": "Typhoon X", "country": "Philippines", "todate": "2026-11-30T00:00:00"}},
                 {"properties": {"eventtype": "EQ", "alertlevel": "Green", "name": "Small quake", "todate": "2026-11-30T00:00:00"}},
                 {"properties": {"eventtype": "DR", "alertlevel": "Green", "name": "Drought in Y", "country": "Kenya", "todate": "2026-11-30T00:00:00"}}]
        items = hazards.summarize_gdacs(feats, now)
        self.assertEqual([(i["topic"], i["risk"]) for i in items], [("Hurricanes and tropical storms", "High"), ("Drought", "Low")])

    def test_news_topic_and_risk(self):
        import hazards
        self.assertEqual(hazards.hazard_news("Wildfire forces evacuation of 2,000 homes"), ("Wildfires", "High"))
        self.assertEqual(hazards.hazard_news("Heavy snow expected in Denver this weekend"), ("Snow and ice storms", "Low"))
        self.assertEqual(hazards.hazard_news("Flooding kills 12 in Vietnam"), ("Floods", "High"))
        self.assertEqual(hazards.hazard_news("NWS Tornado Warning for Bay, FL until 7:00 PM"), ("Tornadoes", "High"))
        self.assertEqual(hazards.hazard_news("Lakers end scoring drought in win"), ("", ""))
        self.assertEqual(hazards.hazard_news("Hurricanes beat Panthers in overtime game"), ("", ""))
        for text in ["Blue Jackets nix new drought vs. Penguins", "Former Wisconsin RB sets career high, ends five-year LSU drought",
                     "Blizzard creates dedicated legacy games team for Warcraft", "Extreme heat could coincide 8.5 times more often by 2100",
                     "What drought reveals about Maine's groundwater laws | Opinion", "Modeling tool paints dire picture of drought in coming decades",
                     "In our latest peer-reviewed research paper on hurricane recovery", "Billions on the line as Oregon's high court reviews wildfire claims",
                     "Hurricane flood and mold in Florida: who to call first", "Europe's wines are losing their zing in the heatwave"]:
            self.assertEqual(hazards.hazard_news(text), ("", ""), text)


class ProviderSafety(unittest.TestCase):
    def test_news_topic_and_status(self):
        import providers
        cases = {
            "Doctor's medical license suspended after patient deaths": ("Discipline and licenses", "Official action"),
            "Jury awards $12 million in malpractice verdict against Ohio hospital": ("Malpractice", "Official action"),
            "Family sues hospital alleging wrongful death after surgery": ("Malpractice", "Allegation"),
            "Nursing home cited for neglect after resident injured": ("Facility violations", "Official action"),
            "Hospital data breach exposes 500,000 patients' records": ("Patient data breaches", "Reported incident"),
            "Board of Nursing investigates complaints against nurse practitioner": ("Discipline and licenses", "Allegation"),
            "Hospital stocks rise on earnings": ("", ""),
            "Clinic opens new wing": ("", ""),
            "Gibson Area Hospital Data Breach Lawsuit Investigation": ("", ""),
            "Doctors Imaging Group Data Breach Settlement: $2,500": ("", ""),
            "Hong Kong Adventist Hospital reports data breach": ("", ""),
            "Bakersfield Memorial Hospital Birth Injury Lawyer | Bakersfield, CA": ("", ""),
            "Utah Shields Physicians From Malpractice Suits": ("", ""),
        }
        for text, want in cases.items():
            self.assertEqual(providers.provider_news(text), want, text)

    def test_cms_alerts_and_facilities(self):
        import providers
        now = datetime(2026, 12, 2, tzinfo=timezone.utc)
        local_data = {"cities": {"AL": {"Elmore": [["Elmore County"], 3000]}}}
        pen = [{"cms_certification_number_ccn": "015019", "provider_name": "MERRY WOOD LODGE", "citytown": "ELMORE", "state": "AL",
                "penalty_date": "2026-10-01", "penalty_type": "Fine", "fine_amount": "182968"},
               {"cms_certification_number_ccn": "015060", "provider_name": "SMALL PLACE", "citytown": "ELMORE", "state": "AL",
                "penalty_date": "2026-10-01", "penalty_type": "Fine", "fine_amount": "5782"}]
        dfc = [{"cms_certification_number_ccn": "015060", "provider_name": "SMALL PLACE", "citytown": "ELMORE", "state": "AL",
                "survey_date": "2026-11-01", "scope_severity_code": "J", "deficiency_category": "Quality of Life and Care Deficiencies"}]
        fac, items = providers.summarize_cms(pen, dfc, local_data, now)
        titles = sorted(i["title"] for i in items)
        self.assertEqual(titles, ["Nursing home fined $182,968: Merry Wood Lodge, Elmore, AL",
                                  "Serious violation cited (residents at immediate risk): Small Place, Elmore, AL"])
        self.assertTrue(all(i["status"] == "Official action" and i["counties"] == ["AL|Elmore County"] for i in items))
        self.assertEqual(len(fac), 2)




class MajorEvents(unittest.TestCase):
    def test_classify(self):
        import events_major as m
        cases = {
            "Chicago Marathon road closures: what to know": ("Marathons and races", "Low"),
            "Road closures for Saturday's Christmas parade in downtown Raleigh": ("Parades and holidays", "Low"),
            "Stampede at temple kills 7": ("Crowd incidents", "High"),
            "Presidential visit to Phoenix brings road closures Friday": ("Visits and summits", "Low"),
            "Runner hospitalized after collapsing at Philadelphia Marathon": ("Marathons and races", "High"),
            "Bulls beat Knicks in overtime": ("", ""),
            "Stocks rally to record": ("", ""),
            "Festival lineup announced": ("", ""),
        }
        for text, (topic, risk) in cases.items():
            got = m.event_news(text)
            self.assertEqual((got[0], got[2]), (topic, risk), text)


class ProductRecalls(unittest.TestCase):
    def test_nhtsa(self):
        import product_recalls as pr
        rows = [{"report_received_date": "2026-11-24T00:00:00.000", "nhtsa_id": "26V782000", "manufacturer": "Ford Motor Company",
                 "subject": "Carbon Monoxide May Enter Passenger Cabin", "recall_type": "Vehicle", "potentially_affected": "704152",
                 "defect_summary": "Cracks.", "consequence_summary": "Risk of injury or death from carbon monoxide poisoning.",
                 "do_not_drive": "No", "fire_risk_when_parked": "No", "recall_link": {"url": "https://www.nhtsa.gov/recalls?nhtsaId=26V782000"}},
                {"report_received_date": "2026-11-25T00:00:00.000", "nhtsa_id": "26V788000", "manufacturer": "Grand Design RV, LLC",
                 "subject": "Pitman Arm May Loosen", "recall_type": "Vehicle", "potentially_affected": "32",
                 "consequence_summary": "Increases the risk of a crash.", "do_not_drive": "No", "fire_risk_when_parked": "No"},
                {"report_received_date": "2026-11-25T00:00:00.000", "nhtsa_id": "26C001000", "manufacturer": "Graco Children's Products Inc.",
                 "subject": "Harness may loosen", "recall_type": "Child Seat", "potentially_affected": "12,000",
                 "consequence_summary": "Increases the risk of injury in a crash.", "do_not_drive": "No", "fire_risk_when_parked": "Yes"}]
        out = pr.summarize_nhtsa(rows)
        self.assertEqual(len(out), 2)  # tiny RV campaign skipped
        self.assertEqual(out[0]["title"], "Ford recalls 704,152 vehicles: Carbon Monoxide May Enter Passenger Cabin")
        self.assertEqual(out[0]["risk"], "High")
        self.assertEqual((out[1]["topic"], out[1]["advisory"]), ("Child car seats", "Park outside"))

    def test_topics(self):
        import product_recalls as pr
        self.assertEqual(pr.product_topic("Anker Recalls Power Banks Due to Fire Hazard"), "Electronics and batteries")
        self.assertEqual(pr.product_topic("Recalls Infant Swings Due to Suffocation Risk"), "Children's products")
        self.assertEqual(pr.product_topic("IKEA Recalls Dressers Due to Tip-Over Hazard"), "Home and appliances")
        self.assertEqual(pr.product_topic("Recalls Youth ATVs Due to Crash Hazard"), "Children's products")
        self.assertEqual(pr.food_drug_topic("Company recalls insulin pumps"), "Drugs and medical devices")
        self.assertEqual(pr.food_drug_topic("Recall of ground beef over E. coli"), "Food")


class PublicSafety(unittest.TestCase):
    def test_classify(self):
        import incidents as m
        cases = {
            "4 people shot in shooting at Atlanta mall": ("Mass shootings", "Reported", "High"),
            "Active shooter at Texas school; students shelter in place": ("Mass shootings", "Ongoing", "High"),
            "Man fatally shot in drive-by on South Side": ("Shootings and gun violence", "Reported", "Low"),
            "Hospital on lockdown after bomb threat": ("Police and security operations", "Ongoing", "High"),
            "National Guard troops deployed to Memphis streets": ("Police and security operations", "Reported", "Low"),
            "Curry hits 10 threes, shooting 60%": ("", "", ""),
            "Gunman sentenced for 2019 shooting": ("", "", ""),
            "Flu shots available at pharmacies": ("", "", ""),
            "Senate passes gun violence bill": ("", "", ""),
        }
        for text, want in cases.items():
            self.assertEqual(m.incident_news(text), want, text)


class Briefing(unittest.TestCase):
    def test_topics_and_area(self):
        import briefing as b
        self.assertEqual(b.parse_topics("recalls,outbreaks,bogus"), ["recalls", "threats"])
        self.assertEqual(b.parse_topics(""), b.DEFAULT_TOPICS)
        local = {"counties": {"Harris County": {}, "Houston County": {}}, "cities": {"Houston": ["Harris County", "Fort Bend County"]}}
        self.assertEqual(b.resolve_area("Texas", "Houston", local)[0], "Houston")
        self.assertEqual(b.resolve_area("Texas", "Harris", local)[1], ["TX|Harris County"])
        self.assertEqual(b.resolve_area("Texas", "Nowhere", local), ("", [], []))

    def test_build_filters(self):
        import briefing as b
        from datetime import datetime, timezone, timedelta
        now = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)
        t = (now - timedelta(hours=2)).isoformat()
        items = [
            {"category": "Alerts", "kind": "Scam and fraud", "title": "Medicare scam warning", "url": "u1", "published": t, "country": ""},
            {"category": "Alerts", "kind": "Scam and fraud", "title": "Punjab warns of fake medicines", "url": "u2", "published": t, "country": ""},
            {"category": "Alerts", "kind": "Scam and fraud", "title": "Florida man convicted in fraud", "url": "u3", "published": t, "country": ""},
            {"category": "Alerts", "kind": "Recall", "title": "Car recall", "url": "u4", "published": t, "official": True, "topic": "Vehicles", "risk": "Low"},
            {"category": "Alerts", "kind": "Recall", "title": "Car recall fire", "url": "u5", "published": t, "official": True, "topic": "Vehicles", "risk": "High"},
            {"category": "Alerts", "kind": "Public safety", "title": "Shooting in Houston", "url": "u6", "published": t, "states": ["Texas"], "cities": ["TX|Houston"]},
        ]
        secs = dict((h, [r[0] for r in rows]) for h, rows, _ in b.build({"items": items, "events": []}, "Texas", "Houston", ["TX|Harris County"], ["TX|Houston"],
                                                                         ["recalls", "scams-fraud", "safety"], {}, now))
        self.assertEqual(secs["Scams and fraud"], ["Medicare scam warning"])
        self.assertEqual(secs["Recalls"], ["Car recall fire"])
        self.assertIn("Shooting in Houston", secs["In Houston"])


class CareAccess(unittest.TestCase):
    def test_news(self):
        import care_access as m
        cases = {
            "Ransomware attack forces Ohio hospital to divert ambulances": ("Cyberattacks and outages", "High"),
            "Nurses at Kaiser hospitals in California go on strike": ("Strikes", "High"),
            "St. Mary's to close labor and delivery unit in Maine next year": ("Diversions and closures", "High"),
            "Thousands could lose Medicaid coverage under new Georgia work requirements": ("Coverage changes", "High"),
            "IV fluid shortage forces Texas hospitals to cancel surgeries": ("Drug shortages", "High"),
            "Pharmacies closed on Thanksgiving: hours": ("", ""),
            "Microsoft outage hits airlines": ("", ""),
            "Ontario nurses strike": ("", ""),
        }
        for text, (topic, risk) in cases.items():
            got = m.access_news(text)
            self.assertEqual((got[0], got[2]), (topic, risk), text)

    def test_shortages(self):
        import care_access as m
        from datetime import datetime, timezone
        now = datetime(2026, 12, 3, tzinfo=timezone.utc)
        rows = [{"generic_name": "Cefazolin Injection", "status": "Current", "initial_posting_date": "11/20/2026", "update_date": "12/02/2026",
                 "availability": "Unavailable", "therapeutic_category": ["Anti-infective"], "dosage_form": "Injection"},
                {"generic_name": "Furosemide Injection", "status": "Current", "initial_posting_date": "04/07/2020", "update_date": "12/02/2026", "availability": "Available"},
                {"generic_name": "Amoxicillin Capsule", "status": "Resolved", "initial_posting_date": "01/01/2024", "update_date": "11/28/2026"}]
        items, summary = m.summarize_shortages(rows, now)
        self.assertEqual({k: summary[k] for k in ("current", "new", "resolved")}, {"current": 2, "new": 1, "resolved": 1})
        self.assertEqual([d["name"] for d in summary["drugs"]], ["Cefazolin", "Furosemide"])
        self.assertEqual(summary["drugs"][0]["avail"], "Unavailable")
        self.assertEqual(items[0]["title"], "FDA lists a new shortage of Cefazolin (injection)")
        self.assertEqual(items[0]["risk"], "High")


class Push(unittest.TestCase):
    def test_plan(self):
        import push
        from datetime import datetime, timezone, timedelta
        now = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)
        t, old = (now - timedelta(hours=1)).isoformat(), (now - timedelta(hours=9)).isoformat()
        items = [
            {"id": "a1", "category": "Alerts", "kind": "Public safety", "title": "Active shooter at mall", "published": t, "risk": "High", "states": ["Texas"], "counties": ["TX|Harris County"], "cities": []},
            {"id": "a2", "category": "Alerts", "kind": "Public safety", "title": "Man shot downtown", "published": t, "risk": "Low", "states": ["Texas"], "cities": ["TX|Houston"]},
            {"id": "a3", "category": "Alerts", "kind": "Care access", "title": "Hospital closes ER", "published": t, "risk": "High", "states": ["Ohio"]},
            {"id": "a4", "category": "Alerts", "kind": "Recall", "title": "Car recall: do not drive", "published": t, "risk": "High", "official": True, "topic": "Vehicles", "advisory": "Do not drive"},
            {"id": "a5", "category": "Alerts", "kind": "Public safety", "title": "Old shooting", "published": old, "risk": "High", "states": ["Texas"]},
            {"id": "a6", "category": "Alerts", "kind": "Natural hazard", "title": "Flood news", "published": t, "risk": "High", "states": ["Texas"]},
        ]
        plan = push.plan({"items": items, "events": []}, now, {"Texas": "TX", "Ohio": "OH"})
        got = {(n["scope"], n["key"].split(":")[-1]) for n in plan}
        self.assertEqual(got, {("area", "a1"), ("state", "a3"), ("national", "a4")})
        area = [n for n in plan if n["scope"] == "area"][0]
        self.assertEqual(push.filters(area), [{"field": "tag", "key": "area", "relation": "=", "value": "TX|Harris County"}])

if __name__ == "__main__":
    unittest.main()
