"""Collection-level Tide membership must survive replays and publication."""

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from bizhiproof.cli import DEFAULT_SOURCES, build_site, initialize, mark_published
from bizhiproof.model import ingest_document, new_state, public_feed, validate_feed
from bizhiproof.storage import atomic_json, load_json
from tools.prepare_intake import convert


T0 = "2026-11-30T10:00:00+08:00"
T1 = "2026-11-30T12:00:00+08:00"
T2 = "2026-11-30T13:00:00+08:00"
T3 = "2026-11-30T14:00:00+08:00"


def answer(identity, author="GalAster"):
    return {
        "platform": "zhihu", "kind": "answer", "source_id": identity,
        "url": f"https://www.zhihu.com/question/11/answer/{identity}",
        "author": {"id": author, "name": "\u9171\u7d2b\u541b" if author == "GalAster" else "Another Author", "url": f"https://www.zhihu.com/people/{author}"},
        "title": "Question " + identity, "published_at": "2026-11-29T10:00:00+08:00",
    }


def video(bvid):
    return {
        "platform": "bilibili", "kind": "video", "source_id": bvid,
        "url": "https://www.bilibili.com/video/" + bvid + "/",
        "author": {"id": "123", "name": "Example UP", "url": "https://space.bilibili.com/123"},
        "title": "Video " + bvid, "published_at": "2026-11-29T10:00:00+08:00",
    }


def ingest(state, identifier, source_id, items, time, *, purpose=None, collection_id=None, status="partial"):
    run = {"id": identifier, "source_id": source_id, "started_at": time, "finished_at": time, "status": status}
    if purpose is not None:
        run["purpose"] = purpose
    if collection_id is not None:
        run["collection_id"] = collection_id
    return ingest_document(state, {"schema_version": 1, "run": run, "items": items}, now=time)[0]


