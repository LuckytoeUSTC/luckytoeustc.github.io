"""Offline CLI for manual, browser-assisted update collection."""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import timedelta
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import uuid

from .model import (
    COMPONENTS, PROTECTED, SCHEMA_VERSION, ingest_document, new_state, public_feed,
    stable_hash, time_value, timestamp, utc_now, validate_feed, validate_state,
)
from .safety import ValidationError, reject_secrets, safe_url
from .storage import StateLock, atomic_json, load_json
from .layout import output_directory
from .policies import DEFAULT_COMMENT_POLICY, DEFAULT_REVIEW_POLICY, apply_source_policies, comment_policy, review_policy, review_input_hash, review_original_ready


DEFAULT_SOURCES = [
    {"id": "bilibili:following", "platform": "bilibili", "label": "Bilibili - Following", "url": "https://t.bilibili.com/?tab=all", "kinds": ["all"], "scope": "all_current_followed_accounts", "comment_scope": "per_author", "comment_policy": DEFAULT_COMMENT_POLICY, "initial_window_days": 10, "enabled": True},
    {"id": "zhihu:GalAster:answers", "platform": "zhihu", "label": "GalAster - Answers", "url": "https://www.zhihu.com/people/GalAster/answers", "kinds": ["answer"], "scope": "author", "comment_scope": "not_requested", "ai_review_policy": DEFAULT_REVIEW_POLICY, "initial_window_days": 10, "enabled": True},
    {"id": "zhihu:he-luo-wu:answers", "platform": "zhihu", "label": "he-luo-wu - Answers", "url": "https://www.zhihu.com/people/he-luo-wu/answers", "kinds": ["answer"], "scope": "author", "comment_scope": "not_requested", "initial_window_days": 10, "enabled": True},
    {"id": "zhihu:he-luo-wu:posts", "platform": "zhihu", "label": "he-luo-wu - Articles", "url": "https://www.zhihu.com/people/he-luo-wu/posts", "kinds": ["article"], "scope": "author", "comment_scope": "not_requested", "initial_window_days": 10, "enabled": True},
]


def read_sources(root):
    document = load_json(root / "config" / "sources.json")
    reject_secrets(document)
    sources = document.get("sources")
    if document.get("schema_version") != SCHEMA_VERSION or not isinstance(sources, list):
        raise ValidationError("Invalid source configuration")
    for source in sources:
        source["url"] = safe_url(source["url"], platform=source["platform"])
        if source["id"] == "bilibili:following" and source["url"] != "https://t.bilibili.com/?tab=all":
            raise ValidationError("The Bilibili following source must use https://t.bilibili.com/?tab=all")
    return sources


def read_state(root):
    state = load_json(root / "data" / "state.json")
    validate_state(state)
    return state


def migrate_legacy(state, manifest):
    checked_at = timestamp(manifest.get("checked_at") or utc_now(), nullable=False)
    records = []
    for entry in manifest.get("items", []):
        platform = entry["platform"]
        author_id = "GalAster" if platform == "zhihu" else "2061331764"
        author_url = f"https://www.zhihu.com/people/{author_id}" if platform == "zhihu" else f"https://space.bilibili.com/{author_id}"
        record = {
            "platform": platform, "kind": entry["type"], "source_id": entry["source_id"],
            "url": entry["url"], "author": {"id": author_id, "name": entry["author"], "url": author_url},
            "title": entry["title"], "published_at": entry.get("published_at"), "edited_at": entry.get("edited_at"),
            "reuse": {"basis": "metadata_only", "source": ""},
        }
        if entry.get("title_basis"):
            record["title_basis"] = entry["title_basis"]
        if entry["type"] == "video":
            record["video"] = {"bvid": entry["source_id"], "p": 1}
        records.append(record)
    document = {
        "schema_version": 1,
        "run": {"id": "legacy-20261130-six-items", "source_id": "legacy:sample", "started_at": checked_at, "finished_at": checked_at, "status": "partial", "coverage": {"window_start": None, "window_end": checked_at, "reached_boundary": False, "notes": "Six previously delivered samples only. No full following feed or ten-day coverage was established."}},
        "items": records,
    }
    result, counts = ingest_document(state, document)
    for entry in manifest.get("items", []):
        family = entry["type"] if entry["platform"] == "zhihu" or entry["type"] == "video" else "dynamic"
        identity = f"{entry['platform']}:{family}:{entry['source_id']}"
        delivery = {"id": "legacy-delivery-20261130", "at": checked_at, "type": "historical", "components": ["summary", "metadata"], "full_body_delivered": False}
        if entry.get("download_status") == "complete":
            delivery["components"].append("historical_video_file")
        item = result["items"][identity]
        if delivery not in item["deliveries"]:
            item["deliveries"].append(delivery)
        item["legacy_discovered"] = True
    validate_state(result)
    return result, counts


