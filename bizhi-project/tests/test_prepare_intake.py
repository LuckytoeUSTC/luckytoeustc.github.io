"""Protect separate repost identities during browser metadata normalization."""

import unittest

from bizhiproof.model import ingest_document, new_state
from bizhiproof.collections import tide_view
from bizhiproof.cli import DEFAULT_SOURCES
from tools.prepare_intake import convert


class RepostIntakeTests(unittest.TestCase):
    def test_explicit_failed_or_blocked_checks_cannot_become_valid_empty_discoveries(self):
        for status in ("failed", "blocked", "partial", "complete"):
            with self.subTest(status=status):
                document = {"observed_at": "2026-12-02T12:00:00+08:00", "bilibili": [],
                            "source_coverage": {"bilibili": {"status": status, "reached_boundary": status == "complete", "notes": "Observed result."}}}
                batches, _ = convert(document)
                self.assertEqual(len(batches), 1)
                batch = batches[0][1]
                self.assertEqual(batch["run"]["status"], status)
                self.assertEqual(batch["items"], [])
                state, _ = ingest_document(new_state(), batch)
                if status in {"failed", "blocked"}:
                    self.assertEqual(tide_view(state, DEFAULT_SOURCES)["status"], status)
        for coverage in ({"status": "unknown"}, {"status": "complete"}, {"status": "blocked", "reached_boundary": True}):
            with self.subTest(coverage=coverage), self.assertRaises(ValueError):
                convert({"observed_at": "2026-12-02T12:00:00+08:00", "bilibili": [], "source_coverage": {"bilibili": coverage}})

    def test_zhihu_comments_are_out_of_scope_without_claiming_they_were_checked(self):
        document = {
            "observed_at": "2026-11-30T20:00:00+08:00",
            "galaster": [{"url": "https://www.zhihu.com/question/11/answer/21", "title": "First question", "published_at": "2026-11-30T10:00:00+08:00"}],
            "heluowu_answers": [{"url": "https://www.zhihu.com/question/12/answer/22", "title": "Second question", "published_at": "2026-11-30T11:00:00+08:00"}],
            "heluowu_posts": [{"url": "https://zhuanlan.zhihu.com/p/23", "title": "An article", "published_at": "2026-11-30T12:00:00+08:00"}],
        }
        batches, _ = convert(document)
        state = new_state()
        for key, batch in batches:
            if key == "bilibili":
                continue
            original = dict(batch["items"][0])
            original.pop("status")
            state, _ = ingest_document(state, {"items": [original]})
            self.assertEqual(next(item for item in state["items"].values() if item["source_id"] == original["source_id"])["status"]["comments"], "missing")
            self.assertEqual(batch["items"][0]["status"]["comments"], "not_applicable")
            state, counts = ingest_document(state, batch)
            self.assertEqual(counts["new"], 0)
        self.assertEqual(len(state["items"]), 3)
        for item in state["items"].values():
            self.assertEqual(item["status"]["comments"], "not_applicable")
            self.assertEqual(item["comments"]["coverage"], "not_checked")
            self.assertEqual(item["comments"]["threads"], [])

    def test_reposted_video_needs_its_own_permalink_and_cannot_replace_the_original(self):
        video_url = "https://www.bilibili.com/video/BV1Tg1SzUEvK/"
        document = {
            "observed_at": "2026-11-30T20:00:00+08:00",
            "authors": {
                "Original UP": {"id": "123", "url": "https://space.bilibili.com/123"},
                "Sharing UP": {"id": "456", "url": "https://space.bilibili.com/456"},
            },
            "bilibili": [
                {"author": "Original UP", "title": "The original video", "url": video_url, "repost": False},
                {"author": "Sharing UP", "title": "The original video", "url": video_url, "repost": True},
                {"author": "Sharing UP", "title": "Missing event link", "url": video_url, "repost": True},
            ],
            "permalinks": {"1": {"url": "https://t.bilibili.com/900"}},
            "source_coverage": {"bilibili": {"reached_boundary": True}},
        }
        batches, unresolved = convert(document)
        batch = dict(batches)["bilibili"]
        self.assertEqual(len(batch["items"]), 2)
        self.assertEqual(batch["items"][1]["kind"], "repost")
        self.assertEqual(batch["items"][1]["source_id"], "900")
        self.assertEqual(batch["items"][1]["url"], "https://t.bilibili.com/900")
        self.assertEqual(batch["items"][1]["video"]["bvid"], "BV1Tg1SzUEvK")
        self.assertEqual(unresolved, [{"source": "bilibili:following", "index": 2, "reason": "repost_permalink_missing"}])
        self.assertEqual(batch["run"]["status"], "partial")
        state, counts = ingest_document(new_state(), batch)
        self.assertEqual(counts["new"], 2)
        self.assertEqual(set(state["items"]), {"bilibili:video:BV1Tg1SzUEvK", "bilibili:dynamic:900"})
        self.assertEqual(state["items"]["bilibili:video:BV1Tg1SzUEvK"]["author"]["id"], "123")
        self.assertEqual(state["items"]["bilibili:dynamic:900"]["author"]["id"], "456")


if __name__ == "__main__":
    unittest.main()

