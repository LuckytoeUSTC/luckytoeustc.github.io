"""Validate authored AI reviews against current originals; no model is invoked."""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bizhiproof.collections import tide_view
from bizhiproof.model import clean_ai_review, ingest_document, stable_hash, time_value, timestamp, utc_now, validate_state
from bizhiproof.policies import apply_source_policies, review_input_hash, review_policy, source_for_item
from bizhiproof.safety import ValidationError, reject_secrets
from bizhiproof.storage import atomic_json, load_json


REGISTRY_PATH = "config/creator-permissions.json"


def prepare_patch(item, draft, rule, registry, generated_at):
    if draft.get("source_url") not in (None, item["url"]):
        raise ValidationError("Review source URL does not match the indexed original")
    grants = [grant for grant in registry.get("analysis_grants", [])
              if grant.get("id") == rule["permission_grant"] and grant.get("identity_status") == "resolved"
              and grant.get("author", {}).get("platform") == item["platform"]
              and grant.get("author", {}).get("id") == item["author"]["id"]
              and "ai_interpretation" in grant.get("scope", {}).get("actions", [])]
    if len(grants) != 1:
        raise ValidationError("Exactly one analysis permission must match the original author")
    actual_hash = review_input_hash(item)
    if draft.get("source_body_hash") != actual_hash:
        raise ValidationError("The review draft was written for a different original revision")
    review = clean_ai_review({
        "status": "ready", "source_body_hash": actual_hash,
        "generation_version": rule["generation_version"], "required_generation_version": rule["generation_version"],
        "generated_at": timestamp(draft.get("generated_at") or generated_at, nullable=False),
        "summary": draft.get("summary"), "interpretation": draft.get("interpretation"),
        "critique": draft.get("critique"), "references": draft.get("references", []),
        "reuse": {"basis": "permission", "source": REGISTRY_PATH + "#" + grants[0]["id"]},
    }, item)
    patch = {key: deepcopy(item[key]) for key in ("id", "platform", "kind", "source_id", "url", "author")}
    patch["ai_review"] = review
    return patch


def convert(drafts, state, registry, sources, *, generated_at=None, collection_id=None):
    reject_secrets(drafts)
    validate_state(state)
    if isinstance(drafts, dict):
        drafts = drafts.get("reviews", drafts.get("drafts"))
    if not isinstance(drafts, list) or not drafts:
        raise ValidationError("Input must be a nonempty array of authored review drafts")
    now = timestamp(generated_at or utc_now(), nullable=False)
    policy_state = apply_source_policies(state, sources)
    groups, seen = {}, set()
    for draft in drafts:
        identity = draft.get("item_id")
        if identity not in policy_state["items"] or identity in seen:
            raise ValidationError("Each review must match one unique indexed original")
        seen.add(identity)
        item = policy_state["items"][identity]
        rule = review_policy(item, sources)
        if not rule:
            raise ValidationError("AI review is not requested for this author")
        patch = prepare_patch(item, draft, rule, registry, now)
        groups.setdefault(source_for_item(item, sources)["id"], []).append(patch)
    collection_id = collection_id or "ai-review-" + stable_hash(drafts)[:20]
    batches, counts, dry_state = [], Counter(), deepcopy(policy_state)
    for source_id, items in sorted(groups.items()):
        document = {"schema_version": 1, "run": {
            "id": "ai-review-" + stable_hash([collection_id, source_id])[:20], "source_id": source_id,
            "activity": "ai_review", "collection_id": collection_id, "purpose": "supplement",
            "started_at": now, "finished_at": now, "status": "partial",
            "coverage": {"window_start": None, "window_end": None, "reached_boundary": False,
                "notes": "AI interpretation of stored originals only; no source observation or collection occurred."}}, "items": items}
        dry_state, changes = ingest_document(dry_state, document, now=now, sources=sources)
        counts.update(changes)
        batches.append((source_id.replace(":", "-"), document))
    validate_state(dry_state)
    if set(dry_state["items"]) != set(state["items"]) or tide_view(dry_state, sources) != tide_view(state, sources):
        raise ValidationError("AI reviews must not create originals or change Tide")
    return batches, {"collection_id": collection_id, "purpose": "supplement", "activity": "ai_review", "counts": dict(counts), "reviewed_items": sorted(seen), "tide_unchanged": True, "state_written": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--generated-at")
    parser.add_argument("--collection-id")
    args = parser.parse_args()
    try:
        batches, report = convert(load_json(args.input), load_json(args.root / "data/state.json"), load_json(args.root / REGISTRY_PATH),
                                  load_json(args.root / "config/sources.json")["sources"], generated_at=args.generated_at, collection_id=args.collection_id)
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
