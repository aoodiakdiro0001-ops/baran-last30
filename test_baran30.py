#!/usr/bin/env python3
"""Offline tests for baran30 (fixtures, no network). Run: python3 -m unittest -v"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import baran30  # noqa: E402

HN_FIXTURE = {"hits": [
    {"objectID": "4001", "title": "Show HN: local OCR search",
     "created_at": "2026-12-10T00:00:00.000Z", "points": 42,
     "num_comments": 17},
    {"objectID": "4002", "title": "Old story about OCR",
     "created_at": "2020-01-01T00:00:00.000Z", "points": 900,
     "num_comments": 900},
]}
GH_FIXTURE = {"items": [
    {"full_name": "baranvilabs/ocr-tool", "html_url": "https://github.com/x/ocr-tool",
     "created_at": "2026-12-01T00:00:00.000Z", "stargazers_count": 128,
     "description": "Search text inside images, locally."},
    {"full_name": "someone/older", "html_url": "https://github.com/x/older",
     "created_at": "2019-05-01T00:00:00.000Z", "stargazers_count": 9999,
     "description": "legacy"},
]}


class ParseTests(unittest.TestCase):
    def test_hn_ranking_by_engagement(self):
        hits = baran30.hn_search("ocr", 30, payload=HN_FIXTURE)
        self.assertEqual(hits[0]["title"], "Old story about OCR")  # fixture order only
        self.assertEqual(hits[0]["score"], 1800)
        self.assertTrue(hits[0]["url"].endswith("id=4002"))

    def test_github_ranking_by_stars(self):
        repos = baran30.github_search("ocr", 30, payload=GH_FIXTURE)
        self.assertEqual(repos[0]["stars"], 9999)
        self.assertIn("locally", repos[1]["description"])

    def test_markdown_sections(self):
        data = {"hackernews": baran30.hn_search("ocr", 30, payload=HN_FIXTURE),
                "github": baran30.github_search("ocr", 30, payload=GH_FIXTURE)}
        md = baran30.to_markdown("ocr search", 30, data)
        self.assertIn("## Hacker News (2)", md)
        self.assertIn("## GitHub repositories (2)", md)
        self.assertIn("42 pts", md)
        self.assertIn("★ 128", md)

    def test_empty_sources(self):
        md = baran30.to_markdown("zzz", 30, {"hackernews": [], "github": []})
        self.assertIn("no stories in window", md)
        self.assertIn("no repositories created in window", md)


class CliOfflineTests(unittest.TestCase):
    def test_cli_with_fixture_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            hn = os.path.join(tmp, "hn.json")
            gh = os.path.join(tmp, "gh.json")
            out = os.path.join(tmp, "digest.md")
            json.dump(HN_FIXTURE, open(hn, "w", encoding="utf-8"))
            json.dump(GH_FIXTURE, open(gh, "w", encoding="utf-8"))
            proc = subprocess.run(
                [sys.executable, os.path.join(HERE, "baran30.py"),
                 "ocr", "search", "--hn-file", hn, "--github-file", gh,
                 "--out", out],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            text = open(out, encoding="utf-8").read()
            self.assertIn("local OCR search", text)
            self.assertIn("baranvilabs/ocr-tool", text)
            proc = subprocess.run(
                [sys.executable, os.path.join(HERE, "baran30.py"),
                 "ocr", "--hn-file", hn, "--json"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("hackernews", json.loads(proc.stdout))


if __name__ == "__main__":
    unittest.main()