def initialize(root, legacy_path=None):
    for name in ("data", "config", "schemas"):
        (root / name).mkdir(parents=True, exist_ok=True)
    config_path = root / "config" / "sources.json"
    if not config_path.exists():
        atomic_json(config_path, {"schema_version": 1, "timezone": "Asia/Shanghai", "sources": DEFAULT_SOURCES})
    with StateLock(root):
        state_path = root / "data" / "state.json"
        state = read_state(root) if state_path.exists() else new_state()
        counts = None
        if legacy_path:
            state, counts = migrate_legacy(state, load_json(legacy_path))
        atomic_json(state_path, state)
    return {"state": str(state_path), "items": len(state["items"]), "migration": counts}


def status_report(state, sources):
    state = apply_source_policies(state, sources)
    statuses = {component: dict(Counter(item["status"][component] for item in state["items"].values())) for component in COMPONENTS}
    source_statuses = []
    for source in sources:
        runs = [run for run in state["runs"] if run["source_id"] == source["id"] and run.get("activity") != "ai_review"]
        latest = max(runs, key=lambda run: time_value(run["finished_at"])) if runs else None
        complete = [run for run in runs if run["status"] == "complete" and run["coverage"].get("reached_boundary")]
        successful = max(complete, key=lambda run: time_value(run["finished_at"])) if complete else None
        source_statuses.append({"id": source["id"], "last_run_status": latest["status"] if latest else "not_checked", "last_run_at": latest["finished_at"] if latest else None, "last_complete_window_end": successful["coverage"]["window_end"] if successful else None})
    reviews = Counter(item.get("ai_review", {}).get("status", "pending") for item in state["items"].values() if review_policy(item, sources))
    return {"schema_version": 1, "updated_at": state["updated_at"], "items": len(state["items"]), "runs": len(state["runs"]), "publications": len(state.get("publications", [])), "component_statuses": statuses, "ai_review_statuses": dict(reviews), "sources": source_statuses}


def make_plan(state, sources, *, days=10, now=None, mode="feed", item_ids=None):
    state = apply_source_policies(state, sources)
    if days < 1 or days > 365:
        raise ValidationError("Plan days must be between 1 and 365")
    if mode not in {"feed", "seek"}:
        raise ValidationError("Plan mode must be feed or seek")
    selected = sorted(set(item_ids or []))
    if selected and mode != "seek":
        raise ValidationError("Item selection requires plan --mode seek")
    unknown = set(selected) - set(state["items"])
    if unknown:
        raise ValidationError("Unknown item IDs: " + ", ".join(sorted(unknown)))
    current = time_value(now or utc_now())
    floor = current - timedelta(days=days)
    requests = []
    for source in sources if mode == "feed" else []:
        if not source.get("enabled", True):
            continue
        successful = [run for run in state["runs"] if run["source_id"] == source["id"] and run["status"] == "complete" and run.get("activity") != "ai_review"]
        latest = max(successful, key=lambda run: time_value(run["finished_at"])) if successful else None
        start = floor
        if latest and latest["coverage"].get("window_end"):
            start = min(floor, time_value(latest["coverage"]["window_end"]) - timedelta(days=1))
        requests.append({**source, "window_start": start.isoformat(timespec="seconds"), "window_end": current.isoformat(timespec="seconds"), "requires_authenticated_browser": True, "instructions": "Check the canonical source and retain stable IDs. Record partial coverage if pagination or access stops early."})
    pending, targets = [], []
    for item in state["items"].values():
        if selected and item["id"] not in selected:
            continue
        incomplete = [key for key in COMPONENTS if item["status"][key] in {"missing", "partial", "blocked"}]
        review = review_policy(item, sources)
        if review and item.get("ai_review", {}).get("status") != "ready":
            incomplete.append("ai_review")
        if not incomplete and not selected:
            continue
        restricted = [key for key in incomplete if key in PROTECTED and item["reuse"]["basis"] == "metadata_only"]
        entry = {"id": item["id"], "url": item["url"], "components": incomplete,
                 "status": deepcopy(item["status"]), "ai_review_status": item.get("ai_review", {}).get("status") if review else None,
                 "comment_policy": comment_policy(item, sources), "ai_review_policy": review,
                 "source_body_hash": review_input_hash(item) if review else None,
                 "ai_review_waits_for_body": bool(review and not review_original_ready(item)),
                 "reuse_authorization_required_for_publication": restricted,
                 "stale_components": item.get("stale_components", []), "prior_deliveries": deepcopy(item.get("deliveries", []))}
        if incomplete:
            pending.append(entry)
        if mode == "seek":
            targets.append({key: deepcopy(value) for key, value in entry.items() if key != "prior_deliveries"})
    refresh = []
    for item in state["items"].values() if mode == "feed" else []:
        rule = comment_policy(item, sources)
        if not rule or rule["scope"] == "not_requested" or time_value(item["published_at"] or item["first_seen_at"]) < floor:
            continue
        refresh.append({"id": item["id"], "url": item["url"], "workflow": "feed",
                        "comment_policy": rule, "current_status": item["status"]["comments"],
                        "last_comments_checked_at": item["comments"].get("acquisition", {}).get("observed_at"),
                        "reason": "Recheck recent requested discussions during feed; new replies need not change the original."})
    refresh.sort(key=lambda entry: entry["id"])
    targets.sort(key=lambda entry: entry["id"])
    result = {"schema_version": 1, "generated_at": current.isoformat(timespec="seconds"), "mode": "manual", "workflow": mode, "selected_item_ids": selected, "targets": targets, "initial_window_days": days, "sources": requests, "pending": pending, "discussion_refresh": refresh, "notes": ["Discovery is not delivery. Summaries do not satisfy original-body requirements.", "No scraping, login, cookies, video downloading, or transcoding is performed by this CLI.", "Old edited items are updates, not new publications. Partial failures remain retryable.", "discussion_refresh is a feed recheck list, not missing data or a requirement to revisit sources during launch."]}
    if mode == "feed":
        result["known_item_ids"] = sorted(state["items"])
    return result


