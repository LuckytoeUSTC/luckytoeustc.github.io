"""Normalize observed public discussions into author-scoped supplements."""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bizhiproof.collections import tide_view
from bizhiproof.model import clean_comments, ingest_document, stable_hash, time_value, timestamp, validate_state, walk_comments
from bizhiproof.policies import apply_source_policies, comment_policy, source_for_item
from bizhiproof.safety import ValidationError, reject_secrets
from bizhiproof.storage import atomic_json, load_json


REGISTRY_PATH = "config/creator-permissions.json"


def matching_grant(item, rule, registry):
    matches = [grant for grant in registry.get("comment_grants", [])
               if grant.get("id") == rule.get("permission_grant")
               and grant.get("identity_status") == "resolved"
               and grant.get("author", {}).get("platform") == item["platform"]
               and str(grant.get("author", {}).get("id")) == item["author"]["id"]
               and grant.get("scope", {}).get("includes_all_commenters") is True
               and "copy" in grant.get("scope", {}).get("actions", [])]
    if len(matches) != 1:
        raise ValidationError("Exactly one all-comment permission grant must match the observed creator")
    return {"basis": "permission", "source": REGISTRY_PATH + "#" + matches[0]["id"]}


def normalize_nodes(item, threads):
    if not isinstance(threads, list):
        raise ValidationError("Observed threads must be an array")
    old_by_content = {}

    def signature(entry):
        return (str(entry.get("author", {}).get("id") or ""), entry.get("text", "").strip(), tuple(sorted(image["url"] for image in entry.get("images", []))))

    def old_nodes(entries, parent=None, root=None):
        for entry in entries:
            old_by_content.setdefault(signature(entry), []).append((entry, parent, root or entry["id"]))
            old_nodes(entry["replies"], entry["id"], root or entry["id"])

    old_nodes(item["comments"]["threads"])
    seen, root_matches = set(), {}

    def same_observed_time(left, right):
        if left.get("created_at") and right.get("created_at"):
            return time_value(left["created_at"]) == time_value(right["created_at"])
        pattern = r"\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}(?::\d{2})?)?"
        a, b = left.get("created_display", ""), right.get("created_display", "")
        return not (re.fullmatch(pattern, a) and re.fullmatch(pattern, b) and a != b)

    def node(raw, parent=None, root=None):
        if not isinstance(raw, dict):
            raise ValidationError("Every observed comment must be an object")
        entry = deepcopy(raw)
        author = entry.get("author", {})
        author = {"id": str(author.get("id") or ""), "name": str(author.get("name") or "")}
        author["is_up"] = bool(author["id"] and author["id"] == item["author"]["id"])
        text = entry.get("text", "")
        displayed = entry.get("created_display", "")
        if not isinstance(text, str) or (not text.strip() and not entry.get("images")) or not author["name"]:
            raise ValidationError("Every comment needs its observed text or images and user name")
        platform_id = entry.pop("platform_comment_id", None)
        identity = str(platform_id or entry.get("id") or "")
        compatible = [(old, old_parent, old_root) for old, old_parent, old_root in old_by_content.get(signature(entry), [])
                      if same_observed_time(old, entry) and ((parent is None and old_parent is None) or (parent is not None and old_root in root_matches.get(root, {root}))) ]
        if not identity:
            prior = [old for old, _, _ in compatible if old["id"].startswith("dom-sha256:")]
            if len(prior) > 1:
                raise ValidationError("Ambiguous prior derived comment identities require observed platform IDs or additional source evidence")
            identity = prior[0]["id"] if prior else "dom-sha256:" + stable_hash([item["id"], root, author["id"], entry.get("created_at"), displayed, text, entry.get("images", [])])
        if identity in seen:
            raise ValidationError("Indistinguishable duplicate comments need distinct observed platform IDs or DOM record evidence")
        seen.add(identity)
        entry.update({"id": identity, "author": author, "text": text, "created_at": entry.get("created_at"), "created_display": displayed,
                      "id_kind": "platform" if platform_id or identity.isdigit() else "derived", "parent_id": parent, "root_id": root or identity})
        if parent is None:
            root_matches[identity] = {identity} | {old_root for _, _, old_root in compatible}
        entry["replies"] = [node(reply, identity, root or identity) for reply in entry.get("replies", [])]
        legacy = [old for old, _, _ in compatible if old["id"].startswith(("comment-evidence-sha256:", "comment-context-sha256:", "dom-sha256:"))]
        if len(legacy) == 1 and legacy[0]["id"] != identity:
            entry["aliases"] = sorted(set(entry.get("aliases", []) + [legacy[0]["id"]]))
        return entry

    return [node(entry) for entry in threads]


