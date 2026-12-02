"""Author-specific collection policy and derived review readiness."""

from copy import deepcopy
import hashlib
import json

from .safety import ValidationError


COMMENT_SCOPES = {"full", "uploader_selected", "not_requested"}
DEFAULT_COMMENT_POLICY = {
    "version": "2026-12-02",
    "default": "not_requested",
    "authors": {
        "27336544": {"scope": "full", "permission_grant": "comments-20261202-27336544"},
        "1625306005": {"scope": "full", "permission_grant": "comments-20261202-1625306005"},
        "44549995": {"scope": "full", "permission_grant": "comments-20261202-44549995"},
        "180947374": {"scope": "uploader_selected", "permission_grant": "comments-20261202-180947374"},
        "2061331764": {"scope": "uploader_selected", "permission_grant": "comments-20261202-2061331764"},
    },
}
DEFAULT_REVIEW_POLICY = {
    "enabled": True, "author_id": "GalAster", "generation_version": "ai-review-v1",
    "permission_grant": "analysis-20261202-GalAster",
}


def source_for_item(item, sources):
    matches = []
    for source in sources:
        if not source.get("enabled", True) or source.get("platform") != item["platform"]:
            continue
        if item["platform"] == "bilibili":
            if source.get("id") == "bilibili:following":
                matches.append(source)
        else:
            suffix = "answers" if item["kind"] == "answer" else "posts"
            if source.get("url", "").rstrip("/") == item["author"].get("url", "").rstrip("/") + "/" + suffix:
                matches.append(source)
    return matches[0] if len(matches) == 1 else {}


def comment_policy(item, sources):
    source = source_for_item(item, sources)
    policy = source.get("comment_policy")
    if not isinstance(policy, dict):
        return {"scope": "not_requested"} if source.get("comment_scope") == "not_requested" else None
    rule = deepcopy(policy.get("authors", {}).get(item["author"].get("id"), {"scope": policy.get("default", "not_requested")}))
    if rule.get("scope") not in COMMENT_SCOPES:
        raise ValidationError("Invalid author comment policy")
    rule["version"] = str(policy.get("version", ""))
    return rule


def review_policy(item, sources):
    rule = source_for_item(item, sources).get("ai_review_policy", {})
    return rule if rule.get("enabled") and rule.get("author_id") == item["author"].get("id") else None


def review_input_hash(item):
    """Fingerprint the original being interpreted, excluding generated reviews."""
    value = {key: item.get(key) for key in ("title", "question", "body", "images", "references")}
    return hashlib.sha256(json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def review_original_ready(item):
    return (item["status"]["body"] == "ready"
            and not {"body", "images"}.intersection(item.get("stale_components", []))
            and (not item["images"] or item["status"]["images"] == "ready"))


def apply_item_policy(item, sources):
    rule = comment_policy(item, sources)
    if rule:
        comments = item["comments"]
        if comments.get("scope") != rule["scope"]:
            comments.setdefault("previous_scope", comments.get("scope", "uploader_threads"))
            comments.setdefault("previous_coverage", comments["coverage"])
            comments["scope"] = rule["scope"]
            if rule["scope"] != "not_requested":
                comments["coverage"] = "partial" if comments["threads"] else "not_checked"
                item["status"]["comments"] = "partial" if comments["threads"] else "missing"
        comments["policy_version"] = rule.get("version", "")
        if rule.get("permission_grant"):
            comments["reuse"] = {"basis": "permission", "source": "config/creator-permissions.json#" + rule["permission_grant"]}
        if rule["scope"] == "not_requested":
            item["status"]["comments"] = "not_applicable"
    rule = review_policy(item, sources)
    if rule:
        review = item.setdefault("ai_review", {"status": "pending"})
        review["required_generation_version"] = rule["generation_version"]
        if review.get("status") == "ready" and (
            review.get("source_body_hash") != review_input_hash(item)
            or review.get("generation_version") != rule["generation_version"]
            or not review_original_ready(item)
        ):
            review["status"] = "stale"
    return item


def apply_source_policies(state, sources):
    result = deepcopy(state)
    for item in result["items"].values():
        apply_item_policy(item, sources)
    return result


def selected_threads(threads, scope):
    """Project explicit editorial choices without losing retained context."""
    if scope == "not_requested":
        return []
    if scope != "uploader_selected":
        return deepcopy(threads)

    def node(entry, *, root=False):
        decision = entry.get("selection", {})
        if root and decision.get("include") is not True:
            return None
        replies = [result for reply in entry["replies"] if (result := node(reply)) is not None]
        keep = root or entry.get("is_default_preview", False) or (entry["author"].get("is_up", False) and decision.get("include") is not False) or decision.get("include") is True
        if not keep and not replies:
            return None
        result = deepcopy(entry)
        result["replies"] = replies
        return result

    return [result for thread in threads if (result := node(thread, root=True)) is not None]
