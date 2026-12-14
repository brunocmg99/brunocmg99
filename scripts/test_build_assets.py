"""Tests for build_assets and fetch_logos. Run: python -m unittest discover -s scripts"""

import re
import unittest
import xml.etree.ElementTree as ET

import build_assets as ba
import fetch_logos as fl

ALL = [t for _, techs in ba.STACK for t in techs]


def external_refs(svg: str) -> list[str]:
    hrefs = re.findall(r'href="([^"]*)"', svg)
    urls = re.findall(r"url\(\s*['\"]?([^)'\"\s]+)", svg)
    return [r for r in hrefs + urls if not r.startswith("#")]


class StackTests(unittest.TestCase):
    def test_slugs_are_unique(self):
        slugs = [t.slug for t in ALL]
        self.assertEqual(len(slugs), len(set(slugs)))

    def test_every_logo_is_vendored_and_listed(self):
        sources = (ba.LOGOS / "SOURCES.md").read_text(encoding="utf-8")
        for t in ALL:
            if isinstance(t.mark, ba.Logo):
                self.assertTrue((ba.LOGOS / f"{t.mark.file}.svg").exists(), t.mark.file)
                self.assertIn(f"`{t.mark.file}.svg`", sources)
        for name in fl.LOGOS:
            self.assertTrue((ba.LOGOS / f"{name}.svg").exists(), name)

    def test_logo_sizes_stay_in_the_brief(self):
        for t in ALL:
            self.assertTrue(38 <= t.mark.size <= 50 if not isinstance(t.mark, str) else True, t.slug)

    def test_tiles_are_self_contained_svg(self):
        for t in ALL:
            svg = ba.tile(t)
            root = ET.fromstring(svg)
            self.assertEqual(root.get("width"), str(ba.TILE_W))
            self.assertNotIn("<script", svg)
            self.assertEqual(external_refs(svg), [], t.slug)
            title = root.find("{http://www.w3.org/2000/svg}title").text
            self.assertIn(t.label.replace("|", " "), title)

    def test_learning_tiles_are_dashed(self):
        for t in ALL:
            self.assertEqual("stroke-dasharray" in ba.tile(t), t.learning, t.slug)

    def test_ids_are_unique_inside_each_tile(self):
        for t in ALL:
            ids = re.findall(r'\bid="([^"]+)"', ba.tile(t))
            self.assertEqual(len(ids), len(set(ids)), t.slug)


class ReadmeTests(unittest.TestCase):
    def test_stack_block_is_in_sync(self):
        md = ba.README.read_text(encoding="utf-8")
        found = re.search(r"<!-- stack:start -->\n\n(.*?)\n<!-- stack:end -->", md, re.S)
        if not found:
            self.skipTest("README.md does not show the Tech Stack right now")
        self.assertEqual(found.group(1), ba.stack_markdown())

    def test_local_images_exist(self):
        md = ba.README.read_text(encoding="utf-8")
        for src in re.findall(r'src="(assets/[^"]+)"', md):
            self.assertTrue((ba.ROOT / src).exists(), src)

    def test_no_daily_use_claim(self):
        md = ba.README.read_text(encoding="utf-8").lower()
        self.assertNotIn("every day", md)


class SectionTests(unittest.TestCase):
    def test_expertise_and_focus_are_valid(self):
        for svg in (ba.expertise(), ba.focus()):
            ET.fromstring(svg)
            self.assertEqual(external_refs(svg), [])

    def test_expertise_names_every_area(self):
        svg = ba.expertise()
        for hub, areas in ba.EXPERTISE:
            for name in [hub, *areas]:
                self.assertIn(ba.esc(name), svg)


class SanitizeTests(unittest.TestCase):
    def test_strips_active_content_and_external_refs(self):
        raw = (b'<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg" '
               b'xmlns:xlink="http://www.w3.org/1999/xlink" width="10" height="10" onload="x()">'
               b'<script>alert(1)</script><metadata>m</metadata>'
               b'<image xlink:href="https://example.com/a.png"/>'
               b'<path d="M0 0h10v10z" fill="url(#g)" onclick="y()"/>'
               b'<use xlink:href="https://example.com/s.svg#x"/>'
               b'<linearGradient id="g"/></svg>')
        out = fl.sanitize(raw)
        root = ET.fromstring(out)
        self.assertEqual(root.get("viewBox"), "0 0 10 10")
        for bad in ("script", "metadata", "onload", "onclick", "example.com", "<image"):
            self.assertNotIn(bad, out)
        self.assertIn('fill="url(#g)"', out)

    def test_rejects_entities(self):
        with self.assertRaises(ValueError):
            fl.sanitize(b'<!DOCTYPE svg [<!ENTITY x "y">]><svg xmlns="http://www.w3.org/2000/svg"/>')


if __name__ == "__main__":
    unittest.main()