def prepare_patch(item, observation, rule, registry):
    if observation.get("url") not in (None, item["url"]):
        raise ValidationError("Observed URL disagrees with the indexed item")
    if observation.get("observed_author_id") is not None and str(observation["observed_author_id"]) != item["author"]["id"]:
        raise ValidationError("Observed creator UID disagrees with the indexed author")
    observed_at = timestamp(observation.get("observed_at"), nullable=False)
    reuse = matching_grant(item, rule, registry)
    threads = normalize_nodes(item, observation.get("threads", []))
    acquisition = deepcopy(observation.get("acquisition", {}))
    if not isinstance(acquisition, dict):
        raise ValidationError("Comment acquisition evidence is required")
    nodes = list(walk_comments(threads))
    acquisition.update({"observed_at": observed_at, "observed_count": len(nodes)})
    missing_times = [node["id"] for node in nodes if not node.get("created_at") and not node.get("created_display")]
    decisions_pending = []
    if rule["scope"] == "uploader_selected":
        for thread in threads:
            involved = any(node["author"]["is_up"] for node in walk_comments([thread]))
            if not involved:
                if thread.get("selection", {}).get("include") is True:
                    raise ValidationError("Cannot select a thread without an observed verified uploader comment")
                thread["selection"] = {"include": False, "reason": "No verified uploader participation was observed in this thread."}
            elif "selection" not in thread:
                decisions_pending.append(thread["id"])
    complete = acquisition.get("root_scan_complete") is True
    if rule["scope"] == "uploader_selected":
        complete = complete and acquisition.get("creator_scan_complete") is True and acquisition.get("default_preview_complete") is True
    if rule["scope"] == "full":
        complete = complete and acquisition.get("replies_complete") is True
        if acquisition.get("total_count") is not None:
            complete = complete and acquisition["total_count"] == len(nodes)
        if acquisition.get("root_count") is not None:
            complete = complete and acquisition["root_count"] == len(threads)
    complete = complete and not missing_times and not decisions_pending and not acquisition.get("omitted_media")
    comments = clean_comments({
        "threads": threads, "scope": rule["scope"], "policy_version": rule.get("version", ""),
        "coverage": "complete" if complete else "partial", "acquisition": acquisition,
        "selection_version": str(observation.get("selection_version", "semantic-v1")), "reuse": reuse,
    }, item["platform"], item["author"]["id"])
    patch = {key: deepcopy(item[key]) for key in ("id", "platform", "kind", "source_id", "url", "author")}
    patch.update({"observed_at": observed_at, "comments": comments, "reuse": reuse, "attempts": {"comments": {
        "at": observed_at, "status": "ready" if complete else "partial",
        "error": "" if complete else "Comment scope remains partial: " + json.dumps({"missing_times": missing_times, "decisions_pending": decisions_pending, "traversal": acquisition}, ensure_ascii=True),
    }}})
    return patch, {"id": item["id"], "scope": rule["scope"], "coverage": comments["coverage"], "observed_comments": len(nodes), "missing_times": missing_times, "decisions_pending": decisions_pending}, observed_at


def convert(observations, state, registry, sources, *, collection_id=None):
    reject_secrets(observations)
    validate_state(state)
    if isinstance(observations, dict):
        observations = observations.get("observations")
    if not isinstance(observations, list) or not observations:
        raise ValidationError("Input must be a nonempty array of comment observations")
    policy_state = apply_source_policies(state, sources)
    groups, reports, seen, times = {}, [], set(), []
    for observation in observations:
        identity = observation.get("item_id")
        if identity is None:
            matches = [item["id"] for item in state["items"].values() if item["url"] == observation.get("url")]
            identity = matches[0] if len(matches) == 1 else None
        if identity not in policy_state["items"] or identity in seen:
            raise ValidationError("Each observation must match one unique indexed item")
        seen.add(identity)
        item = policy_state["items"][identity]
        rule = comment_policy(item, sources)
        if not rule or rule["scope"] == "not_requested":
            raise ValidationError("Comment collection is not requested for this creator")
        patch, report, observed_at = prepare_patch(item, observation, rule, registry)
        source_id = source_for_item(item, sources)["id"]
        groups.setdefault(source_id, []).append(patch)
        reports.append(report)
        times.append(observed_at)
    collection_id = collection_id or "comments-" + stable_hash(observations)[:20]
    started, finished = min(times, key=time_value), max(times, key=time_value)
    batches, dry_state, counts = [], deepcopy(policy_state), Counter()
    for source_id, items in sorted(groups.items()):
        document = {"schema_version": 1, "run": {
            "id": "comments-" + stable_hash([collection_id, source_id])[:20], "source_id": source_id,
            "collection_id": collection_id, "purpose": "supplement", "started_at": started,
            "finished_at": finished, "status": "partial", "coverage": {"window_start": None,
                "window_end": None, "reached_boundary": False, "notes": "Selected discussion supplements only; no feed-window coverage is inferred."}}, "items": items}
        dry_state, changes = ingest_document(dry_state, document, now=finished, sources=sources)
        counts.update(changes)
        batches.append((source_id.replace(":", "-"), document))
    validate_state(dry_state)
    if set(dry_state["items"]) != set(state["items"]) or tide_view(dry_state, sources) != tide_view(state, sources):
        raise ValidationError("Discussion supplements must not create entries or change Tide")
    return batches, {"collection_id": collection_id, "purpose": "supplement", "counts": dict(counts), "items": reports, "tide_unchanged": True, "state_written": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--collection-id")
    args = parser.parse_args()
    try:
        batches, report = convert(load_json(args.input), load_json(args.root / "data/state.json"),
                                  load_json(args.root / REGISTRY_PATH), load_json(args.root / "config/sources.json")["sources"], collection_id=args.collection_id)
        report["paths"] = []
        for key, batch in batches:
            path = args.output / (key + ".json")
            atomic_json(path, batch)
            report["paths"].append(str(path))
        atomic_json(args.output / "prepare-report.json", report)
        print(json.dumps(report, ensure_ascii=True))
    except (ValidationError, KeyError, TypeError) as exc:
        parser.exit(2, "error: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
