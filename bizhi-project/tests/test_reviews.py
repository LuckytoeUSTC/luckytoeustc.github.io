"""Behavioral regressions for scoped discussions and source-bound AI reviews."""

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from bizhiproof.cli import DEFAULT_SOURCES, build_site, initialize, make_plan, mark_published, status_report
from bizhiproof.collections import tide_view
from bizhiproof.model import ingest_document, merge_threads, new_state, public_feed, validate_state, walk_comments
from bizhiproof.policies import apply_source_policies, review_input_hash
from bizhiproof.safety import ValidationError
from bizhiproof.storage import atomic_json, load_json
from tools.prepare_ai_reviews import convert as prepare_reviews
from tools.prepare_comments import convert as prepare_comments
from tools.prepare_intake import convert as prepare_metadata


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = load_json(ROOT / "config/creator-permissions.json")
T1 = "2026-12-01T08:00:00+08:00"
T2 = "2026-12-02T09:00:00+08:00"
T3 = "2026-12-02T10:00:00+08:00"


def original(uid="27336544", platform="bilibili"):
    if platform == "bilibili":
        return {"platform": platform, "kind": "video", "source_id": "BV1Tg1SzUEvK", "url": "https://www.bilibili.com/video/BV1Tg1SzUEvK/",
                "author": {"id": uid, "name": "Creator", "url": "https://space.bilibili.com/" + uid}, "title": "Source title", "published_at": T1}
    return {"platform": platform, "kind": "answer", "source_id": "22", "url": "https://www.zhihu.com/question/11/answer/22",
            "author": {"id": "GalAster", "name": "Creator", "url": "https://www.zhihu.com/people/GalAster"}, "title": "Source question", "published_at": T1,
            "body": {"format": "html", "html": "<p>A complete original argument.</p>"}, "images": [], "status": {"body": "ready", "images": "not_applicable"},
            "reuse": {"basis": "permission", "source": "Source grant fixture"}}


def seed(record):
    state, _ = ingest_document(new_state(), {"schema_version": 1, "run": {"id": "discovery", "source_id": "bilibili:following" if record["platform"] == "bilibili" else "zhihu:GalAster:answers", "started_at": T1, "finished_at": T1}, "items": [record]}, now=T1, sources=DEFAULT_SOURCES)
    return state


def comment(identity=None, uid="viewer", text="A substantive source comment.", replies=None, **extra):
    return {"id": identity, "author": {"id": uid, "name": "A reader"}, "text": text, "created_display": "2026-12-01 08:30", "replies": replies or [], **extra}


def observation(state, threads, **evidence):
    item = next(iter(state["items"].values()))
    return {"item_id": item["id"], "url": item["url"], "observed_author_id": item["author"]["id"], "observed_at": T2, "threads": threads,
            "acquisition": {"root_scan_complete": True, "replies_complete": True, **evidence}}


def apply_comments(state, observed):
    batches, report = prepare_comments([observed], state, REGISTRY, DEFAULT_SOURCES)
    for _, batch in batches:
        state, _ = ingest_document(state, batch, now=T2, sources=DEFAULT_SOURCES)
    return state, report


def draft(state):
    item = next(iter(state["items"].values()))
    return {"item_id": item["id"], "source_url": item["url"], "source_body_hash": review_input_hash(item), "summary": "The author makes a bounded claim.",
            "interpretation": "This conclusion depends on the stated assumptions.", "critique": "The provided example does not establish a general result.", "references": []}


