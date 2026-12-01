"""Prepare permission-backed supplements for already indexed originals."""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime
from html import escape
import json
from pathlib import Path
import re
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bizhiproof.collections import tide_view
from bizhiproof.model import (
    clean_body, clean_images, clean_references, ingest_document, merge_item,
    stable_hash, time_value, timestamp, validate_state,
)
from bizhiproof.safety import ValidationError, reject_secrets, safe_url
from bizhiproof.storage import atomic_json, load_json


REGISTRY_PATH = "config/creator-permissions.json"


def video_description(value):
    """Keep the observed plain description and make its explicit URLs usable."""
    parts, references, cursor = [], [], 0
    for match in re.finditer(r'https://[^\s<>"\uFF09\u3002\uFF0C]+', value):
        url = safe_url(match.group())
        parts.extend((escape(value[cursor:match.start()]), '<a href="' + escape(url, quote=True) + '">' + escape(match.group()) + '</a>'))
        references.append({"label": match.group(), "url": url})
        cursor = match.end()
    parts.append(escape(value[cursor:]))
    markup = "".join("<p>" + part.replace("\n", "<br>") + "</p>" for part in "".join(parts).split("\n\n"))
    return {"format": "html", "html": markup, "text": value}, references


def normalize_observation(existing, observation, state):
    raw = deepcopy(observation)
    if existing["platform"] == "zhihu":
        return raw
    if existing["kind"] == "video":
        value = raw.get("body_text") or ""
        if not isinstance(value, str):
            raise ValidationError("A video description must be observed plain text")
        empty = (raw.get("desc_explicitly_empty") is True
                 and raw.get("desc_container_exists") is True
                 and raw.get("ready_state") == "complete")
        if not value.strip() and not empty:
            raise ValidationError("An empty video description needs explicit loaded source evidence")
        if value.strip() and raw.get("desc_explicitly_empty") is True:
            raise ValidationError("A video description cannot be both present and explicitly empty")
        if not isinstance(raw.get("published_display"), str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", raw["published_display"]):
            raise ValidationError("Video publication time must include observed seconds")
        try:
            raw["published_at"] = datetime.strptime(raw["published_display"], "%Y-%m-%d %H:%M:%S").isoformat() + "+08:00"
        except ValueError as exc:
            raise ValidationError("Invalid displayed video publication timestamp") from exc
        raw["edited_at"] = existing["edited_at"]
        raw["body"], raw["references"] = video_description(value) if value.strip() else ({"format": "html", "html": "", "text": ""}, [])
        raw["description_absent"] = empty
        raw["collapsed"] = raw.get("collapsed", False)
        visible_expand = "\u5c55\u5f00" in str(raw.get("desc_control", ""))
        if raw.get("body_complete") is True:
            raw["collapsed"] = False
        elif visible_expand:
            raw["collapsed"] = True
        raw["omitted"] = raw.get("omitted", [])
        if empty and (raw["collapsed"] or raw["omitted"]):
            raise ValidationError("Explicit no-description evidence cannot remain collapsed or omitted")
        raw["comments_observed"] = bool(raw.get("loaded_thread_count") or raw.get("creator_threads"))
    else:
        if not isinstance(raw.get("body_complete"), bool):
            raise ValidationError("Bilibili dynamics need explicit body_complete observation evidence")
        raw["author"] = raw.get("author") or {"name": raw.get("author_name"), "url": raw.get("author_profile_observed")}
        if raw.get("author_profile_observed") and raw["author"].get("url") != raw["author_profile_observed"]:
            raise ValidationError("Dynamic author evidence contains conflicting profiles")
        raw["title"] = existing["title"]
        raw["published_at"] = existing["published_at"]
        raw["edited_at"] = existing["edited_at"]
        raw["collapsed"] = not raw["body_complete"]
        raw["omitted"] = raw.get("omitted", [])
        raw["comments_observed"] = True
        if existing["kind"] == "repost":
            related = state["items"].get(raw.get("related_item_id"))
            if (not related or related["platform"] != "bilibili"
                    or related["author"]["id"] != existing["author"]["id"]
                    or related["url"] not in {ref.get("url") for ref in raw.get("references", [])}):
                raise ValidationError("Copied repost bodies must reference an indexed original owned by the same creator")
    author = raw.get("author")
    if isinstance(author, dict) and isinstance(author.get("url"), str):
        profile = safe_url(author["url"], platform="bilibili")
        if not re.fullmatch(r"https://space\.bilibili\.com/\d+/?", profile):
            raise ValidationError("An observed Bilibili author must have a canonical numeric UID profile")
        author["url"] = profile.rstrip("/")
    return raw


def matching_grant(existing, observation, registry):
    author = observation.get("author")
    if not isinstance(author, dict) or not author.get("name"):
        raise ValidationError("The observed author name and canonical profile are required")
    if author.get("url") != existing["author"]["url"]:
        raise ValidationError("Observed author profile does not match the indexed author")
    safe_url(author["url"], platform=existing["platform"])
    if author.get("id") is not None and str(author["id"]) != existing["author"]["id"]:
        raise ValidationError("Observed author ID does not match the indexed author")
    if author["name"] != existing["author"]["name"]:
        raise ValidationError("Observed author name differs from the indexed author; review the identity first")
    scope = registry.get("scope", {})
    if (registry.get("schema_version") != 1 or registry.get("basis") != "permission"
            or scope.get("visibility") != "public"
            or scope.get("ownership") != "creator_owned"
            or "copy" not in scope.get("actions", [])):
        raise ValidationError("The registry does not declare the required creator permission scope")
    matches = []
    for grant in registry.get("grants", []):
        identity = grant.get("author") or {}
        if (grant.get("identity_status") == "resolved"
                and identity.get("platform") == existing["platform"]
                and identity.get("id") == existing["author"]["id"]):
            matches.append(grant)
    if len(matches) != 1:
        raise ValidationError("Exactly one resolved creator permission must match platform and author ID")
    grant = matches[0]
    if grant["author"].get("url") != author["url"]:
        raise ValidationError("The permission profile does not match the observed author")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", str(grant.get("id", ""))):
        raise ValidationError("The permission grant needs a stable ASCII identifier")
    return grant


def configured_source(existing, sources):
    if existing["platform"] == "bilibili":
        expected_url = "https://t.bilibili.com/?tab=all"
    else:
        suffix = "answers" if existing["kind"] == "answer" else "posts"
        expected_url = existing["author"]["url"] + "/" + suffix
    matches = [source for source in sources
               if source.get("enabled", True)
               and source.get("platform") == existing["platform"]
               and source.get("url") == expected_url
               and (existing["kind"] in source.get("kinds", []) or "all" in source.get("kinds", []))]
    if len(matches) != 1:
        raise ValidationError("The existing item must match exactly one enabled configured source")
    return matches[0]["id"]


def prepare_patch(existing, observation, registry):
    grant = matching_grant(existing, observation, registry)
    if not isinstance(observation.get("title"), str) or not observation["title"].strip():
        raise ValidationError("The observed original title is required")
    if not isinstance(observation.get("collapsed"), bool) or not isinstance(observation.get("omitted"), list):
        raise ValidationError("Explicit collapsed and omitted evidence is required")
    raw_body = observation.get("body")
    description_absent = existing["kind"] == "video" and observation.get("description_absent") is True
    if not isinstance(raw_body, dict) or not isinstance(raw_body.get("html"), str) or (not raw_body["html"].strip() and not description_absent):
        raise ValidationError("Observed original HTML is required")
    body = clean_body({"format": raw_body.get("format"), "html": raw_body["html"], "text": raw_body.get("text", "") if existing["kind"] == "video" else ""})
    images = clean_images(observation.get("images"))
    references = clean_references(observation.get("references"))
    complete = not observation["collapsed"] and not observation["omitted"]
    body_status = "ready" if complete and body["text"].strip() else "partial"
    if description_absent:
        body_status = "not_applicable"
    image_status = ("ready" if images else "not_applicable") if complete else "partial"
    observed_at = timestamp(observation.get("observed_at"), nullable=False)
    published_at = timestamp(observation.get("published_at"))
    edited_at = timestamp(observation.get("edited_at"))
    if published_at and edited_at and time_value(published_at) == time_value(edited_at):
        edited_at = None
    patch = {key: deepcopy(existing[key]) for key in ("id", "platform", "kind", "source_id", "url", "author")}
    patch.update({
        "title": observation["title"],
        "published_at": published_at,
        "edited_at": edited_at,
        "body": body, "images": images, "references": references,
        "status": {"body": body_status, "images": image_status},
        "reuse": {"basis": "permission", "source": REGISTRY_PATH + "#" + grant["id"]},
        "attempts": {
            "body": {
                "at": observed_at, "status": "ready" if description_absent else body_status,
                "error": "The loaded source explicitly has no description." if description_absent else ("" if complete else "Collapsed or omitted source content: " + json.dumps({"collapsed": observation["collapsed"], "omitted": observation["omitted"]}, ensure_ascii=True)),
            },
            "images": {"at": observed_at, "status": "ready" if complete else "partial", "error": ""},
        },
    })
    if existing["platform"] == "zhihu":
        patch["status"]["comments"] = "not_applicable"
    elif observation.get("comments_observed") and time_value(observed_at) >= time_value(existing["last_checked_at"]):
        patch["attempts"]["comments"] = {"at": observed_at, "status": "partial", "error": "Discussion traversal is incomplete. No thread text or synthetic comment IDs are imported by this helper."}
        patch["status"]["comments"] = "partial"
        patch["comments"] = {"threads": [], "coverage": "partial"}
    if existing["kind"] == "video":
        patch["title_basis"] = "source_title"
    if observation.get("related_item_id"):
        patch["related_item_id"] = observation["related_item_id"]
    if existing["kind"] == "answer":
        patch["question"] = deepcopy(existing["question"])
        patch["question"]["title"] = observation["title"]
    merge_item(existing, patch, observed_at)
    return patch, observed_at


def convert(observations, state, registry, sources, *, collection_id=None):
    """Return validated intake batches and a report without mutating state."""
    reject_secrets(observations)
    validate_state(state)
    if not isinstance(observations, list) or not observations:
        raise ValidationError("Input must be a nonempty array of original observations")
    by_url = {}
    for item in state["items"].values():
        by_url.setdefault(item["url"], []).append(item)
    groups = {}
    seen = set()
    observed_times = []
    collection_inputs = []
    for observation in observations:
        if not isinstance(observation, dict):
            raise ValidationError("Each original observation must be an object")
        url = observation.get("url")
        safe_url(url)
        matches = by_url.get(url, [])
        if len(matches) != 1:
            raise ValidationError("Observed URL must exactly match one already indexed canonical item: " + url)
        existing = matches[0]
        supported = {"zhihu": {"answer", "article"}, "bilibili": {"video", "text_post", "image_post", "repost"}}
        if existing["kind"] not in supported.get(existing["platform"], set()):
            raise ValidationError("This original content kind is not supported by the helper")
        if existing["id"] in seen:
            raise ValidationError("Duplicate original observations are ambiguous: " + existing["id"])
        seen.add(existing["id"])
        source_id = configured_source(existing, sources)
        prepared = normalize_observation(existing, observation, state)
        patch, observed_at = prepare_patch(existing, prepared, registry)
        groups.setdefault(source_id, []).append(patch)
        observed_times.append(observed_at)
        collection_inputs.append((existing["id"], observed_at))
    started = min(observed_times, key=time_value)
    finished = max(observed_times, key=time_value)
    collection_id = collection_id or "originals-" + stable_hash(sorted(collection_inputs))[:20]
    batches = []
    dry_state = deepcopy(state)
    counts = Counter({"new": 0, "edited": 0, "supplement": 0, "unchanged": 0})
    batch_reports = []
    for source_id, items in sorted(groups.items()):
        key = source_id.replace(":", "-")
        document = {
            "schema_version": 1,
            "run": {
                "id": "originals-" + stable_hash([collection_id, source_id])[:20],
                "source_id": source_id, "collection_id": collection_id, "purpose": "supplement",
                "started_at": started, "finished_at": finished, "status": "partial",
                "coverage": {
                    "window_start": None, "window_end": None, "reached_boundary": False,
                    "notes": "Selected already indexed originals only; no new discovery window or source coverage is claimed.",
                },
            },
            "items": sorted(items, key=lambda item: item["id"]),
        }
        dry_state, changes = ingest_document(dry_state, document, now=finished)
        counts.update(changes)
        batches.append((key, document))
        batch_reports.append({"source_id": source_id, "items": len(items), "counts": changes})
    validate_state(dry_state)
    tide_unchanged = tide_view(state, sources) == tide_view(dry_state, sources)
    if counts["new"] or set(state["items"]) != set(dry_state["items"]) or not tide_unchanged:
        raise ValidationError("Original supplements must not create items or alter Tide")
    report = {
        "collection_id": collection_id, "purpose": "supplement", "counts": dict(counts),
        "batches": batch_reports, "tide_unchanged": tide_unchanged,
        "body_ready": sum(dry_state["items"][identity]["status"]["body"] == "ready" for identity in seen),
        "body_not_applicable": sum(dry_state["items"][identity]["status"]["body"] == "not_applicable" for identity in seen),
        "image_records": sum(len(dry_state["items"][identity]["images"]) for identity in seen),
        "state_written": False,
    }
    return batches, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--collection-id")
    args = parser.parse_args()
    try:
        batches, report = convert(
            load_json(args.input), load_json(args.root / "data/state.json"),
            load_json(args.root / REGISTRY_PATH), load_json(args.root / "config/sources.json")["sources"],
            collection_id=args.collection_id,
        )
        paths = []
        for key, document in batches:
            path = args.output / (key + ".json")
            atomic_json(path, document)
            paths.append(str(path))
        report["paths"] = paths
        atomic_json(args.output / "prepare-report.json", report)
        print(json.dumps(report, ensure_ascii=True))
    except (ValidationError, KeyError, TypeError) as exc:
        parser.exit(2, "error: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
