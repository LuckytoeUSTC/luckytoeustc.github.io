# BiZhiProof Tool

A lightweight, manually refreshed creator reader for Bilibili and Zhihu. The
website uses plain HTML, CSS, and JavaScript. The durable update ledger and offline
build tools use Python's standard library.

## Live reader

The public reader is deployed under `https://luckytoeustc.github.io/bizhi/`.
Project source lives in `bizhi-project/` in the same repository. The existing
personal homepage has its own files outside these directories.

## What it does

- Search and filter one timeline by platform, creator, content type, and availability.
- Display supplied original text, question titles, references, images, and
  uploader-involved discussion threads with source attribution.
- Embed the official Bilibili player on demand. There is no video download branch.
- Track discovery, component completeness, content versions, source coverage, and
  successful publication separately.
- Retry missing parts while deduplicating stable source identifiers.
- Preserve repository-backed history across devices and ChatGPT conversations.

## Everyday use

Ask the installed `bizhi-follow` skill to follow up, inspect status, supplement a
specific item, or publish prepared updates. The skill reads this project's current
configuration and ledger instead of regenerating an application each time.

Skill: <https://chatgpt.com/skills?skill_id=6b0d834e0f448191a49d22216876c410>.

The website's refresh control reloads published data. Source collection runs in an
explicit ChatGPT task with access to the source websites. The static page cannot
borrow login sessions from another browser tab. There is no unattended monitor or
scheduled job configured by this project.

## Commands

Run from this project directory with Python 3.11 or newer:

```bash
python3 -m bizhiproof status --json
python3 -m bizhiproof plan --json
python3 -m bizhiproof ingest /absolute/path/to/intake.json
python3 -m bizhiproof validate
python3 -m bizhiproof build
python3 -m bizhiproof validate --public dist/data/feed.json
```

`browser-adapters/` contains read-only DOM metadata extraction functions. They must
run through the supported browser API after the active page is inspected. They
make no network requests, access no cookies, and do not extract article bodies.
The normalization helper accepts these observations without rewriting the engine.

## Record meaning

`metadata`, `body`, `images`, `comments`, and `video` have independent states.
An indexed title is not a saved article. An iframe URL is not a video backup.
Missing content remains visible and retryable; it is never filled with a generated
summary. A source window is complete only if its actual boundary was observed.

The public reader accepts user-provided or authorized original bodies. Its first
dataset includes metadata discovered from the configured sources and explicitly
marks unavailable originals. Do not infer a license from public website access.
See `docs/data-model.md` for the intake format and merge behavior.

## Publication

Build `dist/`, then update only `bizhi-project/` (source) and `bizhi/` (built output)
in the host repository. GitHub Pages already publishes `main` from the repository
root, so no additional hosted service, subscription, custom domain, or Actions
schedule is required.

`python3 tools/publication_manifest.py` produces the text-only tree entries for
the GitHub connector. It confines writes to the two existing project prefixes.
Use `--receipt-only` for the acknowledgement commit. The helper itself does not
contact GitHub or publish anything.

After deployment is visibly verified, record the exact feed that was served:

```bash
python3 -m bizhiproof mark-published \
  --feed dist/data/feed.json \
  --url https://luckytoeustc.github.io/bizhi/
```

Persist the updated ledger with an expected-head commit. Keep authentication
credentials and temporary browser captures out of both published directories.