class TideTests(unittest.TestCase):
    def test_legacy_inference_uses_first_seen_not_overwritten_counts_or_delivery(self):
        state = ingest(new_state(), "legacy-fixture", "legacy:sample", [answer("20")], T0)
        state = ingest(state, "metadata-bili", "bilibili:following", [video("BV1Tg1SzUEvK")], T1)
        state = ingest(state, "metadata-zhihu", "zhihu:GalAster:answers", [answer("20"), answer("21")], T1)
        for run in state["runs"]:
            for key in ("purpose", "collection_id", "discovered_item_ids"):
                run.pop(key)
            run["counts"]["new"] = 0
        for item in state["items"].values():
            item["change_kind"] = "unchanged"
            item["deliveries"].append({"type": "historical", "at": T2})
        before = deepcopy(state)
        feed = public_feed(state, DEFAULT_SOURCES)
        self.assertEqual(set(feed["tide"]["item_ids"]), {"bilibili:video:BV1Tg1SzUEvK", "zhihu:answer:21"})
        self.assertEqual(len(feed["items"]), 3)
        self.assertEqual(state, before)
        self.assertEqual(feed["tide"]["status"], "partial")
        self.assertEqual(next(author for author in feed["authors"] if author["id"] == "GalAster")["name"], "\u9171\u7d2b\u541b")
        validate_feed(feed)

    def test_shared_batch_unions_sources_and_keeps_new_ids_on_changed_replay(self):
        state = ingest(new_state(), "bili-1", "bilibili:following", [video("BV1Tg1SzUEvK")], T1, collection_id="round-1")
        state = ingest(state, "zhihu-1", "zhihu:GalAster:answers", [answer("21")], T1, collection_id="round-1")
        expected = set(public_feed(state, DEFAULT_SOURCES)["tide"]["item_ids"])
        changed = answer("21")
        changed["status"] = {"comments": "not_applicable"}
        state = ingest(state, "zhihu-1", "zhihu:GalAster:answers", [changed], T1, collection_id="round-1")
        self.assertEqual(set(public_feed(state, DEFAULT_SOURCES)["tide"]["item_ids"]), expected)
        self.assertEqual(len(expected), 2)
        self.assertEqual(next(run for run in state["runs"] if run["id"] == "zhihu-1")["counts"]["new"], 0)

    def test_new_round_without_discoveries_is_empty_even_when_existing_content_is_edited(self):
        state = ingest(new_state(), "round-1", "zhihu:GalAster:answers", [answer("21")], T1)
        changed = answer("21")
        changed["title"] = "Corrected question title"
        changed["edited_at"] = T2
        state = ingest(state, "round-2", "zhihu:GalAster:answers", [changed], T2)
        feed = public_feed(state, DEFAULT_SOURCES)
        self.assertEqual(feed["tide"]["item_ids"], [])
        self.assertEqual(len(feed["items"]), 1)
        self.assertEqual(feed["items"][0]["change_kind"], "edited")
        self.assertEqual(len(feed["authors"]), 1)

    def test_supplement_does_not_advance_tide_but_failed_discovery_is_an_explicit_empty_round(self):
        state = ingest(new_state(), "round-1", "zhihu:GalAster:answers", [answer("21")], T1)
        original = public_feed(state, DEFAULT_SOURCES)["tide"]
        patch = answer("21")
        patch["references"] = [{"label": "Source link", "url": "https://example.org/reference"}]
        state = ingest(state, "supplement-1", "zhihu:GalAster:answers", [patch], T2, purpose="supplement")
        self.assertEqual(public_feed(state, DEFAULT_SOURCES)["tide"], original)
        state = ingest(state, "failed-check", "zhihu:GalAster:answers", [], T3, status="failed")
        tide = public_feed(state, DEFAULT_SOURCES)["tide"]
        self.assertEqual(tide["item_ids"], [])
        self.assertEqual(tide["status"], "failed")
        self.assertFalse(tide["coverage_complete"])

    def test_retried_collection_keeps_first_discoveries_and_is_not_reordered_by_later_retry(self):
        state = ingest(new_state(), "old-round", "zhihu:GalAster:answers", [answer("21")], T1, collection_id="old-round")
        state = ingest(state, "new-round", "zhihu:GalAster:answers", [], T2, collection_id="new-round")
        state = ingest(state, "old-round", "zhihu:GalAster:answers", [answer("21"), answer("22")], T3, collection_id="old-round")
        feed = public_feed(state, DEFAULT_SOURCES)
        self.assertEqual(feed["tide"]["collection_id"], "new-round")
        self.assertEqual(feed["tide"]["item_ids"], [])
        old_run = next(run for run in state["runs"] if run["id"] == "old-round")
        self.assertEqual(set(old_run["discovered_item_ids"]), {"zhihu:answer:21", "zhihu:answer:22"})

    def test_build_and_publication_receipt_leave_tide_membership_unchanged(self):
        state = ingest(new_state(), "round-1", "zhihu:GalAster:answers", [answer("21")], T1)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            initialize(root)
            atomic_json(root / "data/state.json", state)
            expected = public_feed(state, DEFAULT_SOURCES)["tide"]
            build_site(root)
            self.assertEqual(load_json(root / "dist/data/feed.json")["tide"], expected)
            mark_published(root, root / "dist/data/feed.json", "https://example.org/bizhi/")
            build_site(root)
            self.assertEqual(load_json(root / "dist/data/feed.json")["tide"], expected)

    def test_normalizer_shares_collection_identity_and_maps_supplement_purpose(self):
        sources = {"bilibili": [], "galaster": [], "heluowu_answers": [], "heluowu_posts": []}
        batches, _ = convert({"observed_at": T1, "purpose": "supplement", **sources})
        self.assertEqual(len({batch["run"]["collection_id"] for _, batch in batches}), 1)
        self.assertEqual({batch["run"]["purpose"] for _, batch in batches}, {"supplement"})
        self.assertEqual(batches[0][1]["run"]["collection_id"], "collection-20261130T040000Z")
        discovery_batches, _ = convert({"observed_at": T1, **sources})
        self.assertNotEqual(batches[0][1]["run"]["id"], discovery_batches[0][1]["run"]["id"])


if __name__ == "__main__":
    unittest.main()