def build_site(root, output="dist"):
    destination = output_directory(root, output)
    state = read_state(root)
    sources = read_sources(root)
    ready_state = apply_source_policies(state, sources)
    review_gaps = sorted(item["id"] for item in ready_state["items"].values()
                         if review_policy(item, sources) and review_original_ready(item)
                         and item.get("ai_review", {}).get("status") != "ready")
    if review_gaps:
        raise ValidationError("AI Review is required before build for these complete originals: " + ", ".join(review_gaps)
                              + ". Read the current originals and their plan source_body_hash; prepare drafts with tools/prepare_ai_reviews.py, ingest the generated review batches, then build again.")
    feed = public_feed(state, sources)
    validate_feed(feed)
    temporary = Path(tempfile.mkdtemp(prefix=".bizhi-build-", dir=root))
    previous = None
    try:
        web = root / "web"
        if web.exists():
            for source in web.rglob("*"):
                if source.is_symlink():
                    raise ValidationError("Symlinks are prohibited in public web assets")
                if any(part.startswith(".") for part in source.relative_to(web).parts):
                    continue
                target = temporary / source.relative_to(web)
                if source.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                elif source.is_file():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)
        index_path = temporary / "index.html"
        if index_path.is_file():
            index_html = index_path.read_text(encoding="utf-8")
            for name in ("app.js", "styles.css"):
                asset = temporary / name
                if not asset.is_file():
                    continue
                digest = hashlib.sha256(asset.read_bytes()).hexdigest()
                pattern = rf"(?P<prefix>\b(?:src|href)\s*=\s*)(?P<quote>[\"'])(?P<path>\./{re.escape(name)})(?:\?[^\"']*)?(?P=quote)"
                index_html = re.sub(pattern, lambda match: f"{match['prefix']}{match['quote']}{match['path']}?v={digest}{match['quote']}", index_html)
            index_path.write_text(index_html, encoding="utf-8")
        atomic_json(temporary / "data" / "feed.json", feed)
        feed_sha256 = hashlib.sha256((temporary / "data" / "feed.json").read_bytes()).hexdigest()
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            previous = root / (".bizhi-previous-" + uuid.uuid4().hex)
            destination.rename(previous)
        temporary.rename(destination)
        if previous:
            shutil.rmtree(previous)
        return {"output": str(destination), "feed": str(destination / "data" / "feed.json"), "feed_sha256": feed_sha256,
                "items": len(feed["items"]), "has_index": (destination / "index.html").exists(), "publication_recorded": False,
                "validation": {"valid": True, "items": len(feed["items"]), "public_payload_checked": True}}
    except Exception:
        if previous and previous.exists() and not destination.exists():
            previous.rename(destination)
        raise
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def mark_published(root, feed_path, site_url):
    feed = load_json(feed_path)
    validate_feed(feed)
    site_url = safe_url(site_url)
    publication_id = "publication-" + stable_hash(feed)[:20]
    with StateLock(root):
        state = read_state(root)
        current = public_feed(state, read_sources(root))
        if ({key: value for key, value in feed.items() if key != "updated_at"}
                != {key: value for key, value in current.items() if key != "updated_at"}):
            raise ValidationError("Published feed does not match current state; retain the older receipt separately")
        if any(entry["id"] == publication_id for entry in state.get("publications", [])):
            return {"id": publication_id, "recorded": False, "reason": "already_recorded"}
        now = utc_now()
        for exported in feed["items"]:
            item = state["items"][exported["id"]]
            components = {key: value for key, value in exported["status"].items() if value in {"ready", "partial"}}
            if exported.get("ai_review", {}).get("status") == "ready":
                components["ai_review"] = "ready"
            item["deliveries"].append({"id": publication_id, "at": now, "type": "public_site", "url": site_url, "version": exported["version"], "components": components})
        state.setdefault("publications", []).append({"id": publication_id, "at": now, "url": site_url, "feed_sha256": stable_hash(feed), "item_count": len(feed["items"])})
        atomic_json(root / "data" / "state.json", state)
    return {"id": publication_id, "recorded": True, "item_count": len(feed["items"])}


