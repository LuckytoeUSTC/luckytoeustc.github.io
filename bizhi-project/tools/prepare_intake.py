"""Convert supported read-only browser metadata exports into intake batches."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


SOURCE_KEYS = {
    "bilibili": "bilibili:following",
    "galaster": "zhihu:GalAster:answers",
    "heluowu_answers": "zhihu:he-luo-wu:answers",
    "heluowu_posts": "zhihu:he-luo-wu:posts",
}


def iso_time(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Observation timestamps must specify a timezone")
    return parsed


def dynamic_id(url):
    if not url:
        return None
    parsed = urlsplit(url)
    if parsed.scheme != "https":
        return None
    if parsed.hostname == "t.bilibili.com":
        match = re.fullmatch(r"/(\d+)/?", parsed.path)
    elif parsed.hostname == "www.bilibili.com":
        match = re.fullmatch(r"/opus/(\d+)/?", parsed.path)
    else:
        match = None
    return match.group(1) if match else None


def convert(document, days=10):
    observed = iso_time(document["observed_at"])
    collection_id = document.get("collection_id") or "collection-" + observed.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    purpose = document.get("purpose", "discovery")
    cutoff = observed - timedelta(days=days)
    lookup = document.get("authors", {})
    batches = []
    unresolved = []
    for key, source_id in SOURCE_KEYS.items():
        if key not in document:
            continue
        incoming = document.get(key, [])
        if not isinstance(incoming, list):
            raise ValueError(f"{key} must contain an item list")
        items = []
        for index, raw in enumerate(incoming):
            if key == "bilibili":
                permalink = document.get("permalinks", {}).get(str(index), {})
                url = permalink.get("url") or raw.get("url")
                if not url:
                    unresolved.append({"source": source_id, "index": index, "reason": "permalink_missing"})
                    continue
                author = lookup.get(raw.get("author"), {})
                bvid_match = re.search(r"/video/(BV[0-9A-Za-z]{10})", url)
                if raw.get("repost"):
                    candidates = [permalink.get("url"), raw.get("url")]
                    event_url = next((candidate for candidate in candidates if dynamic_id(candidate)), None)
                    if not event_url:
                        unresolved.append({"source": source_id, "index": index, "reason": "repost_permalink_missing"})
                        continue
                    url = event_url
                    bvid_match = next((match for candidate in candidates if candidate for match in [re.search(r"/video/(BV[0-9A-Za-z]{10})", candidate)] if match), None)
                    kind = "repost"
                else:
                    kind = "video" if bvid_match else "text_post"
                title = raw.get("title")
                title_basis = "source_title" if title else "editorial_label"
                if not title:
                    title = "\u56fe\u6587\u52a8\u6001"
                if kind == "repost" and title_basis == "source_title":
                    title = "\u8f6c\u53d1\uff1a" + title
                    title_basis = "referenced_title"
                item = {
                    "platform": "bilibili", "kind": kind, "url": url,
                    "title": title, "title_basis": title_basis,
                    "author": {"id": str(author.get("id", "")), "name": raw.get("author") or "", "url": author.get("url", "")},
                    "reuse": {"basis": "metadata_only", "source": ""},
                }
                if kind == "repost":
                    item["source_id"] = dynamic_id(url)
                    if bvid_match:
                        item["video"] = {"bvid": bvid_match.group(1), "p": 1}
                        item["related_item_id"] = "bilibili:video:" + bvid_match.group(1)
                elif bvid_match:
                    item["source_id"] = bvid_match.group(1)
                    item["video"] = {"bvid": bvid_match.group(1), "p": 1}
                else:
                    match = re.search(r"/(?:opus/)?(\d+)(?:/|$)", urlsplit(url).path)
                    if not match:
                        raise ValueError("A Bilibili permalink does not contain a stable ID")
                    item["source_id"] = match.group(1)
                if permalink.get("published_at"):
                    item["published_at"] = permalink["published_at"]
                if permalink.get("related_item_id"):
                    item["related_item_id"] = permalink["related_item_id"]
                if not item["author"]["id"]:
                    item["status"] = {"metadata": "partial"}
            else:
                author_id = "GalAster" if key == "galaster" else "he-luo-wu"
                author_name = "\u9171\u7d2b\u541b" if key == "galaster" else "\u5c41\u5c41\u602a\u4ed6\u7238\u7238\u4e3b\u4eba"
                kind = "article" if key == "heluowu_posts" else "answer"
                url = raw["url"]
                match = re.search(r"/(?:answer|p)/(\d+)", urlsplit(url).path)
                if not match:
                    raise ValueError("A Zhihu URL does not identify an answer or article")
                item = {
                    "platform": "zhihu", "kind": kind, "source_id": match.group(1), "url": url,
                    "title": raw["title"],
                    "author": {"id": author_id, "name": author_name, "url": f"https://www.zhihu.com/people/{author_id}"},
                    "published_at": raw.get("published_at"),
                    "edited_at": raw.get("edited_at"),
                    "reuse": {"basis": "metadata_only", "source": ""},
                    "status": {"comments": "not_applicable"},
                }
                if item["edited_at"] == item["published_at"]:
                    item["edited_at"] = None
                if kind == "answer":
                    question = re.search(r"/question/(\d+)/answer/", urlsplit(url).path)
                    if not question:
                        raise ValueError("An answer URL does not identify its question")
                    item["question"] = {"id": question.group(1), "title": raw["title"], "url": f"https://www.zhihu.com/question/{question.group(1)}"}
                if item["published_at"] and iso_time(item["published_at"]) < cutoff:
                    continue
            items.append(item)
        coverage = document.get("source_coverage", {}).get(key, {})
        boundary = bool(coverage.get("reached_boundary", False))
        status = coverage.get("status", "complete" if boundary else "partial")
        if status not in {"complete", "partial", "failed", "blocked"}:
            raise ValueError("Source coverage status must be complete, partial, failed, or blocked")
        if status == "complete" and not boundary:
            raise ValueError("Complete source coverage needs an observed boundary")
        if status in {"failed", "blocked"} and boundary:
            raise ValueError("Failed or blocked source coverage cannot claim an observed boundary")
        notes = str(coverage.get("notes", "Metadata observed; full source-window coverage is not established."))
        source_missing = [entry for entry in unresolved if entry["source"] == source_id]
        if source_missing:
            boundary = False
            if status == "complete":
                status = "partial"
            notes += f" {len(source_missing)} card(s) need a permalink."
        run_prefix = "metadata" if purpose == "discovery" else purpose
        run_id = run_prefix + "-" + re.sub(r"[^0-9]", "", observed.isoformat())[:14] + "-" + key
        batches.append((key, {
            "schema_version": 1,
            "run": {
                "id": run_id, "source_id": source_id,
                "collection_id": collection_id, "purpose": purpose,
                "started_at": observed.isoformat(timespec="seconds"),
                "finished_at": observed.isoformat(timespec="seconds"),
                "status": status,
                "coverage": {"window_start": cutoff.isoformat(timespec="seconds"), "window_end": observed.isoformat(timespec="seconds"), "reached_boundary": boundary, "notes": notes},
            },
            "items": items,
        }))
    return batches, unresolved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--days", type=int, default=10)
    args = parser.parse_args()
    if not 1 <= args.days <= 365:
        parser.error("days must be between 1 and 365")
    document = json.loads(args.input.read_text(encoding="utf-8"))
    batches, unresolved = convert(document, args.days)
    args.output.mkdir(parents=True, exist_ok=True)
    written = []
    for key, batch in batches:
        path = args.output / (key + ".json")
        path.write_text(json.dumps(batch, ensure_ascii=True, indent=2) + "\n", encoding="ascii")
        written.append({"path": str(path), "items": len(batch["items"]), "coverage": batch["run"]["status"]})
    print(json.dumps({"batches": written, "unresolved": unresolved}, ensure_ascii=True))


if __name__ == "__main__":
    main()
