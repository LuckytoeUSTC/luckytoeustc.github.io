"""Stable collection membership for Tide, independent of reads and delivery."""

from __future__ import annotations

from datetime import datetime, timezone
import re

from .safety import ValidationError, safe_url


PURPOSES = {"discovery", "supplement", "bootstrap"}
TIDE_STATUSES = {"complete", "partial", "blocked", "failed", "not_collected"}


def instant(value):
    if not isinstance(value, str):
        raise ValidationError("Collection timestamps must be timezone-aware strings")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError("Invalid collection timestamp") from exc
    if result.tzinfo is None:
        raise ValidationError("Collection timestamps must include a timezone")
    return result.astimezone(timezone.utc)


def collection_id_at(value):
    return "collection-" + instant(value).strftime("%Y%m%dT%H%M%SZ")


def run_purpose(run):
    purpose = run.get("purpose")
    if purpose is None:
        bootstrap = str(run.get("source_id", "")).startswith("legacy:") or str(run.get("id", "")).startswith("legacy-")
        purpose = "bootstrap" if bootstrap else "discovery"
    if purpose not in PURPOSES:
        raise ValidationError("Run purpose must be discovery, supplement, or bootstrap")
    return purpose


def run_collection_id(run):
    identity = run.get("collection_id")
    if identity is None:
        identity = collection_id_at(run.get("started_at") or run["finished_at"])
    if not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,159}", identity):
        raise ValidationError("Invalid collection ID")
    return identity


def item_matches_source(item, source_id):
    if source_id == "bilibili:following":
        return item["platform"] == "bilibili"
    match = re.fullmatch(r"zhihu:([^:]+):(answers|posts)", source_id)
    if match:
        kind = "answer" if match.group(2) == "answers" else "article"
        return item["platform"] == "zhihu" and item["author"]["id"] == match.group(1) and item["kind"] == kind
    return True


def resolve_item_ids(state, identities):
    canonical = {}
    for identity, item in state["items"].items():
        canonical[identity] = identity
        for alias in item.get("aliases", []):
            canonical[alias] = identity
    return sorted({canonical[identity] for identity in identities if identity in canonical})


def discovered_ids_for_run(state, run):
    if "discovered_item_ids" in run:
        values = run["discovered_item_ids"]
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
            raise ValidationError("Run discovered_item_ids must be an array of stable IDs")
        return resolve_item_ids(state, values)
    observed_at = instant(run["finished_at"])
    source_id = str(run.get("source_id", "manual"))
    return sorted(
        identity for identity, item in state["items"].items()
        if instant(item["first_seen_at"]) == observed_at
        and item_matches_source(item, source_id)
    )


def tide_view(state, sources):
    expected_sources = {source["id"] for source in sources if source.get("enabled", True)}
    groups = {}
    for run in state["runs"]:
        if run_purpose(run) != "discovery":
            continue
        groups.setdefault(run_collection_id(run), []).append(run)
    if not groups:
        return {
            "collection_id": None, "started_at": None, "finished_at": None,
            "item_ids": [], "run_ids": [], "source_ids": [],
            "status": "not_collected", "coverage_complete": False,
            "missing_source_ids": sorted(expected_sources),
        }

    def start(runs):
        return min(instant(run.get("started_at") or run["finished_at"]) for run in runs)

    identity, runs = max(groups.items(), key=lambda entry: (start(entry[1]), entry[0]))
    source_ids = {str(run.get("source_id", "manual")) for run in runs}
    missing = expected_sources - source_ids
    statuses = {run["status"] for run in runs}
    complete = not missing and all(run["status"] == "complete" and run.get("coverage", {}).get("reached_boundary") for run in runs)
    if complete:
        status = "complete"
    elif statuses == {"failed"}:
        status = "failed"
    elif statuses.issubset({"failed", "blocked"}):
        status = "blocked"
    else:
        status = "partial"
    identities = {item_id for run in runs for item_id in discovered_ids_for_run(state, run)}
    return {
        "collection_id": identity,
        "started_at": start(runs).isoformat(timespec="seconds"),
        "finished_at": max(instant(run["finished_at"]) for run in runs).isoformat(timespec="seconds"),
        "item_ids": sorted(identities), "run_ids": sorted(run["id"] for run in runs),
        "source_ids": sorted(source_ids), "status": status,
        "coverage_complete": complete, "missing_source_ids": sorted(missing),
    }


def author_directory(state, sources):
    authors = {}
    for source in sources:
        author = source.get("author")
        if author and author.get("id") and author.get("name"):
            platform = source["platform"]
            authors[(platform, str(author["id"]))] = {
                "id": str(author["id"]), "name": str(author["name"]), "platform": platform,
                "url": safe_url(author["url"], platform=platform) if author.get("url") else "",
            }
    for item in sorted(state["items"].values(), key=lambda value: instant(value["last_checked_at"])):
        author = item["author"]
        if author["id"] and author["name"]:
            authors[(item["platform"], author["id"])] = {**author, "platform": item["platform"]}
    return [authors[key] for key in sorted(authors)]


def validate_collection_run(run):
    run_purpose(run)
    run_collection_id(run)
    if "discovered_item_ids" in run:
        values = run["discovered_item_ids"]
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values) or len(values) != len(set(values)):
            raise ValidationError("Run discovered_item_ids must contain unique stable IDs")


def validate_tide(tide, items):
    required = {"collection_id", "started_at", "finished_at", "item_ids", "run_ids", "source_ids", "status", "coverage_complete", "missing_source_ids"}
    if not isinstance(tide, dict) or not required.issubset(tide):
        raise ValidationError("Incomplete Tide envelope")
    if tide["status"] not in TIDE_STATUSES or not isinstance(tide["coverage_complete"], bool):
        raise ValidationError("Invalid Tide coverage status")
    for key in ("item_ids", "run_ids", "source_ids", "missing_source_ids"):
        values = tide[key]
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values) or len(values) != len(set(values)):
            raise ValidationError(f"Tide {key} must contain unique IDs")
    if not set(tide["item_ids"]).issubset({item["id"] for item in items}):
        raise ValidationError("Tide contains an ID absent from Stream")
    if tide["collection_id"] is None:
        if tide["status"] != "not_collected" or tide["item_ids"] or tide["run_ids"] or tide["started_at"] or tide["finished_at"]:
            raise ValidationError("An uncollected Tide must be empty")
    else:
        run_collection_id(tide)
        if instant(tide["finished_at"]) < instant(tide["started_at"]):
            raise ValidationError("Tide finish precedes its start")
    if tide["coverage_complete"] != (tide["status"] == "complete"):
        raise ValidationError("Tide complete status disagrees with coverage")

