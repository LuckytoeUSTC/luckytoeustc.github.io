"""Publication receipts and selected work must preserve the archive contract."""

from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest

from bizhiproof.cli import DEFAULT_SOURCES, build_site, initialize, main, make_plan, mark_published
from bizhiproof.model import ingest_document, new_state, public_feed, validate_feed
from bizhiproof.safety import ValidationError
from bizhiproof.storage import atomic_json, load_json


T1 = "2026-12-01T08:00:00+08:00"
T2 = "2026-12-02T09:00:00+08:00"
T3 = "2026-12-02T10:00:00+08:00"


def original(identity="100", *, ready=True):
    record = {
        "platform": "bilibili", "kind": "text_post", "source_id": identity,
        "url": "https://t.bilibili.com/" + identity,
        "author": {"id": "617908", "name": "A creator", "url": "https://space.bilibili.com/617908"},
        "title": "Original " + identity, "published_at": T1,
        "status": {"body": "ready" if ready else "missing", "images": "not_applicable"},
    }
    if ready:
        record.update({"body": {"text": "The original content."}, "reuse": {"basis": "permission", "source": "Fixture permission"}})
    return record


def ingest(state, records, identity, at, purpose="discovery"):
    return ingest_document(state, {"schema_version": 1, "run": {
        "id": identity, "collection_id": identity, "source_id": "bilibili:following",
        "purpose": purpose, "status": "partial", "started_at": at, "finished_at": at,
    }, "items": records}, now=at, sources=DEFAULT_SOURCES)[0]