class DiscussionPolicyTests(unittest.TestCase):
    def test_unrequested_authors_are_excluded_without_erasing_saved_evidence(self):
        record = original(uid="617908")
        record.update({"reuse": {"basis": "permission", "source": "Legacy creator grant"}, "comments": {"coverage": "partial", "threads": [comment("legacy", uid="617908")]}})
        state = seed(record)
        item = next(iter(state["items"].values()))
        self.assertEqual(item["status"]["comments"], "not_applicable")
        self.assertEqual(len(item["comments"]["threads"]), 1)
        self.assertEqual(public_feed(state, DEFAULT_SOURCES)["items"][0]["comments"]["threads"], [])
        pending = make_plan(state, DEFAULT_SOURCES, now=T2)["pending"][0]
        self.assertNotIn("comments", pending["components"])
        with self.assertRaises(ValidationError):
            prepare_comments([observation(state, [])], state, REGISTRY, DEFAULT_SOURCES)

    def test_full_discussion_keeps_non_uploader_threads_dates_and_image_only_replies(self):
        state = seed(original())
        picture = comment("image", uid="second", text="", images=[{"url": "https://i0.hdslb.com/example.png", "alt": "An attached diagram"}])
        thread = comment("root", replies=[picture])
        state, report = apply_comments(state, observation(state, [thread], total_count=2, root_count=1))
        item = next(iter(state["items"].values()))
        self.assertEqual(item["status"]["comments"], "ready")
        self.assertEqual(item["comments"]["threads"][0]["created_display"], "2026-12-01 08:30")
        self.assertIsNone(item["comments"]["threads"][0]["created_at"])
        self.assertEqual(item["comments"]["threads"][0]["replies"][0]["parent_id"], "root")
        self.assertTrue(public_feed(state, DEFAULT_SOURCES)["items"][0]["comments"]["threads"][0]["replies"][0]["images"])
        self.assertTrue(report["tide_unchanged"])

    def test_partial_source_counts_or_missing_dates_never_become_full(self):
        for threads, evidence in [([comment("root")], {"total_count": 2}), ([comment("root", created_display="")], {"total_count": 1}), ([comment("root")], {"replies_complete": False})]:
            state = seed(original())
            state, report = apply_comments(state, observation(state, threads, **evidence))
            self.assertEqual(next(iter(state["items"].values()))["status"]["comments"], "partial")
            self.assertEqual(report["items"][0]["coverage"], "partial")

    def test_omitted_media_preserves_reason_and_prevents_full_coverage(self):
        state = seed(original())
        omitted = [{"kind": "image", "reason": "An attached diagram did not load."}]
        state, report = apply_comments(state, observation(state, [comment("root")], total_count=1, omitted_media=omitted))
        item = next(iter(state["items"].values()))
        self.assertEqual(item["comments"]["coverage"], "partial")
        self.assertEqual(item["comments"]["acquisition"]["omitted_media"], omitted)
        self.assertIn("An attached diagram did not load.", item["attempts"]["comments"][-1]["error"])

    def test_feed_refresh_includes_recent_complete_requested_discussions_without_downgrade(self):
        state = seed(original())
        state, _ = apply_comments(state, observation(state, [comment("root")], total_count=1))
        before = deepcopy(state)
        plan = make_plan(state, DEFAULT_SOURCES, now=T3)
        item = next(iter(state["items"].values()))
        self.assertEqual([entry["id"] for entry in plan["discussion_refresh"]], [item["id"]])
        self.assertEqual(plan["discussion_refresh"][0]["workflow"], "feed")
        self.assertEqual(plan["discussion_refresh"][0]["current_status"], "ready")
        self.assertTrue(all("comments" not in entry["components"] for entry in plan["pending"]))
        self.assertEqual(state, before)
        older = original()
        older["published_at"] = "2026-11-01T08:00:00+08:00"
        self.assertEqual(make_plan(seed(older), DEFAULT_SOURCES, now=T3)["discussion_refresh"], [])
        self.assertEqual(make_plan(seed(original(uid="617908")), DEFAULT_SOURCES, now=T3)["discussion_refresh"], [])

    def test_selected_preview_is_mandatory_and_off_topic_expansion_is_filtered(self):
        state = seed(original(uid="180947374"))
        root = comment("r", replies=[
            comment("up", uid="180947374", text="A detailed clarification."),
            comment("preview", is_default_preview=True, selection={"include": False, "reason": "Brief acknowledgement, but originally visible."}),
            comment("noise", selection={"include": False, "reason": "Unrelated expanded reply."}),
            comment("context", selection={"include": False, "reason": "Parent retained as context."}, replies=[comment("useful", selection={"include": True, "reason": "Explains the argument."})]),
        ], selection={"include": True, "reason": "Substantive creator explanation."})
        unrelated = comment("other")
        state, _ = apply_comments(state, observation(state, [root, unrelated], replies_complete=False, creator_scan_complete=True, default_preview_complete=True))
        exported = public_feed(state, DEFAULT_SOURCES)["items"][0]["comments"]
        self.assertEqual(exported["coverage"], "complete")
        self.assertEqual([n["id"] for n in exported["threads"]], ["r"])
        self.assertEqual({n["id"] for n in walk_comments(exported["threads"])}, {"r", "up", "preview", "context", "useful"})
        stored = next(iter(state["items"].values()))["comments"]["threads"]
        self.assertIn("noise", {n["id"] for n in walk_comments(stored)})

    def test_root_scan_does_not_imply_all_hidden_uploader_participation_checked(self):
        state = seed(original(uid="180947374"))
        root = comment("r", uid="180947374", selection={"include": True, "reason": "Substantive root."})
        state, report = apply_comments(state, observation(state, [root], replies_complete=False, default_preview_complete=True))
        self.assertEqual(report["items"][0]["coverage"], "partial")
        self.assertEqual(len(public_feed(state, DEFAULT_SOURCES)["items"][0]["comments"]["threads"]), 1)

    def test_derived_ids_survive_relative_time_and_name_changes(self):
        state = seed(original())
        observed = observation(state, [comment(created_display="1 hour ago")], total_count=1)
        state, _ = apply_comments(state, observed)
        first = next(iter(state["items"].values()))["comments"]["threads"][0]["id"]
        observed["observed_at"] = T3
        observed["threads"][0]["created_display"] = "2 hours ago"
        observed["threads"][0]["author"]["name"] = "A renamed reader"
        observed["acquisition"]["root_scan_complete"] = False
        state, _ = apply_comments(state, observed)
        threads = next(iter(state["items"].values()))["comments"]["threads"]
        self.assertEqual(len(threads), 1)
        self.assertEqual(threads[0]["id"], first)
        self.assertEqual(threads[0]["author"]["name"], "A renamed reader")

    def test_complete_snapshot_archives_removed_comments_while_partial_merges_preserve_them(self):
        state = seed(original())
        state, _ = apply_comments(state, observation(state, [comment("old"), comment("retained")], total_count=2))
        partial = observation(state, [comment("retained")], root_scan_complete=False)
        partial["observed_at"] = T3
        state, _ = apply_comments(state, partial)
        self.assertEqual(len(next(iter(state["items"].values()))["comments"]["threads"]), 2)
        complete = observation(state, [comment("retained")], total_count=1)
        complete["observed_at"] = T3
        state, _ = apply_comments(state, complete)
        comments = next(iter(state["items"].values()))["comments"]
        self.assertEqual([n["id"] for n in comments["threads"]], ["retained"])
        self.assertTrue(comments["archive"])
        self.assertNotIn("archive", public_feed(state, DEFAULT_SOURCES)["items"][0]["comments"])

    def test_reparenting_one_stable_comment_does_not_duplicate_it(self):
        one = comment("one", replies=[comment("reply")])
        two = comment("two")
        merged = merge_threads([one, two], [comment("two", replies=[comment("reply", text="Corrected relationship")])])
        self.assertEqual(len([n for n in walk_comments(merged) if n["id"] == "reply"]), 1)
        self.assertEqual(merged[1]["replies"][0]["id"], "reply")

    def test_platform_id_upgrade_aliases_a_derived_record_without_duplicate(self):
        state = seed(original())
        observed = observation(state, [comment()], root_scan_complete=False)
        state, _ = apply_comments(state, observed)
        observed["observed_at"] = T3
        observed["threads"][0]["platform_comment_id"] = "123456789"
        state, _ = apply_comments(state, observed)
        nodes = list(walk_comments(next(iter(state["items"].values()))["comments"]["threads"]))
        self.assertEqual(len(nodes), 1)
        self.assertEqual(nodes[0]["id"], "123456789")
        self.assertTrue(nodes[0]["aliases"][0].startswith("dom-sha256:"))

    def test_complete_selected_refresh_preserves_initial_preview_evidence(self):
        state = seed(original(uid="180947374"))
        root = comment("r", uid="180947374", replies=[comment("preview", is_default_preview=True, selection={"include": False, "reason": "Brief initial preview."})], selection={"include": True, "reason": "Substantive root."})
        observed = observation(state, [root], creator_scan_complete=True, default_preview_complete=True)
        state, _ = apply_comments(state, observed)
        observed["observed_at"] = T3
        observed["threads"][0]["replies"][0]["is_default_preview"] = False
        state, _ = apply_comments(state, observed)
        exported = public_feed(state, DEFAULT_SOURCES)["items"][0]["comments"]["threads"]
        self.assertEqual(exported[0]["replies"][0]["id"], "preview")

    def test_metadata_for_one_source_does_not_create_runs_for_unvisited_sources(self):
        batches, _ = prepare_metadata({"observed_at": T2, "bilibili": []})
        self.assertEqual([key for key, _ in batches], ["bilibili"])
        state, _ = ingest_document(new_state(), batches[0][1], now=T2, sources=DEFAULT_SOURCES)
        self.assertIn("zhihu:GalAster:answers", tide_view(state, DEFAULT_SOURCES)["missing_source_ids"])
        batches, _ = prepare_metadata({"observed_at": T2, "galaster": [], "bilibili": []})
        self.assertEqual(len(batches), 2)


    def test_mixed_discussion_observations_retain_each_item_clock(self):
        state = seed(original())
        second = original()
        second.update({"source_id": "BV1Bg1DzqET4", "url": "https://www.bilibili.com/video/BV1Bg1DzqET4/"})
        state, _ = ingest_document(state, {"run": {"id": "second-item", "finished_at": T1}, "items": [second]}, now=T1, sources=DEFAULT_SOURCES)
        state, _ = apply_comments(state, observation(state, [comment("900", text="A current comment.")]))
        older = observation(state, [comment("900", text="An outdated comment.")])
        older["observed_at"] = T1
        newer = {**older, "item_id": "bilibili:video:BV1Bg1DzqET4", "url": second["url"], "observed_at": T3, "threads": [comment("901")]}
        batches, _ = prepare_comments([older, newer], state, REGISTRY, DEFAULT_SOURCES)
        self.assertEqual([entry["observed_at"] for entry in batches[0][1]["items"]], [T1, T3])
        updated, _ = ingest_document(state, batches[0][1], now=T3, sources=DEFAULT_SOURCES)
        first = updated["items"]["bilibili:video:BV1Tg1SzUEvK"]
        self.assertEqual(first["comments"]["threads"][0]["text"], "A current comment.")
        self.assertEqual(first["last_checked_at"], T2)
        self.assertEqual(first["comments"]["acquisition"]["observed_at"], T2)
        self.assertEqual(updated["items"][newer["item_id"]]["last_checked_at"], T3)