def parser():
    result = argparse.ArgumentParser(description="Incremental creator updates; manual collection and original player embeds only.")
    result.add_argument("--root", type=Path, default=Path.cwd(), help="Project root (before the subcommand)")
    commands = result.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Create state and sources without replacing existing data")
    init.add_argument("--legacy-manifest", type=Path)
    status = commands.add_parser("status", help="Show component completeness and source coverage")
    status.add_argument("--json", action="store_true")
    plan = commands.add_parser("plan", help="Plan the next manual collection pass")
    plan.add_argument("--json", action="store_true")
    plan.add_argument("--days", type=int, default=10)
    plan.add_argument("--mode", choices=("feed", "seek"), default="feed")
    plan.add_argument("--item-id", action="append", default=[], help="Select an indexed item for seek; may be repeated")
    ingest = commands.add_parser("ingest", help="Merge an authorized JSON observation batch")
    ingest.add_argument("input", type=Path)
    ingest.add_argument("--run-id")
    build = commands.add_parser("build", help="Build public static files without publishing")
    build.add_argument("--output", default="dist")
    validate = commands.add_parser("validate", help="Validate state, configuration, and optionally a public feed")
    validate.add_argument("--public", type=Path)
    published = commands.add_parser("mark-published", help="Record delivery only after an observed successful deployment")
    published.add_argument("--feed", type=Path, required=True)
    published.add_argument("--url", required=True)
    commands.add_parser("apply-policies", help="Persist author policy changes without a source collection or Tide update")
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "init":
            response = initialize(root, args.legacy_manifest)
        elif args.command == "ingest":
            document = load_json(args.input)
            if args.run_id:
                document.setdefault("run", {})["id"] = args.run_id
            with StateLock(root):
                state, counts = ingest_document(read_state(root), document, sources=read_sources(root))
                validate_state(state)
                atomic_json(root / "data" / "state.json", state)
            response = {"items": len(state["items"]), "changes": counts}
        elif args.command == "build":
            response = build_site(root, args.output)
        elif args.command == "validate":
            state = read_state(root)
            read_sources(root)
            if args.public:
                validate_feed(load_json(args.public))
            response = {"valid": True, "items": len(state["items"]), "public_feed_checked": bool(args.public)}
        elif args.command == "mark-published":
            response = mark_published(root, args.feed, args.url)
        elif args.command == "apply-policies":
            with StateLock(root):
                before = read_state(root)
                state = apply_source_policies(before, read_sources(root))
                validate_state(state)
                if state != before:
                    state["updated_at"] = utc_now()
                    atomic_json(root / "data" / "state.json", state)
            response = {"applied": state != before, "items": len(state["items"]), "collection_created": False}
        else:
            state, sources = read_state(root), read_sources(root)
            response = status_report(state, sources) if args.command == "status" else make_plan(state, sources, days=args.days, mode=args.mode, item_ids=args.item_id)
        print(json.dumps(response, ensure_ascii=True, indent=2))
        return 0
    except (ValidationError, OSError, KeyError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

