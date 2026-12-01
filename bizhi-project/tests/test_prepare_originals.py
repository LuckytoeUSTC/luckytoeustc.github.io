"""Permission matching must use the indexed account, not a copied name."""

from copy import deepcopy
import unittest

from bizhiproof.model import ingest_document, new_state
from bizhiproof.safety import ValidationError
from tools.prepare_originals import convert


class OriginalPermissionTests(unittest.TestCase):
    def test_a_familiar_name_cannot_authorize_a_different_or_pending_account(self):
        author = {"id": "GalAster", "name": "Example Creator", "url": "https://www.zhihu.com/people/GalAster"}
        item = {
            "platform": "zhihu", "kind": "answer", "source_id": "22",
            "url": "https://www.zhihu.com/question/11/answer/22", "author": author,
            "title": "Original question", "published_at": "2026-11-29T10:00:00+00:00",
        }
        state, _ = ingest_document(new_state(), {"items": [item]}, now="2026-11-30T10:00:00+00:00")
        observation = {
            "url": item["url"], "author": {"name": author["name"], "url": author["url"]},
            "title": item["title"], "published_at": item["published_at"], "edited_at": item["published_at"],
            "observed_at": "2026-11-30T11:00:00+00:00", "collapsed": False, "omitted": [],
            "body": {"format": "html", "html": "<p>Creator-owned original.</p>", "text": "Creator-owned original. Engagement UI must not enter the body."},
            "images": [], "references": [],
        }
        registry = {
            "schema_version": 1, "basis": "permission",
            "scope": {"visibility": "public", "ownership": "creator_owned", "actions": ["copy"]},
            "grants": [{"id": "creator-test", "identity_status": "resolved", "author": {"platform": "zhihu", **author}}],
        }
        sources = [{"id": "zhihu:GalAster:answers", "platform": "zhihu", "url": author["url"] + "/answers", "kinds": ["answer"]}]
        original_state = deepcopy(state)
        for scenario in ("observed_profile", "grant_account", "pending_identity", "duplicate_grant"):
            raw, grants = deepcopy(observation), deepcopy(registry)
            if scenario == "observed_profile":
                raw["author"]["url"] = "https://www.zhihu.com/people/different-account"
            elif scenario == "grant_account":
                grants["grants"][0]["author"]["id"] = "different-account"
            elif scenario == "pending_identity":
                grants["grants"][0].update({"identity_status": "pending", "author": None, "reported_name": author["name"]})
            else:
                grants["grants"].append(deepcopy(grants["grants"][0]))
            with self.subTest(scenario=scenario), self.assertRaises(ValidationError):
                convert([raw], state, grants, sources)
        batches, report = convert([observation], state, registry, sources)
        patch = batches[0][1]["items"][0]
        self.assertEqual(patch["body"]["text"], "Creator-owned original.")
        self.assertIsNone(patch["edited_at"])
        self.assertEqual(report["counts"]["edited"], 0)
        self.assertEqual(report["counts"]["new"], 0)
        self.assertTrue(report["tide_unchanged"])
        self.assertEqual(state, original_state)

    def test_bilibili_empty_descriptions_and_self_reposts_need_source_evidence(self):
        author = {"id": "123", "name": "Example UP", "url": "https://space.bilibili.com/123"}
        published = "2026-11-30T09:14:25+08:00"
        common = {"platform": "bilibili", "author": author, "title": "A source item", "published_at": published}
        dynamic = {**common, "kind": "text_post", "source_id": "100", "url": "https://t.bilibili.com/100"}
        repost = {**common, "kind": "repost", "source_id": "101", "url": "https://t.bilibili.com/101"}
        other = {**common, "kind": "text_post", "source_id": "102", "url": "https://t.bilibili.com/102", "author": {"id": "456", "name": "Another UP", "url": "https://space.bilibili.com/456"}}
        video = {**common, "kind": "video", "source_id": "BV1Tg1SzUEvK", "url": "https://www.bilibili.com/video/BV1Tg1SzUEvK/"}
        state, _ = ingest_document(new_state(), {"items": [dynamic, repost, other, video]}, now="2026-11-30T10:00:00+00:00")
        registry = {"schema_version": 1, "basis": "permission", "scope": {"visibility": "public", "ownership": "creator_owned", "actions": ["copy"]}, "grants": [{"id": "creator-test", "identity_status": "resolved", "author": {"platform": "bilibili", **author}}]}
        sources = [{"id": "bilibili:following", "platform": "bilibili", "url": "https://t.bilibili.com/?tab=all", "kinds": ["all"]}]
        observation = {"url": repost["url"], "author_name": author["name"], "author_profile_observed": author["url"], "observed_at": "2026-11-30T11:00:00+00:00", "body_complete": True, "body": {"format": "html", "html": "<p>Own introduction.</p><blockquote>Own original.</blockquote>"}, "images": [], "related_item_id": "bilibili:dynamic:100", "references": [{"label": "Own original", "url": dynamic["url"]}], "time_label": "2026-11-30 09:14"}
        batches, report = convert([observation], state, registry, sources)
        patch = batches[0][1]["items"][0]
        self.assertEqual(patch["status"]["body"], "ready")
        self.assertEqual(patch["published_at"], published)
        self.assertEqual(patch["comments"], {"threads": [], "coverage": "partial"})
        self.assertTrue(report["tide_unchanged"])
        forged = deepcopy(observation)
        forged.update({"related_item_id": "bilibili:dynamic:102", "references": [{"label": "Another author", "url": other["url"]}]})
        with self.assertRaises(ValidationError):
            convert([forged], state, registry, sources)
        observation["body_complete"] = False
        batches, _ = convert([observation], state, registry, sources)
        self.assertEqual(batches[0][1]["items"][0]["status"]["body"], "partial")
        empty_video = {"url": video["url"], "title": video["title"], "author": {**author, "url": author["url"] + "/"}, "observed_at": "2026-11-30T11:00:00+00:00", "published_display": "2026-11-30 09:14:25", "body_text": None, "images": [], "desc_container_exists": True, "desc_explicitly_empty": True, "loaded_thread_count": 1}
        with self.assertRaises(ValidationError):
            convert([empty_video], state, registry, sources)
        empty_video["ready_state"] = "complete"
        batches, report = convert([empty_video], state, registry, sources)
        patch = batches[0][1]["items"][0]
        self.assertEqual(patch["status"]["body"], "not_applicable")
        self.assertEqual(patch["published_at"], published)
        self.assertEqual(patch["comments"]["threads"], [])
        self.assertEqual(report["counts"]["new"], 0)
        collapsed_video = {**empty_video, "body_text": "The observed description.", "desc_explicitly_empty": False, "desc_control": "\u5c55\u5f00\u66f4\u591a"}
        batches, _ = convert([collapsed_video], state, registry, sources)
        self.assertEqual(batches[0][1]["items"][0]["status"]["body"], "partial")
        collapsed_video["body_complete"] = True
        batches, _ = convert([collapsed_video], state, registry, sources)
        self.assertEqual(batches[0][1]["items"][0]["status"]["body"], "ready")
        complete = {**video, "reuse": {"basis": "permission", "source": "Creator-owned fixture"}, "comments": {"coverage": "complete", "threads": [{"id": "77", "author": {"id": "123", "name": author["name"], "is_up": True}, "text": "A verified creator comment.", "created_at": None, "replies": []}]}}
        newer_state, _ = ingest_document(state, {"items": [complete]}, now="2026-11-30T12:00:00+00:00")
        observation.update({"body_complete": True, "observed_at": "2026-11-30T13:00:00+00:00"})
        batches, _ = convert([empty_video, observation], newer_state, registry, sources)
        older_patch = next(item for item in batches[0][1]["items"] if item["kind"] == "video")
        self.assertNotIn("comments", older_patch)
        self.assertNotIn("comments", older_patch["status"])
        self.assertNotIn("comments", older_patch["attempts"])


if __name__ == "__main__":
    unittest.main()