class AIReviewTests(unittest.TestCase):
    def reviewed(self):
        state = seed(original(platform="zhihu"))
        batches, report = prepare_reviews([draft(state)], state, REGISTRY, DEFAULT_SOURCES, generated_at=T2)
        before = deepcopy(state)
        for _, batch in batches:
            state, _ = ingest_document(state, batch, now=T2, sources=DEFAULT_SOURCES)
        return before, state, report

    def test_review_supplements_never_claim_source_retrieval_or_advance_tide(self):
        before, state, report = self.reviewed()
        item = next(iter(state["items"].values()))
        self.assertEqual(item["ai_review"]["status"], "ready")
        self.assertEqual(item["last_checked_at"], T1)
        self.assertEqual(tide_view(state, DEFAULT_SOURCES), tide_view(before, DEFAULT_SOURCES))
        source = next(s for s in status_report(state, DEFAULT_SOURCES)["sources"] if s["id"] == "zhihu:GalAster:answers")
        self.assertEqual(source["last_run_at"], T1)
        self.assertEqual(state["runs"][-1]["activity"], "ai_review")
        self.assertTrue(report["tide_unchanged"])

    def test_changed_ai_review_is_publishable_without_receipt_timestamp_churn(self):
        _, state, _ = self.reviewed()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            initialize(root)
            atomic_json(root / "data/state.json", state)
            build_site(root)
            feed_path = root / "dist/data/feed.json"
            first_receipt = mark_published(root, feed_path, "https://example.org/bizhi/")
            state = load_json(root / "data/state.json")
            changed = draft(state)
            changed["critique"] = "A revised analysis tied to the same original."
            batches, _ = prepare_reviews([changed], state, REGISTRY, DEFAULT_SOURCES, generated_at=T3)
            updated, _ = ingest_document(state, batches[0][1], now=T3, sources=DEFAULT_SOURCES)
            atomic_json(root / "data/state.json", updated)
            build_site(root)
            published_bytes = feed_path.read_bytes()
            receipt = mark_published(root, feed_path, "https://example.org/bizhi/")
            self.assertTrue(receipt["recorded"])
            self.assertNotEqual(receipt["id"], first_receipt["id"])
            build_site(root)
            self.assertEqual(feed_path.read_bytes(), published_bytes)
            self.assertEqual(load_json(root / "data/state.json")["updated_at"], T3)
            self.assertEqual(updated["items"]["zhihu:answer:22"]["last_checked_at"], T1)

    def test_build_requires_review_only_when_the_requested_original_is_ready(self):
        state = seed(original(platform="zhihu"))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            initialize(root)
            for status in ("pending", "stale", "blocked"):
                pending = deepcopy(state)
                pending["items"]["zhihu:answer:22"]["ai_review"] = {"status": status}
                atomic_json(root / "data/state.json", pending)
                with self.subTest(status=status), self.assertRaisesRegex(ValidationError, "zhihu:answer:22.*prepare_ai_reviews"):
                    build_site(root)
            incomplete = original(platform="zhihu")
            incomplete["status"]["body"] = "partial"
            atomic_json(root / "data/state.json", seed(incomplete))
            self.assertFalse(build_site(root)["publication_recorded"])
            _, ready, _ = self.reviewed()
            atomic_json(root / "data/state.json", ready)
            self.assertEqual(build_site(root)["items"], 1)

    def test_drafts_require_the_exact_original_revision_and_complete_original(self):
        state = seed(original(platform="zhihu"))
        for change in ({"source_body_hash": None}, {"source_body_hash": "0" * 64}, {"critique": ""}):
            raw = {**draft(state), **change}
            with self.subTest(change=change), self.assertRaises(ValidationError):
                prepare_reviews([raw], state, REGISTRY, DEFAULT_SOURCES, generated_at=T2)

    def test_body_edit_invalidates_review_and_creates_review_work(self):
        _, state, _ = self.reviewed()
        changed = original(platform="zhihu")
        changed["body"]["html"] = "<p>The author changed the argument.</p>"
        changed["edited_at"] = T3
        state, _ = ingest_document(state, {"run": {"id": "source-edit", "finished_at": T3}, "items": [changed]}, now=T3, sources=DEFAULT_SOURCES)
        item = next(iter(state["items"].values()))
        self.assertEqual(item["ai_review"]["status"], "stale")
        self.assertNotIn("ai_review", public_feed(state, DEFAULT_SOURCES)["items"][0])
        pending = make_plan(state, DEFAULT_SOURCES, now=T3)["pending"][0]
        self.assertIn("ai_review", pending["components"])
        self.assertEqual(pending["source_body_hash"], review_input_hash(item))

    def test_stale_images_block_review_and_explicit_full_removal_can_recover(self):
        record = original(platform="zhihu")
        record["images"] = [{"url": "https://pic1.zhimg.com/test.png"}]
        record["status"]["images"] = "ready"
        state = seed(record)
        item = next(iter(state["items"].values()))
        item["stale_components"] = ["images"]
        item["status"]["images"] = "partial"
        with self.assertRaises(ValidationError):
            prepare_reviews([draft(state)], state, REGISTRY, DEFAULT_SOURCES, generated_at=T2)
        patch = original(platform="zhihu")
        patch["images_mode"] = "replace"
        state, _ = ingest_document(state, {"run": {"finished_at": T2}, "items": [patch]}, now=T2, sources=DEFAULT_SOURCES)
        self.assertEqual(next(iter(state["items"].values()))["images"], [])
        prepare_reviews([draft(state)], state, REGISTRY, DEFAULT_SOURCES, generated_at=T3)

    def test_policy_generation_change_blocks_an_old_publication_receipt(self):
        _, state, _ = self.reviewed()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            initialize(root)
            atomic_json(root / "data/state.json", state)
            atomic_json(root / "old-feed.json", public_feed(state, DEFAULT_SOURCES))
            sources = deepcopy(DEFAULT_SOURCES)
            next(s for s in sources if s["id"] == "zhihu:GalAster:answers")["ai_review_policy"]["generation_version"] = "ai-review-v2"
            atomic_json(root / "config/sources.json", {"schema_version": 1, "sources": sources})
            with self.assertRaises(ValidationError):
                mark_published(root, root / "old-feed.json", "https://example.org/bizhi/")


if __name__ == "__main__":
    unittest.main()