class WorkflowTests(unittest.TestCase):
    def test_receipts_keep_public_bytes_stable_including_an_old_receipt_time_baseline(self):
        state = ingest(new_state(), [original()], "first", T1)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            initialize(root)
            atomic_json(root / "data/state.json", state)
            build_site(root)
            feed_path = root / "dist/data/feed.json"
            original_bytes = feed_path.read_bytes()
            old_feed = load_json(feed_path)
            old_feed_path = root / "old-feed.json"
            atomic_json(old_feed_path, old_feed)
            self.assertTrue(mark_published(root, feed_path, "https://example.org/bizhi/")["recorded"])
            recorded = load_json(root / "data/state.json")
            self.assertEqual(recorded["updated_at"], T1)
            build_site(root)
            self.assertEqual(feed_path.read_bytes(), original_bytes)
            self.assertFalse(mark_published(root, feed_path, "https://example.org/bizhi/")["recorded"])
            self.assertEqual(len(load_json(root / "data/state.json")["publications"]), 1)

            recorded["updated_at"] = T2
            atomic_json(root / "data/state.json", recorded)
            self.assertFalse(mark_published(root, old_feed_path, "https://example.org/bizhi/")["recorded"])
            build_site(root)
            baseline = feed_path.read_bytes()
            self.assertTrue(mark_published(root, feed_path, "https://example.org/bizhi/")["recorded"])
            build_site(root)
            self.assertEqual(feed_path.read_bytes(), baseline)
            final = load_json(root / "data/state.json")
            self.assertEqual(final["updated_at"], T2)
            self.assertEqual(len(final["publications"]), 2)
            self.assertEqual(len(final["items"]["bilibili:dynamic:100"]["deliveries"]), 2)

    def test_acknowledgement_checks_the_complete_public_projection(self):
        state = ingest(new_state(), [original("100"), original("200")], "first", T1)
        state = ingest(state, [], "empty-round", T2)
        feed = public_feed(state, DEFAULT_SOURCES)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            initialize(root)
            atomic_json(root / "data/state.json", state)
            original_state = (root / "data/state.json").read_bytes()
            for field in ("items", "runs", "sources", "tide", "authors", "unexpected"):
                with self.subTest(field=field):
                    changed = deepcopy(feed)
                    if field == "tide":
                        changed[field]["collection_id"] = "wrong-round"
                    elif field == "unexpected":
                        changed[field] = "Unrecognized public data"
                    else:
                        changed[field] = changed[field][:-1]
                    validate_feed(changed)
                    path = root / "wrong-feed.json"
                    atomic_json(path, changed)
                    with self.assertRaisesRegex(ValidationError, "does not match current state"):
                        mark_published(root, path, "https://example.org/bizhi/")
                    self.assertEqual((root / "data/state.json").read_bytes(), original_state)

    def test_real_content_and_a_successful_empty_discovery_still_get_new_receipts(self):
        state = ingest(new_state(), [original()], "first", T1)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            initialize(root)
            atomic_json(root / "data/state.json", state)
            identities = []
            for change in ("first", "body", "empty-discovery"):
                if change != "first":
                    state = load_json(root / "data/state.json")
                    records = []
                    if change == "body":
                        record = original()
                        record["body"] = {"text": "A newly observed revision."}
                        records = [record]
                    state = ingest(state, records, change, T2 if change == "body" else T3,
                                   purpose="supplement" if change == "body" else "discovery")
                    atomic_json(root / "data/state.json", state)
                build_site(root)
                result = mark_published(root, root / "dist/data/feed.json", "https://example.org/bizhi/")
                self.assertTrue(result["recorded"], change)
                identities.append(result["id"])
            self.assertEqual(len(set(identities)), 3)
            self.assertEqual(load_json(root / "dist/data/feed.json")["tide"]["item_ids"], [])

    def test_seek_without_ids_only_returns_saved_gaps_and_feed_remains_full_scope(self):
        state = ingest(new_state(), [original("100"), original("200", ready=False)], "first", T1)
        before = deepcopy(state)
        seek = make_plan(state, DEFAULT_SOURCES, mode="seek", now=T2)
        self.assertEqual([entry["id"] for entry in seek["targets"]], ["bilibili:dynamic:200"])
        self.assertEqual(seek["sources"], [])
        self.assertEqual(seek["discussion_refresh"], [])
        self.assertNotIn("known_item_ids", seek)
        self.assertNotIn("prior_deliveries", seek["targets"][0])
        feed = make_plan(state, DEFAULT_SOURCES, now=T2)
        self.assertEqual(feed["workflow"], "feed")
        self.assertEqual(len(feed["sources"]), len(DEFAULT_SOURCES))
        self.assertEqual(set(feed["known_item_ids"]), set(state["items"]))
        self.assertEqual(state, before)

    def test_cli_seek_can_target_ready_items_and_unknown_ids_never_expand_scope(self):
        state = ingest(new_state(), [original("100"), original("200", ready=False)], "first", T1)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            initialize(root)
            atomic_json(root / "data/state.json", state)
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["--root", str(root), "plan", "--mode", "seek", "--json", "--item-id", "bilibili:dynamic:100"])
            self.assertEqual(code, 0)
            selected = json.loads(output.getvalue())
            self.assertEqual(selected["pending"], [])
            self.assertEqual(selected["selected_item_ids"], ["bilibili:dynamic:100"])
            target = selected["targets"][0]
            self.assertEqual(target["url"], "https://t.bilibili.com/100")
            self.assertEqual(target["components"], [])
            self.assertEqual(target["status"]["body"], "ready")
            self.assertNotIn("prior_deliveries", target)
            self.assertNotIn("known_item_ids", selected)
            self.assertEqual(selected["sources"], [])
            with self.assertRaisesRegex(ValidationError, "Unknown item IDs"):
                make_plan(state, DEFAULT_SOURCES, mode="seek", item_ids=["bilibili:dynamic:missing"])
            with self.assertRaisesRegex(ValidationError, "requires plan --mode seek"):
                make_plan(state, DEFAULT_SOURCES, item_ids=["bilibili:dynamic:100"])

    def test_each_patch_uses_its_observation_time_with_a_legacy_batch_fallback(self):
        state = ingest(new_state(), [original("100"), original("200")], "first", T2)
        older = original("100")
        older.update({"title": "An outdated title", "observed_at": T1})
        current = original("200")
        current["title"] = "A current title"
        updated = ingest(state, [older, current], "mixed", T3, purpose="supplement")
        self.assertEqual(updated["items"]["bilibili:dynamic:100"]["title"], "Original 100")
        self.assertEqual(updated["items"]["bilibili:dynamic:100"]["last_checked_at"], T2)
        self.assertEqual(updated["items"]["bilibili:dynamic:200"]["title"], "A current title")
        self.assertEqual(updated["items"]["bilibili:dynamic:200"]["last_checked_at"], T3)
        self.assertNotIn("observed_at", updated["items"]["bilibili:dynamic:100"])
        older["observed_at"] = T3
        with self.assertRaisesRegex(ValidationError, "cannot follow its run"):
            ingest(state, [older], "invalid-time", T2, purpose="supplement")


if __name__ == "__main__":
    unittest.main()
