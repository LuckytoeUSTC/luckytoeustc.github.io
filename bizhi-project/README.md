# BiZhiProof Tool

A lightweight creator reader for Bilibili and Zhihu, updated through manual chat
tasks. The website uses plain HTML, CSS, and JavaScript. The durable update ledger
and offline build tools use Python's standard library.

## Live reader

The public reader is deployed under `https://luckytoeustc.github.io/bizhi/`.
Project source lives in `bizhi-project/` in the same repository. The existing
personal homepage has its own files outside these directories.

## Reader

A dark three-pane layout contains a fully expanded platform/author directory,
one chronological timeline, and the selected content. Interface controls are
English; author names and original material retain their source language.
Only the `B` and `Z` letter tiles are retained as navigation icons.

The footer spans the first two panes. Its switch defaults to `Tide`, the latest
collection batch's newly discovered items. Switching to `Stream` displays the
entire archive. Counts follow the selected mode; authors with zero items in that
mode are hidden, while the internal author inventory is preserved. A subtly
outlined text-only `Clean` button clears the browser's Tide view on double-click,
across every platform and author. Stream retains the full archive, and the selected Tide/Stream
mode stays unchanged. This does not delete or modify any canonical record or
published collection. The browser stores the Clean marker in `localStorage`, so
reloads and reopening retain it and other tabs of the same reader synchronize it.

After Clean, the entire `Last update:` text, relative age, and numeric time are
struck through. This lasts until loaded publication data contains a valid
discovery collection newer than the one recorded by Clean, from a later chat
`feed`. At least one real source run must be `complete` or `partial`; this does
not claim complete coverage of every source. A successful check with no new items
releases the strikeout and leaves Tide empty. All-failed/blocked attempts,
supplements, AI-only work, code-only publications, and publication receipts do
not release Clean. Retrying the cleaned batch is insufficient, while a newer
batch can qualify after a successful retry. A later failed attempt does not
restore the strikeout after Clean has been released. The current mode is retained
when new data loads. Empty Tide views are allowed, and their zero-count authors
stay hidden.

The latest observed source-check time is shown as a solid freshness dot,
`Last update: `, English elapsed time, and
a Beijing month-day/time including seconds, without the year. The dot is 19px
within the existing 19.6px text line, so it does not enlarge the line. It cools continuously from the
supplied warm color to its blue-gray endpoint over 30 days, without a glow.
Elapsed labels use whole minutes, hours, days, and weeks; at 30 days they become
exactly `more than 1 month`. Future times count as `just now`. No update indicator
appears without a valid acquisition/check time. Publication receipts and AI-only
review activity are excluded.
Original supplements update that time without changing Tide membership or
releasing the browser's Clean marker.

The footer age is recomputed every 30 seconds while the page is visible and again
when visibility resumes. This preserves the Clean strikeout, performs no data
request, and does not rerender the reader or player. The footer grows modestly
when its text wraps on narrow screens.

Only Timeline titles carry a tiny outlined monospace type label: `Post` for
text/image/repost content, `Video`, `Answer`, or `Article`. The reader has no
search, guides, status badges, provenance toolbar, or open-original links. An
unavailable body region displays only `Unaccessible`. The backend continues to
retain truthful coverage and completeness records.

Supplied or permitted original text, images, references, questions, and relevant
discussion threads use the reading pane. Discussions follow the original content
under a centered `Reviews` divider. Full-discussion creators retain every observed
comment; selected-discussion creators show meaningful uploader-participating floors
with their default preview replies. Names, source times, images, and reply context
remain visible. No comments are collected for unrequested creators.

GalAster originals receive a separate `AI Review` section with a main-idea summary,
interpretation, and critical evaluation. Each review is tied to the original
revision and its images/references; changed originals enqueue a new review and
hide outdated analysis. The review workflow is part of each manual acquisition,
not a background API service.

Official Bilibili players load
on demand with autoplay and danmaku requested off. The provider's actual danmaku
control must be checked separately; the current live test did not honor the
requested setting. There is no video download branch.

## Everyday use

Ask the installed `bizhi-follow` skill to use `feed`, `status`, `seek`, or `launch`.
Chinese requests remain supported in conversation. The skill reads this project's
current configuration and ledger instead of regenerating the application.

| Module | Purpose |
| --- | --- |
| `feed` | Check configured sources and publish permitted updates. |
| `status` | Inspect saved coverage, gaps, and publication evidence. |
| `seek` | Revisit a selected entry or pending material. |
| `launch` | Build, verify, publish, and acknowledge prepared data. |

Skill: <https://chatgpt.com/skills?skill_id=6b0d834e0f448191a49d22216876c410>.

The static website loads published data on startup. Its local `Clean` action
replaces the former reload control; there is no webpage Feed button or dedicated
data-reload action. Reopen or reload the page to load a later publication. Source
collection remains the chat `feed` module and runs in an explicit ChatGPT task
with access to the source websites. The static page cannot
borrow login sessions from another browser tab. There is no unattended monitor or
scheduled job configured by this project.

## Commands

Run from this project directory with Python 3.11 or newer:

