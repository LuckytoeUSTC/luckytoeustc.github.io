"""Canonical item normalization, validation, and incremental merges."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import html
import json
import re
from urllib.parse import urlencode, urlsplit

from .collections import author_directory, discovered_ids_for_run, run_collection_id, run_purpose, tide_view, validate_collection_run, validate_tide
from .safety import ValidationError, reject_secrets, safe_url, sanitize_html
from .policies import COMMENT_SCOPES, apply_item_policy, apply_source_policies, review_input_hash, review_original_ready, selected_threads


SCHEMA_VERSION = 1
COMPONENTS = ("metadata", "body", "images", "comments", "video")
STATUSES = {"ready", "missing", "partial", "blocked", "not_applicable"}
REUSE_BASES = {"metadata_only", "user_provided", "licensed", "public_domain", "permission"}
KINDS = {"answer", "article", "video", "text_post", "image_post", "repost", "live", "audio", "poll", "unknown"}
PROTECTED = ("body", "images", "comments")
BVID = re.compile(r"BV[0-9A-Za-z]{10}")
PUBLIC_KEYS = (
    "id", "platform", "kind", "source_id", "url", "author", "title", "question",
    "published_at", "edited_at", "first_seen_at", "last_checked_at", "version",
    "content_hash", "status", "body", "images", "references", "video", "comments",
    "reuse", "change_kind", "title_basis", "stale_components", "related_item_id",
    "ai_review",
)


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def timestamp(value, *, nullable=True):
    if value is None and nullable:
        return None
    if not isinstance(value, str):
        raise ValidationError("A timezone-aware ISO timestamp is required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError("Invalid ISO timestamp") from exc
    if parsed.tzinfo is None:
        raise ValidationError("Timestamps must include a timezone offset")
    return parsed.isoformat(timespec="seconds")


def time_value(value):
    return datetime.fromisoformat(timestamp(value, nullable=False))


def stable_hash(value):
    encoded = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def content_hash(item):
    keys = ("title", "question", "body", "images", "references", "video")
    return stable_hash({key: item[key] for key in keys})


def clean_author(raw, platform, *, comment=False):
    if not isinstance(raw, dict):
        raise ValidationError("Author must be an object")
    result = {"id": str(raw.get("id", "")), "name": str(raw.get("name", ""))}
    if comment:
        result["is_up"] = bool(raw.get("is_up", False))
    else:
        result["url"] = safe_url(raw["url"], platform=platform) if raw.get("url") else ""
    return result


def clean_video(raw):
    if raw is None:
        return None
    if not isinstance(raw, dict) or not BVID.fullmatch(str(raw.get("bvid", ""))):
        raise ValidationError("A video must specify a valid BV identifier")
    cid = str(raw["cid"]) if raw.get("cid") is not None else None
    if cid is not None and not cid.isdigit():
        raise ValidationError("A video cid must contain digits only")
    p = raw.get("p", 1)
    if isinstance(p, bool) or not str(p).isdigit() or int(p) < 1:
        raise ValidationError("A video page number must be a positive integer")
    params = {"bvid": raw["bvid"], "p": int(p), "autoplay": 0, "danmaku": 0}
    if cid:
        params["cid"] = cid
    embed = "https://player.bilibili.com/player.html?" + urlencode(params)
    if raw.get("embed_url"):
        supplied = safe_url(raw["embed_url"])
        if urlsplit(supplied).hostname != "player.bilibili.com" or urlsplit(supplied).path != "/player.html":
            raise ValidationError("Only the official Bilibili player is permitted")
    return {"bvid": raw["bvid"], "cid": cid, "p": int(p), "embed_url": embed}


def canonical_identity(raw):
    platform = raw.get("platform")
    kind = raw.get("kind", raw.get("type"))
    if platform not in {"bilibili", "zhihu"} or kind not in KINDS:
        raise ValidationError("Supported platform and kind are required")
    url = safe_url(raw.get("url"), platform=platform)
    source_id = str(raw.get("source_id", ""))
    aliases = []
    bvid = (raw.get("video") or {}).get("bvid")
    if not bvid:
        match = BVID.search(url)
        bvid = match.group(0) if match else None
    if platform == "bilibili" and kind == "video" and bvid:
        if source_id and source_id != bvid and source_id.isdigit():
            aliases.append(f"bilibili:dynamic:{source_id}")
        source_id = bvid
        family = "video"
        url = f"https://www.bilibili.com/video/{bvid}/"
    elif platform == "zhihu":
        if kind not in {"answer", "article"}:
            raise ValidationError("Only Zhihu answers and articles are in scope")
        pattern = r"/answer/(\d+)" if kind == "answer" else r"/p/(\d+)"
        match = re.search(pattern, urlsplit(url).path)
        if not match:
            raise ValidationError("Zhihu source URL does not identify the requested content kind")
        if source_id and source_id != match.group(1):
            raise ValidationError("Source ID and Zhihu URL disagree")
        source_id = match.group(1)
        family = kind
    else:
        family = "dynamic"
        if not source_id:
            match = re.search(r"/(?:opus/)?(\d+)(?:/|$)", urlsplit(url).path)
            source_id = match.group(1) if match else ""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", source_id):
        raise ValidationError("A stable source ID is required")
    identity = f"{platform}:{family}:{source_id}"
    supplied = raw.get("id")
    if supplied and supplied != identity and supplied not in aliases:
        raise ValidationError("Supplied item ID is inconsistent with the canonical identity")
    for alias in raw.get("aliases", []):
        if not re.fullmatch(re.escape(platform) + r":(?:dynamic|video|answer|article):[A-Za-z0-9_-]+", alias):
            raise ValidationError("Invalid item alias")
        if alias != identity:
            aliases.append(alias)
    return identity, platform, kind, source_id, url, sorted(set(aliases))


def clean_body(raw):
    if not isinstance(raw, dict) or raw.get("format", "html") != "html":
        raise ValidationError("Body must use the html format")
    markup = raw.get("html", "")
    text = raw.get("text", "")
    if not isinstance(text, str) or not isinstance(markup, str):
        raise ValidationError("Body HTML and text must be strings")
    if not markup and text:
        markup = "<p>" + html.escape(text).replace("\n", "<br>") + "</p>"
    markup, derived_text = sanitize_html(markup)
    return {"format": "html", "html": markup, "text": text or derived_text}


def clean_images(raw):
    if not isinstance(raw, list):
        raise ValidationError("Images must be an array")
    images = {}
    for entry in raw:
        url = safe_url(entry.get("url"))
        images[url] = {"url": url, "alt": str(entry.get("alt", "")), "source_url": safe_url(entry.get("source_url", url))}
    return list(images.values())


def clean_references(raw):
    if not isinstance(raw, list):
        raise ValidationError("References must be an array")
    refs = {}
    for entry in raw:
        url = safe_url(entry.get("url"))
        refs[url] = {"label": str(entry.get("label", "")), "url": url}
    return list(refs.values())


def clean_comments(raw, platform, uploader_id):
    if not isinstance(raw, dict) or raw.get("coverage", "not_checked") not in {"not_checked", "partial", "complete"}:
        raise ValidationError("Invalid comments coverage")
    if not isinstance(raw.get("threads", []), list):
        raise ValidationError("Comment threads must be an array")

    scope = raw.get("scope")
    if scope is not None and scope not in COMMENT_SCOPES:
        raise ValidationError("Invalid comment collection scope")
    seen = set()

    def node(entry, depth=0, parent_id=None, root_id=None):
        if depth > 64:
            raise ValidationError("Comment nesting exceeds the supported depth")
        if not isinstance(entry, dict) or not str(entry.get("id", "")):
            raise ValidationError("Every comment requires a stable ID")
        author = clean_author(entry.get("author", {}), platform, comment=True)
        if author["is_up"] and (not uploader_id or author["id"] != uploader_id):
            raise ValidationError("Uploader comment identity must match the item's author ID")
        author["is_up"] = bool(uploader_id and author["id"] == uploader_id)
        identity = str(entry["id"])
        if identity in seen:
            raise ValidationError("Duplicate comment ID in one observation")
        seen.add(identity)
        text = entry.get("text", "")
        images = clean_images(entry.get("images", []))
        if not isinstance(text, str) or (not text.strip() and not images):
            raise ValidationError("Comment content needs text or observed images")
        result = {
            "id": identity, "author": author, "text": text,
            "created_at": timestamp(entry.get("created_at")),
            "replies": [node(reply, depth + 1, identity, root_id or identity) for reply in entry.get("replies", [])],
        }
        if "images" in entry:
            result["images"] = images
        for key in ("created_display", "reply_to_id", "reply_to_name", "id_kind"):
            if key in entry:
                if not isinstance(entry[key], str):
                    raise ValidationError("Comment display metadata must be strings")
                result[key] = entry[key]
        if "aliases" in entry:
            if not isinstance(entry["aliases"], list) or any(not isinstance(value, str) or not value for value in entry["aliases"]):
                raise ValidationError("Comment aliases must be nonempty record identifiers")
            result["aliases"] = sorted(set(entry["aliases"]) - {identity})
        if scope is not None or "parent_id" in entry or "root_id" in entry:
            if entry.get("parent_id") not in (None, "", parent_id):
                raise ValidationError("Comment parent_id disagrees with its tree position")
            if entry.get("root_id") not in (None, "", root_id or identity):
                raise ValidationError("Comment root_id disagrees with its tree position")
            result["parent_id"] = parent_id
            result["root_id"] = root_id or identity
        for key in ("is_default_preview",):
            if key in entry:
                if not isinstance(entry[key], bool):
                    raise ValidationError("Default preview evidence must be boolean")
                result[key] = entry[key]
        if "selection" in entry:
            selection = entry["selection"]
            if not isinstance(selection, dict) or not isinstance(selection.get("include"), bool) or not isinstance(selection.get("reason"), str) or not selection["reason"].strip():
                raise ValidationError("Comment selection requires a decision and substantive reason")
            result["selection"] = {"include": selection["include"], "reason": selection["reason"]}
        if "likes" in entry:
            if not isinstance(entry["likes"], int) or isinstance(entry["likes"], bool) or entry["likes"] < 0:
                raise ValidationError("Comment likes must be a nonnegative observed integer")
            result["likes"] = entry["likes"]
        return result

    threads = [node(entry) for entry in raw.get("threads", [])]

    def involves_uploader(entry):
        return entry["author"]["is_up"] or any(involves_uploader(reply) for reply in entry["replies"])

    if scope not in {"full", "not_requested", "uploader_selected"} and any(not involves_uploader(thread) for thread in threads):
        raise ValidationError("Saved discussion threads must involve the uploader")
    if scope == "uploader_selected":
        for thread in threads:
            if thread.get("selection", {}).get("include") and not involves_uploader(thread):
                raise ValidationError("Selected discussion threads must involve the verified uploader")
    result = {"threads": threads, "coverage": raw.get("coverage", "not_checked")}
    for key in ("scope", "policy_version", "selection_version", "previous_scope", "previous_coverage"):
        if key in raw:
            result[key] = str(raw[key])
    if "reuse" in raw:
        reuse = raw["reuse"]
        if not isinstance(reuse, dict) or reuse.get("basis") != "permission" or not reuse.get("source"):
            raise ValidationError("Comment grant must record its permission source")
        result["reuse"] = {"basis": "permission", "source": str(reuse["source"])}
    if "archive" in raw:
        if not isinstance(raw["archive"], list):
            raise ValidationError("Comment archive must be an array")
        result["archive"] = []
        for snapshot in raw["archive"]:
            archived = clean_comments({"threads": snapshot.get("threads", []), "scope": "full", "coverage": "partial"}, platform, uploader_id)
            result["archive"].append({"observed_at": timestamp(snapshot.get("observed_at")), "threads": archived["threads"]})
    if "acquisition" in raw:
        evidence = raw["acquisition"]
        if not isinstance(evidence, dict):
            raise ValidationError("Comment acquisition evidence must be an object")
        clean = {}
        for key in ("root_scan_complete", "replies_complete", "creator_scan_complete", "default_preview_complete"):
            if key in evidence:
                if not isinstance(evidence[key], bool):
                    raise ValidationError("Comment completion evidence must be boolean")
                clean[key] = evidence[key]
        for key in ("total_count", "root_count", "observed_count"):
            value = evidence.get(key)
            if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 0):
                raise ValidationError("Comment counts must be observed nonnegative integers")
            if key in evidence:
                clean[key] = value
        for key in ("continuation", "notes", "sort_order"):
            if key in evidence:
                if not isinstance(evidence[key], str):
                    raise ValidationError("Comment traversal details must be strings")
                clean[key] = evidence[key]
        if evidence.get("observed_at"):
            clean["observed_at"] = timestamp(evidence["observed_at"], nullable=False)
        if "omitted_media" in evidence:
            omitted = evidence["omitted_media"]
            if not isinstance(omitted, list) or any(not isinstance(entry, (str, dict)) for entry in omitted):
                raise ValidationError("Omitted comment media must be a list of observed descriptions or objects")
            clean["omitted_media"] = deepcopy(omitted)
        result["acquisition"] = clean
    if scope in {"full", "uploader_selected"} and result["coverage"] == "complete":
        evidence = result.get("acquisition", {})
        if evidence.get("omitted_media"):
            raise ValidationError("Comments with omitted source media cannot be complete")
        if evidence.get("root_scan_complete") is not True:
            raise ValidationError("Complete comments require the full root scan")
        if scope == "full" and evidence.get("replies_complete") is not True:
            raise ValidationError("Full comments require every reply page")
        if scope == "uploader_selected" and (evidence.get("creator_scan_complete") is not True or evidence.get("default_preview_complete") is not True):
            raise ValidationError("Complete selected coverage requires verified creator participation scanning and captured default previews")
        if scope == "full" and evidence.get("total_count") is not None and evidence["total_count"] != len(seen):
            raise ValidationError("Observed comment count does not match the full source total")
        if scope == "uploader_selected" and any("selection" not in thread for thread in threads):
            raise ValidationError("A complete selected view requires a decision for every observed root")
    return result


def merge_threads(old, incoming):
    records, parents = {}, {}
    aliases = {alias: entry["id"] for entry in walk_comments(incoming) for alias in entry.get("aliases", [])}

    def collect(entries, parent=None):
        for entry in entries:
            identity = aliases.get(entry["id"], entry["id"])
            parent = aliases.get(parent, parent)
            previous = records.get(identity, {})
            value = {key: deepcopy(value) for key, value in entry.items() if key != "replies"}
            value["id"] = identity
            for key in ("created_at", "created_display", "reply_to_id", "reply_to_name"):
                if not value.get(key) and previous.get(key):
                    value[key] = previous[key]
            if previous.get("is_default_preview"):
                value["is_default_preview"] = True
            if not value.get("images") and previous.get("images"):
                value["images"] = deepcopy(previous["images"])
            records[identity] = {**previous, **value, "replies": []}
            parents[identity] = parent
            collect(entry["replies"], identity)

    collect(old)
    collect(incoming)
    result = []
    for identity, entry in records.items():
        parent = parents[identity]
        seen = {identity}
        ancestor = parent
        while ancestor is not None:
            if ancestor in seen or ancestor not in records:
                raise ValidationError("Comment merge introduced an invalid reply relationship")
            seen.add(ancestor)
            ancestor = parents[ancestor]
        if "parent_id" in entry:
            entry["parent_id"] = parent
            entry["root_id"] = next(value for value in seen if parents[value] is None)
        if parent is None:
            result.append(entry)
        else:
            records[parent]["replies"].append(entry)
    return result


def clean_ai_review(raw, item):
    if not isinstance(raw, dict) or raw.get("status") not in {"pending", "ready", "stale", "blocked"}:
        raise ValidationError("Invalid AI review status")
    if item["platform"] != "zhihu" or item["author"]["id"] != "GalAster":
        raise ValidationError("AI review is requested only for GalAster")
    result = {"status": raw["status"]}
    for key in ("source_body_hash", "generation_version", "required_generation_version", "summary", "interpretation", "critique", "error"):
        if key in raw:
            if not isinstance(raw[key], str):
                raise ValidationError("AI review fields must be strings")
            result[key] = raw[key]
    if raw.get("generated_at"):
        result["generated_at"] = timestamp(raw["generated_at"], nullable=False)
    if "references" in raw:
        result["references"] = clean_references(raw["references"])
    if "reuse" in raw:
        reuse = raw["reuse"]
        if not isinstance(reuse, dict) or reuse.get("basis") != "permission" or not reuse.get("source"):
            raise ValidationError("AI interpretation requires its recorded permission source")
        result["reuse"] = {"basis": "permission", "source": str(reuse["source"])}
    if raw["status"] == "ready":
        if any(not result.get(key, "").strip() for key in ("summary", "interpretation", "critique", "generation_version")) or not result.get("generated_at"):
            raise ValidationError("Ready AI review requires summary, interpretation, critique and generation metadata")
        if result.get("source_body_hash") != review_input_hash(item) or not review_original_ready(item):
            raise ValidationError("AI review does not match the complete current original")
    return result


def empty_item(raw, observed_at):
    identity, platform, kind, source_id, url, aliases = canonical_identity(raw)
    return {
        "id": identity, "platform": platform, "kind": kind, "source_id": source_id,
        "url": url, "author": {"id": "", "name": "", "url": ""}, "title": "",
        "question": None, "published_at": None, "edited_at": None,
        "first_seen_at": observed_at, "last_checked_at": observed_at,
        "version": 1, "content_hash": "", "status": {key: "missing" for key in COMPONENTS},
        "body": {"format": "html", "html": "", "text": ""}, "images": [], "references": [],
        "video": None, "comments": {"threads": [], "coverage": "not_checked"},
        "reuse": {"basis": "metadata_only", "source": ""}, "change_kind": "new",
        "aliases": aliases, "attempts": {}, "deliveries": [], "stale_components": [],
    }


def component_has_data(item, component):
    if component == "metadata":
        return all((item["title"], item["author"]["id"], item["author"]["name"], item["published_at"]))
    if component == "body":
        return bool(item["body"]["text"].strip())
    if component == "images":
        return bool(item["images"])
    if component == "comments":
        return bool(item["comments"]["threads"])
    if component == "video":
        return item["video"] is not None
    return False


def validate_item(item, *, public=False):
    reject_secrets(item)
    missing = set(PUBLIC_KEYS[:22]) - set(item)
    if missing:
        raise ValidationError(f"Missing item fields: {', '.join(sorted(missing))}")
    canonical_identity(item)
    author = clean_author(item["author"], item["platform"])
    if author != item["author"]:
        raise ValidationError("Author data is not canonical")
    if item["question"] is not None:
        question = item["question"]
        if not isinstance(question, dict) or not str(question.get("id", "")).isdigit() or not isinstance(question.get("title"), str):
            raise ValidationError("Invalid question metadata")
        question_url = safe_url(question.get("url"), platform="zhihu")
        if question_url != f"https://www.zhihu.com/question/{question['id']}":
            raise ValidationError("Question URL and ID disagree")
    if item["reuse"].get("basis") not in REUSE_BASES:
        raise ValidationError("Unknown reuse basis")
    if item["reuse"]["basis"] != "metadata_only" and not item["reuse"].get("source"):
        raise ValidationError("Authorized reuse requires a provenance or permission source")
    has_protected = any(component_has_data(item, key) for key in PROTECTED) or bool(item["body"]["html"])
    if has_protected and item["reuse"]["basis"] == "metadata_only":
        raise ValidationError("Full body, original images, and comment text require explicit reuse authorization")
    clean_body(item["body"])
    clean_images(item["images"])
    clean_references(item["references"])
    clean_comments(item["comments"], item["platform"], item["author"]["id"])
    if "ai_review" in item:
        clean_ai_review(item["ai_review"], item)
    if item["video"]:
        video = clean_video(item["video"])
        if video != item["video"]:
            raise ValidationError("Video metadata or embed URL is not canonical")
        if item["platform"] != "bilibili":
            raise ValidationError("Only Bilibili video embeds are supported")
    for key in ("published_at", "edited_at", "first_seen_at", "last_checked_at"):
        timestamp(item[key], nullable=key in {"published_at", "edited_at"})
    if item["published_at"] and item["edited_at"] and time_value(item["edited_at"]) < time_value(item["published_at"]):
        raise ValidationError("Edit time precedes publication time")
    if not isinstance(item["version"], int) or isinstance(item["version"], bool) or item["version"] < 1:
        raise ValidationError("Item version must be a positive integer")
    if item["change_kind"] not in {"new", "edited", "supplement", "unchanged"}:
        raise ValidationError("Invalid change kind")
    if set(item["status"]) != set(COMPONENTS):
        raise ValidationError("Every component needs an explicit status")
    for component, status in item["status"].items():
        if status not in STATUSES:
            raise ValidationError(f"Invalid component status: {component}")
        if status == "ready" and not component_has_data(item, component):
            raise ValidationError(f"Component marked ready without data: {component}")
        if status == "not_applicable" and component_has_data(item, component) and not (component == "comments" and item["comments"].get("scope") == "not_requested"):
            raise ValidationError(f"Present component marked not applicable: {component}")
    if item["status"]["comments"] == "ready" and item["comments"]["coverage"] != "complete":
        raise ValidationError("Ready comments require complete declared coverage")
    if item["content_hash"] != content_hash(item):
        raise ValidationError("Item content hash does not match its canonical data")
    if public and any(key in item for key in ("summary", "media_file", "download_url", "cookies")):
        raise ValidationError("Unsupported or private fields in public item")


def merge_item(existing, raw, observed_at):
    reject_secrets(raw)
    if "summary" in raw or "media_file" in raw or "download_url" in raw:
        raise ValidationError("Summaries and downloaded videos are not original content for this reader")
    observed_at = timestamp(observed_at, nullable=False)
    base = empty_item(raw, observed_at)
    item = deepcopy(existing) if existing else base
    old = deepcopy(item)
    supplied_status = raw.get("status", {})
    if set(supplied_status) - set(COMPONENTS) or any(value not in STATUSES for value in supplied_status.values()):
        raise ValidationError("Invalid component status patch")
    source_edit = timestamp(raw.get("edited_at"))
    stale = bool(existing and time_value(observed_at) < time_value(existing["last_checked_at"]))
    if existing and source_edit and existing["edited_at"]:
        stale = stale or time_value(source_edit) < time_value(existing["edited_at"])
    item.update({key: base[key] for key in ("id", "platform", "kind", "source_id", "url")})
    item["aliases"] = sorted(set(item.get("aliases", []) + base["aliases"] + ([old["id"]] if old["id"] != item["id"] else [])))
    if time_value(observed_at) > time_value(item["last_checked_at"]):
        item["last_checked_at"] = observed_at
    if "author" in raw:
        author = clean_author(raw["author"], item["platform"])
        for key, value in author.items():
            if value and (not stale or not item["author"][key]):
                item["author"][key] = value
    for key in ("title", "title_basis", "related_item_id"):
        if raw.get(key) and (not stale or not item.get(key)):
            item[key] = str(raw[key])
    for key in ("published_at", "edited_at"):
        if raw.get(key) and (not stale or not item[key]):
            item[key] = timestamp(raw[key])
    if "question" in raw and raw["question"]:
        question = raw["question"]
        value = {"id": str(question.get("id", "")), "title": str(question.get("title", "")), "url": safe_url(question.get("url"), platform="zhihu")}
        if not stale or not item["question"]:
            item["question"] = value
    if item["platform"] == "zhihu" and item["kind"] == "answer" and not item["question"]:
        question_id = re.search(r"/question/(\d+)/", item["url"]).group(1)
        item["question"] = {"id": question_id, "title": item["title"], "url": f"https://www.zhihu.com/question/{question_id}"}
    incoming_reuse = raw.get("reuse", {"basis": "metadata_only", "source": ""})
    if incoming_reuse.get("basis") not in REUSE_BASES:
        raise ValidationError("Invalid reuse basis")
    protected_supplied = bool((raw.get("body") or {}).get("text") or (raw.get("body") or {}).get("html") or raw.get("images") or (raw.get("comments") or {}).get("threads"))
    if protected_supplied and (incoming_reuse["basis"] == "metadata_only" or not incoming_reuse.get("source")):
        raise ValidationError("Each protected-content import requires its own explicit reuse provenance")
    original_supplied = bool(raw.get("body") or raw.get("images"))
    if incoming_reuse["basis"] != "metadata_only" and (not stale or item["reuse"]["basis"] == "metadata_only") and (original_supplied or item["reuse"]["basis"] == "metadata_only"):
        item["reuse"] = {"basis": incoming_reuse["basis"], "source": str(incoming_reuse.get("source", ""))}
    accepted = set()
    for component, cleaner in (("body", clean_body), ("images", clean_images)):
        if component not in raw:
            continue
        value = cleaner(raw[component])
        has_value = bool(value["text"].strip() or value["html"].strip()) if component == "body" else bool(value)
        if not has_value:
            if raw.get(component + "_mode") == "replace" and supplied_status.get(component) == "not_applicable" and not stale:
                item[component] = value
                item["status"][component] = "not_applicable"
                accepted.add(component)
            continue
        complete_before = item["status"][component] == "ready"
        incoming_status = supplied_status.get(component, "ready")
        if complete_before and (incoming_status != "ready" or stale):
            continue
        item[component] = value
        item["status"][component] = incoming_status
        accepted.add(component)
    if "references" in raw:
        refs = clean_references(raw["references"])
        mode = raw.get("references_mode", "merge")
        if mode not in {"merge", "replace"}:
            raise ValidationError("Invalid references merge mode")
        item["references"] = refs if mode == "replace" and not stale else clean_references(item["references"] + refs)
    if raw.get("video") or (item["kind"] == "video" and BVID.fullmatch(item["source_id"])):
        video_raw = deepcopy(raw.get("video") or {"bvid": item["source_id"]})
        if item["video"] and item["video"]["bvid"] == video_raw["bvid"]:
            video_raw = {**item["video"], **video_raw}
            video_raw.pop("embed_url", None)
        item["video"] = clean_video(video_raw)
        item["status"]["video"] = "ready"
        accepted.add("video")
    if "comments" in raw:
        comments = clean_comments(raw["comments"], item["platform"], item["author"]["id"])
        if not stale and comments["coverage"] == "complete" and comments.get("scope") in {"full", "uploader_selected"}:
            previous_nodes = {entry["id"]: entry for entry in walk_comments(item["comments"]["threads"])}
            for entry in walk_comments(comments["threads"]):
                if any(previous_nodes.get(identity, {}).get("is_default_preview") for identity in [entry["id"]] + entry.get("aliases", [])):
                    entry["is_default_preview"] = True
            incoming_ids = {entry["id"] for entry in walk_comments(comments["threads"])}
            incoming_aliases = {alias for entry in walk_comments(comments["threads"]) for alias in entry.get("aliases", [])}
            old_ids = {entry["id"] for entry in walk_comments(item["comments"]["threads"])}
            all_replies = comments.get("scope") == "full" or comments.get("acquisition", {}).get("replies_complete") is True
            root_ids = {entry["id"] for entry in comments["threads"]}
            remaining = [] if all_replies else [entry for entry in item["comments"]["threads"] if entry["id"] in root_ids or entry["id"] in incoming_aliases]
            retired = old_ids - incoming_ids - incoming_aliases if all_replies else {entry["id"] for entry in item["comments"]["threads"] if entry not in remaining}
            if retired:
                snapshot = {"observed_at": item["comments"].get("acquisition", {}).get("observed_at"), "threads": deepcopy(item["comments"]["threads"])}
                archive = item["comments"].setdefault("archive", [])
                if snapshot not in archive:
                    archive.append(snapshot)
            item["comments"]["threads"] = remaining
        if comments["threads"]:
            item["comments"]["threads"] = merge_threads(comments["threads"], item["comments"]["threads"]) if stale else merge_threads(item["comments"]["threads"], comments["threads"])
            accepted.add("comments")
        if not stale and comments["coverage"] != "not_checked":
            item["comments"]["coverage"] = comments["coverage"]
        if not stale:
            item["comments"].update({key: deepcopy(value) for key, value in comments.items() if key not in {"threads", "coverage"}})
        if item["comments"]["threads"]:
            item["status"]["comments"] = "ready" if item["comments"]["coverage"] == "complete" else "partial"
        elif item["comments"]["coverage"] == "complete":
            item["status"]["comments"] = "not_applicable"
        elif item["comments"]["coverage"] == "partial":
            item["status"]["comments"] = "partial"
    item["status"]["metadata"] = "ready" if component_has_data(item, "metadata") else "partial"
    if not item["video"] and item["kind"] != "video":
        item["status"]["video"] = "not_applicable"
    for component, value in supplied_status.items():
        if component in accepted or component == "metadata":
            continue
        if value == "ready" and not component_has_data(item, component):
            raise ValidationError(f"Ready status has no matching content: {component}")
        if item["status"][component] == "ready" and value != "ready":
            continue
        if component_has_data(item, component) and value in {"missing", "blocked", "not_applicable"}:
            continue
        item["status"][component] = value
    newer_edit = bool(existing and source_edit and (not old["edited_at"] or time_value(source_edit) > time_value(old["edited_at"])) and not stale)
    stale_components = set(item.get("stale_components", []))
    if newer_edit:
        for component in ("body", "images"):
            if component not in accepted and component_has_data(item, component):
                stale_components.add(component)
                item["status"][component] = "partial"
    stale_components.difference_update(accepted)
    item["stale_components"] = sorted(stale_components)
    if "ai_review" in raw and (not stale or not item.get("ai_review")):
        review = clean_ai_review(raw["ai_review"], item)
        if review["status"] == "ready" and not review.get("reuse"):
            raise ValidationError("Each ready AI review import needs its analysis permission source")
        item["ai_review"] = review
    if item.get("ai_review", {}).get("status") == "ready" and (
        item["ai_review"].get("source_body_hash") != review_input_hash(item)
        or not review_original_ready(item)
    ):
        item["ai_review"]["status"] = "stale"
    for component, attempt in raw.get("attempts", {}).items():
        if component not in COMPONENTS or not isinstance(attempt, dict):
            raise ValidationError("Invalid component attempt")
        attempt_status = attempt.get("status")
        if attempt_status not in {"ready", "partial", "blocked", "failed"}:
            raise ValidationError("Attempt status must be ready, partial, blocked, or failed")
        clean = {"at": timestamp(attempt.get("at", observed_at), nullable=False), "status": attempt_status, "error": str(attempt.get("error", ""))}
        history = item["attempts"].setdefault(component, [])
        if clean not in history:
            history.append(clean)
    item["content_hash"] = content_hash(item)
    if not existing:
        change = "new"
    else:
        edited = newer_edit
        for key in ("title", "question", "body", "images"):
            old_value = old[key]
            if key == "body":
                meaningful_old = bool(old_value["text"])
            else:
                meaningful_old = bool(old_value)
            if meaningful_old and item[key] != old_value:
                if key != "title" or old.get("title_basis") != "editorial_label":
                    edited = True
        changed = item["content_hash"] != old["content_hash"] or item["comments"] != old["comments"] or item.get("ai_review") != old.get("ai_review")
        change = "edited" if edited else ("supplement" if changed else "unchanged")
        if change != "unchanged":
            item["version"] = old["version"] + 1
    item["change_kind"] = change
    validate_item(item)
    return item, change


def new_state():
    return {"schema_version": SCHEMA_VERSION, "updated_at": utc_now(), "items": {}, "runs": [], "publications": []}


def ingest_document(state, document, now=None, sources=None):
    reject_secrets(document)
    if not isinstance(document, dict) or document.get("schema_version", 1) != SCHEMA_VERSION:
        raise ValidationError("Unsupported ingest schema")
    if not isinstance(document.get("items"), list):
        raise ValidationError("Ingest document must have an items array")
    result = apply_source_policies(state, sources) if sources is not None else deepcopy(state)
    now = timestamp(now or utc_now(), nullable=False)
    run_input = deepcopy(document.get("run", {}))
    run_id = str(run_input.get("id") or "ingest-" + stable_hash(document)[:16])
    previous_run = next((entry for entry in result["runs"] if entry["id"] == run_id), None)
    observed_at = timestamp(run_input.get("finished_at") or (previous_run or {}).get("finished_at") or now, nullable=False)
    previous_discoveries = discovered_ids_for_run(state, previous_run) if previous_run else []
    new_discoveries = []
    counts = {"new": 0, "edited": 0, "supplement": 0, "unchanged": 0}
    for raw in document["items"]:
        identity, _, _, _, _, aliases = canonical_identity(raw)
        candidates = set([identity] + aliases)
        matches = [key for key, value in result["items"].items() if key in candidates or candidates.intersection(value.get("aliases", []))]
        if len(matches) > 1:
            raise ValidationError("Ambiguous duplicate identities; reconcile the conflicting aliases first")
        existing = result["items"].get(matches[0]) if matches else None
        review_only = run_input.get("activity") == "ai_review"
        if review_only and (existing is None or set(raw) - {"id", "platform", "kind", "source_id", "url", "author", "ai_review"}):
            raise ValidationError("AI-only runs may supplement reviews of existing items, without source observations")
        item_observed_at = existing["last_checked_at"] if review_only else timestamp(raw.get("observed_at", observed_at), nullable=False)
        if not review_only and time_value(item_observed_at) > time_value(observed_at):
            raise ValidationError("An item observation cannot follow its run finished_at")
        item, change = merge_item(existing, raw, item_observed_at)
        if sources is not None:
            apply_item_policy(item, sources)
        if matches and matches[0] != item["id"]:
            del result["items"][matches[0]]
        result["items"][item["id"]] = item
        if existing is None:
            new_discoveries.append(item["id"])
        counts[change] += 1
    status = run_input.get("status", "partial")
    if status not in {"complete", "partial", "blocked", "failed"}:
        raise ValidationError("Invalid run status")
    coverage = deepcopy(run_input.get("coverage", {}))
    coverage.setdefault("window_start", None)
    coverage.setdefault("window_end", observed_at)
    coverage.setdefault("reached_boundary", False)
    coverage.setdefault("notes", "Only supplied records were ingested; source coverage is not inferred.")
    for key in ("window_start", "window_end"):
        coverage[key] = timestamp(coverage[key])
    if status == "complete" and (not coverage["reached_boundary"] or not coverage["window_start"]):
        raise ValidationError("Complete runs require an explicit checked boundary and window start")
    run = {
        "id": run_id, "source_id": str(run_input.get("source_id", "manual")),
        "started_at": timestamp(run_input.get("started_at") or (previous_run or {}).get("started_at") or observed_at, nullable=False),
        "finished_at": observed_at, "status": status, "coverage": coverage,
        "counts": counts, "input_digest": stable_hash(document),
    }
    activity = run_input.get("activity", (previous_run or {}).get("activity", "source_collection"))
    if activity not in {"source_collection", "ai_review"}:
        raise ValidationError("Invalid run activity")
    if previous_run and activity != previous_run.get("activity", "source_collection"):
        raise ValidationError("A replay cannot change its run activity")
    if activity == "ai_review" and (run_input.get("purpose") != "supplement" or status == "complete"):
        raise ValidationError("AI review work must remain a supplement without source coverage claims")
    if "activity" in run_input or activity != "source_collection":
        run["activity"] = activity
    if previous_run:
        run["started_at"] = min((run["started_at"], previous_run["started_at"]), key=time_value)
    purpose = run_input.get("purpose", run_purpose(previous_run or run))
    collection_id = run_input.get("collection_id", run_collection_id(previous_run or run))
    if previous_run and (purpose != run_purpose(previous_run) or collection_id != run_collection_id(previous_run)):
        raise ValidationError("A replay cannot change its run purpose or collection ID; use a new run ID")
    run.update({"purpose": purpose, "collection_id": collection_id, "discovered_item_ids": sorted(set(previous_discoveries + new_discoveries))})
    validate_collection_run(run)
    if previous_run and previous_run.get("input_digest") == run["input_digest"]:
        run = previous_run
    elif previous_run and previous_run["status"] == "complete" and status != "complete":
        run["status"] = "complete"
        run["coverage"] = previous_run["coverage"]
    result["runs"] = [entry for entry in result["runs"] if entry["id"] != run_id] + [run]
    if result != state:
        result["updated_at"] = now
    return result, counts


def validate_state(state):
    reject_secrets(state)
    if state.get("schema_version") != SCHEMA_VERSION or not isinstance(state.get("items"), dict) or not isinstance(state.get("runs"), list):
        raise ValidationError("Invalid canonical state envelope")
    timestamp(state.get("updated_at"), nullable=False)
    for identity, item in state["items"].items():
        if identity != item["id"]:
            raise ValidationError("State map key disagrees with item ID")
        validate_item(item)
    for run in state["runs"]:
        validate_collection_run(run)
        if run.get("status") == "complete" and not run.get("coverage", {}).get("reached_boundary"):
            raise ValidationError("Run falsely claims complete coverage")


def public_feed(state, sources):
    validate_state(state)
    items = []
    for item in apply_source_policies(state, sources)["items"].values():
        exported = {key: deepcopy(item[key]) for key in PUBLIC_KEYS if key in item}
        comments = exported["comments"]
        comments.pop("archive", None)
        comments["threads"] = selected_threads(comments["threads"], comments.get("scope"))
        if comments.get("scope") == "not_requested":
            comments["coverage"] = "not_checked"
        if not comments["threads"] and exported["status"]["comments"] == "ready":
            exported["status"]["comments"] = "not_applicable"
        if exported.get("ai_review", {}).get("status") != "ready":
            exported.pop("ai_review", None)
        elif "ai_review" in exported:
            exported["ai_review"].pop("reuse", None)
        validate_item(exported, public=True)
        items.append(exported)
    items.sort(key=lambda item: time_value(item["published_at"] or item["first_seen_at"]), reverse=True)
    runs = [{key: deepcopy(value) for key, value in run.items() if key != "input_digest"} for run in state["runs"]]
    return {"schema_version": SCHEMA_VERSION, "updated_at": state["updated_at"], "items": items, "runs": runs, "sources": deepcopy(sources), "tide": tide_view(state, sources), "authors": author_directory(state, sources)}


def walk_comments(threads):
    for thread in threads:
        yield thread
        yield from walk_comments(thread["replies"])


def validate_feed(feed):
    reject_secrets(feed)
    if feed.get("schema_version") != SCHEMA_VERSION or not isinstance(feed.get("items"), list):
        raise ValidationError("Invalid public feed envelope")
    if not isinstance(feed.get("runs"), list) or not isinstance(feed.get("sources"), list):
        raise ValidationError("Public feed requires runs and sources arrays")
    timestamp(feed.get("updated_at"), nullable=False)
    seen = set()
    for item in feed["items"]:
        if item["id"] in seen:
            raise ValidationError("Duplicate ID in public feed")
        seen.add(item["id"])
        validate_item(item, public=True)
    if "tide" in feed:
        validate_tide(feed["tide"], feed["items"])
    if "authors" in feed:
        if not isinstance(feed["authors"], list):
            raise ValidationError("Public author directory must be an array")
        author_ids = set()
        for author in feed["authors"]:
            platform = author.get("platform")
            if platform not in {"bilibili", "zhihu"}:
                raise ValidationError("Invalid author platform")
            clean = clean_author(author, platform)
            identity = (platform, clean["id"])
            if not clean["id"] or not clean["name"] or identity in author_ids:
                raise ValidationError("Author directory IDs must be nonempty and unique per platform")
            author_ids.add(identity)

