"""Tests for build_stats. Run: python -m unittest discover -s scripts"""

import unittest
import xml.etree.ElementTree as ET
from datetime import date, timedelta

import build_stats as bs

HTML = """
<td tabindex="0" data-ix="0" style="width: 11px" data-date="2026-05-26" id="contribution-day-component-2-21" data-level="0" class="ContributionCalendar-day"></td>
<td tabindex="0" data-ix="0" style="width: 11px" data-date="2026-05-27" id="contribution-day-component-3-21" data-level="4" class="ContributionCalendar-day"></td>
<td tabindex="0" data-ix="0" style="width: 11px" data-date="2026-09-23" id="contribution-day-component-3-38" data-level="1" class="ContributionCalendar-day"></td>
<tool-tip id="t1" for="contribution-day-component-2-21" class="sr-only">No contributions on May 26th.</tool-tip>
<tool-tip id="t2" for="contribution-day-component-3-21" class="sr-only">10 contributions on May 27th.</tool-tip>
<tool-tip id="t3" for="contribution-day-component-3-38" class="sr-only">1 contribution on September 23rd.</tool-tip>
"""


def run(start: date, counts: list[int]) -> dict:
    return {start + timedelta(days=i): c for i, c in enumerate(counts)}


class ParseTests(unittest.TestCase):
    def test_parse_contributions_html(self):
        self.assertEqual(bs.parse_contributions_html(HTML), {
            date(2026, 5, 26): 0, date(2026, 5, 27): 10, date(2026, 9, 23): 1})


class StreakTests(unittest.TestCase):
    def test_current_streak_allows_empty_today(self):
        today = date(2026, 12, 13)
        days = run(date(2026, 12, 9), [0, 2, 1, 3, 0])   # 10th..12th active, today empty
        self.assertEqual(bs.current_streak(days, today), 3)

    def test_current_streak_counts_today(self):
        today = date(2026, 12, 13)
        days = run(date(2026, 12, 11), [1, 1, 1])
        self.assertEqual(bs.current_streak(days, today), 3)

    def test_current_streak_broken(self):
        today = date(2026, 12, 13)
        days = run(date(2026, 12, 9), [4, 4, 0, 0, 0])
        self.assertEqual(bs.current_streak(days, today), 0)

    def test_longest_streak_across_years(self):
        days = run(date(2025, 12, 29), [1, 1, 1, 1, 1, 0, 1])   # Dec 29 .. Jan 2 = 5 days
        self.assertEqual(bs.longest_streak(days), 5)

    def test_longest_streak_empty(self):
        self.assertEqual(bs.longest_streak({}), 0)


class SeriesTests(unittest.TestCase):
    def test_weekly_series_length_and_sum(self):
        today = date(2026, 12, 13)
        days = run(today - timedelta(days=400), [1] * 401)
        weeks = bs.weekly_series(days, today, 52)
        self.assertEqual(len(weeks), 52)
        self.assertEqual(weeks, [7] * 52)

    def test_year_totals(self):
        today = date(2026, 12, 13)
        days = {today: 2, today - timedelta(days=364): 3, today - timedelta(days=365): 50}
        self.assertEqual(bs.year_totals(days, today), (5, 2))


class LanguageTests(unittest.TestCase):
    def test_languages_excludes_profile_repo_and_forks(self):
        repos = [
            {"name": "brunocmg99", "fork": False, "languages": {"Python": 9000}},
            {"name": "fork-of-x", "fork": True, "languages": {"Go": 5000}},
            {"name": "app", "fork": False, "languages": {"JavaScript": 300, "CSS": 100}},
        ]
        self.assertEqual(bs.aggregate_languages(repos, exclude={"brunocmg99"}),
                         [("JavaScript", 0.75), ("CSS", 0.25)])

    def test_languages_groups_tail_as_other(self):
        repos = [{"name": "a", "fork": False, "languages": {f"L{i}": 10 for i in range(8)}}]
        result = bs.aggregate_languages(repos, exclude=set(), top=5)
        self.assertEqual(len(result), 6)
        self.assertEqual(result[-1][0], "Other")
        self.assertAlmostEqual(sum(s for _, s in result), 1.0)


class RenderTests(unittest.TestCase):
    metrics = {"total": 0, "current": 0, "longest": 0, "active": 0, "weeks": [0] * 52}

    def test_render_all_zero_is_valid_xml(self):
        svg = bs.render_card(self.metrics, [], date(2026, 12, 13))
        root = ET.fromstring(svg)
        self.assertEqual(root.get("height"), "290")
        self.assertNotIn("nan", svg.lower())

    def test_languages_empty_hides_bar(self):
        svg = bs.render_card(self.metrics, [], date(2026, 12, 13))
        self.assertNotIn("Languages", svg)

    def test_languages_present_shows_bar(self):
        svg = bs.render_card(self.metrics, [("Python", 1.0)], date(2026, 12, 13))
        ET.fromstring(svg)
        self.assertIn("Languages in public repositories", svg)
        self.assertIn("Python", svg)


class SvgkitTests(unittest.TestCase):
    def test_display_unknown_char_falls_back(self):
        from svgkit import Doc, svg_doc
        doc = Doc("t")
        svg = svg_doc(100, 40, doc.display("PYé~", 0, 0, 20, "#fff"), "t", doc.defs)
        ET.fromstring(svg)

    def test_display_width_scales_with_cap(self):
        from svgkit import display_width
        self.assertAlmostEqual(display_width("SQL", 40), 2 * display_width("SQL", 20))


if __name__ == "__main__":
    unittest.main()