```bash
python3 -m bizhiproof status --json
python3 -m bizhiproof plan --mode feed --json
python3 -m bizhiproof plan --mode seek --item-id PLATFORM_CONTENT_ID --json
python3 -m bizhiproof ingest /absolute/path/to/intake.json
python3 -m bizhiproof build --output dist
```

Choose the plan for the requested module; these are command examples, not a list
to run for every request. Feed includes discovery and recent discussion rechecks.
Seek targets saved gaps, or the explicitly selected IDs even when already ready,
and includes no discovery sources or general discussion-refresh queue. Launch
builds already prepared data. Build validates the canonical state and public
payload and returns that result plus the exact feed SHA-256. The standalone
`validate` and `validate --public <feed.json>` commands remain diagnostic tools.

`browser-adapters/` contains separate read-only DOM collectors for list metadata
and authorized originals. Run them through the supported browser API after
inspecting the active page. They make no network requests and access no cookies
or hidden application state. `tools/prepare_intake.py` normalizes discovery data;
`tools/prepare_originals.py` prepares supplements from verified original pages.
See `browser-adapters/README.md` before choosing a collector.

```bash
python3 -m bizhiproof apply-policies
python3 tools/prepare_comments.py --input /absolute/path/to/comments.json --output /absolute/path/to/comment-intake
python3 tools/prepare_ai_reviews.py --input /absolute/path/to/reviews.json --output /absolute/path/to/review-intake
```

Ingest each generated source batch using the regular ingest command. Inspect the
normalizers' preparation reports first; reports are not intake batches. Comment
selection and collection completeness are independent. The AI review draft must
include the fingerprint of the source revision that was analyzed. Plan/status
show pending or stale reviews as well as requested discussion work.
The separate `discussion_refresh` list is for `plan --mode feed`: revisit requested creators'
recent discussions within the ten-day lookback even when the previous snapshot
was complete, since replies can change without an original-body edit. It does
not downgrade saved comments or require another source visit during `launch`.
Omitted comment media is retained as acquisition evidence and keeps coverage partial.

## Record meaning

`metadata`, `body`, `images`, `comments`, and `video` have independent states.
An indexed title is not a saved article. An iframe URL is not a video backup.
Missing content remains retryable; the minimal UI displays `Unaccessible` while
the ledger retains detailed reasons. A source window is complete only if its
actual boundary was observed. Canonical Tide membership is independent of reading
or delivery status; edits and supplements do not create new entries. Clean only
masks the browser-visible Tide and leaves that canonical membership intact.

The public reader accepts user-provided or authorized original bodies.
Original-body supplements retain the same item IDs and acquisition batches;
they do not count as newly discovered content.
`config/creator-permissions.json` records the user's November 30, 2026 report of
creator grants for copying public creator-owned content for personal reading.
Match verified creator identities and cite the grant on each authorized import;
pending identities and third-party content are not automatically covered. These
grants do not change the following scope or the external-player video policy.
The December 2 supplemental grants cover all comments under five specific
creators and AI interpretation of GalAster. The exact resolved IDs, grant scopes,
and per-author collection modes are stored in the same registry and sources.
See `docs/data-model.md` for the intake format, permission usage, and merge behavior.

## Publication

Read a single remote head and complete recursive tree first. Reuse local files
whose Git blob SHAs match that snapshot, and fetch only missing or changed files.
Build once, then update only `bizhi-project/` (source) and `bizhi/` (built output)
in the host repository. GitHub Pages already publishes `main` from the repository
root, so no additional hosted service, subscription, custom domain, or Actions
schedule is required.
Build refuses a complete, available GalAster original whose required AI Review
is pending, stale, or blocked, and lists the item IDs plus the review preparation
command. Incomplete originals do not block publication of other ready material.

The existing manifest tool now provides small metadata and delta outputs:

```bash
python3 tools/publication_manifest.py --mode index --output dist
python3 tools/publication_manifest.py --mode plan --output dist --base-tree /absolute/path/to/remote-tree.json
```

Index lists exact Git blob SHAs. Plan compares a complete recursive remote tree,
deduplicates changed blobs, and produces small SHA-based tree entries. A no-op
plan needs no upload or commit. Read planned bytes through content mode with
`--path` and `--expect-sha`; optional `--offset`/`--limit` support exact transport
chunks. Use the same `--output` as build, including a custom directory. Only
explicit `--delete-path` arguments produce deletions; listed obsolete candidates
are retained by default, and unrelated repository paths are preserved.

The default full-inline output and Python prepare API remain compatible. Add
`--receipt-only` for the acknowledgement plan against a newly read remote tree.
The helper does not contact GitHub, publish, or acknowledge delivery. See
`docs/data-model.md` for the snapshot shape, content interface, and recovery rules.

After deployment is visibly verified, record the exact feed that was served:

```bash
python3 -m bizhiproof mark-published \
  --feed dist/data/feed.json \
  --url https://luckytoeustc.github.io/bizhi/
```

Persist the updated ledger with an expected-head commit. Acknowledgement compares
the complete public payload and writes delivery/publication evidence without
changing state.updated_at, source-check times, or Tide. Keep authentication
credentials and temporary browser captures out of both published directories.
