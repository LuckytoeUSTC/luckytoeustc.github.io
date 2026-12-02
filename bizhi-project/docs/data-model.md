# Incremental archive and import contract

The CLI is an offline state engine. A person or an authenticated browser workflow
collects observations, writes a JSON batch, and invokes the CLI. The CLI does not
scrape a website, manage login sessions, schedule background jobs, download media,
or transcode anything. Every supported video is an original Bilibili player embed.

## Files and ownership

- `config/sources.json`: the explicit collection scope.
- `data/state.json`: the durable canonical record, including internal delivery and
  retry history. The repository is the durable copy; temporary browser captures
  are not part of this data model.
- `dist/data/feed.json`: a validated public projection. It contains
  `schema_version`, `updated_at`, `items`, `runs`, `sources`, `tide`, and `authors`.
- `schemas/*.schema.json`: editor and integration descriptions. The stdlib
  validator in `bizhiproof/model.py` additionally checks relationships, IDs,
  reuse permissions, URLs, HTML, component readiness, and content hashes.
- `web/`: independently maintained static frontend, copied by `build`.

## Tide and Stream

Stream is the full `feed.items` archive. Canonical Tide membership is exactly the
stable IDs in `feed.tide.item_ids`: items first discovered in the latest discovery
collection. The reader can locally hide that Tide through Clean without changing
the exported membership.
This membership is independent of read/unread state, delivery receipts,
publication time, `change_kind`, and mutable per-run counts. Editing an older item
or filling its missing material does not make it new to Tide.

One collection can contain several source runs. Browser observation batches share
one `observed_at`; `prepare_intake.py` derives a common UTC collection ID and writes
it to every explicitly observed source run. An omitted source key creates no run;
an explicit empty source list records the observed result according to its
coverage evidence. Optional `source_coverage.<source-key>.status` preserves an
explicit `complete`, `partial`, `failed`, or `blocked` outcome; unknown values
are rejected. Failure or blocked access must not be promoted to a partial check.
A single-source follow-up cannot falsely update another
source's last check or erase its missing-source marker. Optional input fields are `collection_id` and
`purpose`. Purpose is one of:

- `discovery`: a manual check for new items. This advances the Tide collection even
  if no new IDs were found. A zero-new collection exports an empty Tide and never
  falls back to an older nonempty collection.
- `supplement`: fill existing metadata, original material, or discussions. This
  does not advance Tide. If an explicit supplement imports a previously unknown
  item, it is retained in Stream; use a discovery collection to present intentional
  new-item collection as Tide.
- `bootstrap`: migrate historical material. This does not create a Tide.

Future ingests retain `collection_id`, `purpose`, and `discovered_item_ids` on each
run. The discovered ID set is a union across retries of the same run, not its most
recent `counts.new`. Replay cannot change the run's collection or purpose. Start
time remains the earliest observed start of that run, so retrying an older
collection later does not displace a genuinely newer collection.

For preexisting state without these fields, export groups discovery runs by their
timezone-normalized start timestamp. It recovers new IDs from each item's
`first_seen_at` matching the run's observed finish and source scope. Legacy sample
runs are bootstrap. This compatibility path is read-only: it does not rewrite the
ledger or discard delivery history. Exact first-seen/run timestamps are required;
unprovable historical membership is not guessed from a count or title.

The exported Tide includes `collection_id`, `started_at`, `finished_at`, `run_ids`,
`source_ids`, `missing_source_ids`, `status`, and `coverage_complete` in addition to
its item IDs. A failed new discovery is an empty failed Tide, not evidence that no
updates exist. Partial discovery retains its successfully discovered items and
declares incomplete coverage. Complete coverage requires all enabled configured
sources and complete declared boundaries. An unfinished multi-source collection
must not be described as a complete check.

Layout changes, rebuilding, launching the reader, and recording a publication
receipt do not create or clear a collection. New receipts do not change
`state.updated_at` or `feed.updated_at`; receipt times belong to publication and
delivery records. Historical receipt-influenced timestamps are retained as a
fixed baseline rather than rewritten. `updated_at` is never the Tide boundary.
New exports always include Tide, while the
validator accepts older feed files without it for existing receipt compatibility.

### Browser-local Clean state

The static reader loads published data on startup. It has no webpage Feed button
or dedicated data-reload action. The chat `feed` module still performs explicit
source discovery and publication. The footer's `Clean` button takes effect on
double-click: hide all Tide entries across platforms and authors, retain every
Stream record, and preserve the current Tide/Stream mode. A filtered view does
not limit the cleanup to that platform or author.

Clean is a local display mask, not an ingest, collection mutation, read/unread
flag, deletion, or publication. Persist the marker in the current browser's
`localStorage`, restore it on reload/reopen, and synchronize it across tabs of the
same reader. The canonical ledger, public projection, and collection evidence
remain intact. The full author inventory remains available; the visible directory
hides authors whose count is zero in the active mode, including an emptied Tide.

While that marker is active, the reader strikes through all update text together:
`Last update:`, its relative age, and its numeric timestamp. It continues to use
the actual source-check time and recomputes only the displayed age. An age tick,
visibility change, page load, or a newer `feed.updated_at` is not a new discovery.

The mask and strikeout are released only when loaded publication data contains
a valid discovery collection different from and newer than the batch recorded by
Clean, from a later chat `feed`. Use collection identity and ordering together with real
observation evidence; do not compare publication or source-check timestamps alone.
A qualifying discovery has at least one real source run with `complete` or
`partial` status. AI-review activity is excluded. Complete coverage of every
source is not required, but incomplete coverage must remain explicit.

A successful discovery with zero new IDs is valid and leaves an empty Tide after
releasing Clean. All-failed/blocked discovery attempts are not successful rechecks
and cannot release it. Compare against the Clean baseline rather than the most
recent failed batch: a newer batch that first failed and later has a qualifying
retry can release the mask; retrying the cleaned batch itself cannot. Retain the
evidence of a valid later discovery even if an even later attempt fails, so that
failure does not reactivate Clean. Keep the selected Tide/Stream mode when loading
published data. The page loads data on startup; reopening or reloading it can load
a later publication.

| Loaded change | Effect on an active Clean marker |
| --- | --- |
| The collection recorded by Clean, including another load or retry | Retain it. |
| Supplement or AI-only review | Retain it. |
| Build, code-only publication, or publication receipt | Retain it. |
| All-failed/blocked discovery attempt without a qualifying later batch | Retain it. |
| New valid discovery, including a successful zero-new result | Release it; use the currently exported Tide, which may be empty. |

An empty Tide never falls back to an older nonempty batch. Clean does not alter
the status of an exported failed or partial collection and must not turn it into
evidence of a successful source check. This browser state is intentionally local
to the site in the current browser, not an account-wide canonical preference.

### Author directory and source scope

`feed.authors` is a stable full-archive directory of `{id, name, platform, url}`.
It includes known authors with zero current Tide items. Names come from stored
source observations (or explicit `source.author` metadata), never translated or
guessed from a source label. No additional account discovery is performed to
construct this directory. Reader counts can use Tide or Stream without erasing
the other known authors from the directory. Hide zero-count authors in the active
view, and return to the selected platform's combined view if its selected author
becomes hidden.

The current sources are the Bilibili following timeline at exactly
`https://t.bilibili.com/?tab=all`, GalAster answers, and he-luo-wu answers and
articles. Do not substitute a locale-prefixed Bilibili timeline. The full following
timeline is the scope; a visible screen is not evidence that all followed accounts
or all pages have been checked.

Comment collection uses `comment_scope: per_author` and the verified UID map in
`config/sources.json`. Three creators use `full`, two use `uploader_selected`,
and every other creator defaults to `not_requested`. Zhihu comments remain out
of scope. Exclusion is not a claim that no source comments exist. The policy is
applied consistently by CLI ingest, plan, status, and public export. Run
`python -m bizhiproof apply-policies` to persist policy changes in older records
without adding a collection, changing source check times, or advancing Tide.
Historical discussion evidence remains in canonical state when policy excludes
its public presentation.
`plan.discussion_refresh` is a separate feed-only checklist for requested authors'
items inside the active lookback window (ten days by default), including records
whose comments were complete at the previous observation. New replies need not
change the original. This list does not mutate component status, replace missing
work in `pending`, or require source collection during `launch`.

### Plan modes and selected work

`plan --mode feed` is the default. It includes discovery sources, saved pending
work, and the recent requested-discussion refresh queue. `plan --mode seek`
always has empty `sources` and `discussion_refresh` arrays: it does not schedule
a new source-window check. Without item IDs, seek targets saved gaps. Repeated
`--item-id` arguments select exact existing entries, including already-ready
entries explicitly requested for another observation; unknown IDs are rejected.
Item selection is available only in seek mode.

The plan identifies `workflow` and `selected_item_ids`. Its `targets` describe
the selected work with IDs, URLs, components, current status, comment/review
policies, and source fingerprints where relevant. `pending` remains the missing
work within that selection; a ready selected target need not appear in pending.
Use the requested mode's result rather than running status, both plan modes,
and a second discovery pass for every task. Launch consumes prepared state.

## Commands

Run from the project directory with Python 3.11 or later. Choose the command for
the requested operation; this list is not an unconditional sequence:

```sh
python -m bizhiproof status --json
python -m bizhiproof plan --mode feed --days 10 --json
python -m bizhiproof plan --mode seek --item-id PLATFORM_CONTENT_ID --json
python -m bizhiproof ingest /absolute/path/to/batch.json
python -m bizhiproof build --output dist
```

Build performs canonical and public-payload validation. Its result includes
`validation: {valid, items, public_payload_checked}` and `feed_sha256`, the SHA-256
of the exact written feed bytes. Routine launch reuses this gate and digest.
`validate` and `validate --public <feed.json>` remain available for independent
diagnosis, rather than automatically repeating build's local checks.

From another working directory, either put the package on the Python import path
or use the wrapper:

```sh
python /absolute/project/scripts/bizhi.py --root /absolute/project plan --json
```

`--root` is a global option and precedes the subcommand. The standard library is
sufficient; there are no package-install steps in the routine workflow.

For a new project only, `init` creates the initial store without replacing an
existing one. The historical sample migration remains available as
`init --legacy-manifest PATH`. Neither belongs in a routine follow-up against an
existing repository snapshot.

Building does not assert that the user has received anything. Only after a real
deployment has succeeded and its public result has been checked, record the receipt:

```sh
python -m bizhiproof mark-published --feed dist/data/feed.json --url https://example.org/bizhi/
```

The receipt updates canonical state and should be committed separately if the
deployment already committed its input. Repeating the same receipt is idempotent.
This command records the caller's verified observation; it does not check or
perform a remote deployment itself.

Acknowledgement compares the complete current public payload, including the
exact item set, runs, sources, Tide, authors, selected discussions, and AI Reviews.
Only `updated_at` is excluded from that logical comparison to accommodate old
receipt-only timestamp drift. The envelopes must match in both directions;
unexpected public envelope fields are also rejected. New receipts write publication/delivery timestamps
without moving `state.updated_at`, source-check times, or discovery membership.
The historical receipt `feed_sha256` uses its established normalized-JSON digest;
use build's exact-byte `feed_sha256` to compare the deployed HTTP response.

## Publication preparation

`tools/publication_manifest.py` owns the file allowlist, hashing, delta plan, and
exact content reads. It performs no network access, Git write, deployment, or
delivery acknowledgement. Source files map to `bizhi-project/` and built files
to `bizhi/`. All modes accept `--root`, `--output` (default `dist`), and
`--receipt-only`. Use the same output directory as build, including custom
directories. Output must stay inside the project and outside its source
directories; symlinks are rejected. Published file contents must be ASCII.

| Mode | Result |
| --- | --- |
| `full` (default) | The compatible full-inline `summary` and `tree_elements` output. |
| `index` | `files` containing repository path, mode, type, Git blob SHA, and byte count; no file bodies. |
| `plan` | A small summary, SHA-based `tree_elements`, distinct blobs to upload, and unselected obsolete candidates. |
| `content` | One hash-checked file or ASCII byte slice from the same allowlist. |

The Python `prepare(root, receipt_only=False, output="dist")` API remains
compatible. New callers can use `prepare_index`, `prepare_plan`, and `read_content`
from that module instead of copying its implementation.

```sh
python tools/publication_manifest.py --mode index --output dist
python tools/publication_manifest.py --mode plan --output dist --base-tree /absolute/path/to/remote-tree.json
python tools/publication_manifest.py --mode content --output dist --path bizhi/app.js --expect-sha BLOB_SHA --offset 0 --limit 16384
```

Plan requires a complete recursive Git tree snapshot in `--base-tree`. Preserve
the observed tree `sha`, `tree` entries, and `truncated: false`; also record
`recursive: true` from the actual recursive read. This marker is observation
metadata, not permission to label a partial listing complete. The tree and blob
SHAs must be observed 40-character Git object IDs. Each entry has `path`, `mode`,
`type`, and `sha`. Keep the complete repository result, including unrelated paths;
plan reuses blobs that already exist anywhere in that base tree. Truncated,
nonrecursive, duplicate-path, malformed, and unknown-type inputs are rejected.

Resolve the branch head and this tree from the same remote snapshot. Local files
whose exact Git blob SHAs match that snapshot can be read and reused without
fetching their contents again. Fetch missing or changed files and preserve
unrelated local edits. A supplied head or local index alone does not prove remote
freshness. Keep snapshots and upload checkpoints outside the published project.

Plan's `blobs` contains only distinct new blob objects, each with `sha`, `bytes`,
and the target `paths` sharing that content. Read any one listed path with content
mode, verify every returned SHA, and upload the object once. Its SHA is the Git
SHA-1 of `blob <byte-count>\0<exact-bytes>`, not the feed SHA-256. Confirm the
connector's returned SHA before using the plan's SHA-based tree entries. Reuse
confirmed uploads after interruptions. A `summary.noop` plan needs no new tree
or commit; source/live verification and any outstanding receipt remain separate.

Content requires `--path` and `--expect-sha`. It returns `offset`, `returned_bytes`,
`next_offset`, `eof`, total `bytes`, and `content`. Offsets and limits count ASCII
bytes; each read verifies the whole file before returning its slice. This detects
files changed after planning, including changes between chunk reads. Concatenate
ordered slices exactly before a normal blob upload; this is not a connector
chunk-append API. No newline conversion or additional escaping may alter bytes.

Obsolete owned blobs appear only as candidates. Add repeated `--delete-path`
arguments to include exact deletions in the plan; paths must be existing blobs
under the two project prefixes and absent from the current publication. Current
files, missing paths, directories, submodules, and paths outside the prefixes
cannot be deleted. Plan never infers deletion from an incomplete local checkout.
It also refuses to replace a remote directory or submodule with a file.

After uploading required blobs, create the tree on `base_tree_sha`, then commit
and update the ref with the expected-head lease. Do not force. After verifying
the deployed page, asset versions, and exact feed bytes, record acknowledgement
and prepare a new plan with `--receipt-only` against the fresh remote tree. That
mode includes only `bizhi-project/data/state.json`, lists no obsolete candidates,
and prohibits deletion. It does not require a build directory to exist.

## Ingest envelope

```json
{
  "schema_version": 1,
  "run": {
    "id": "20261130-manual-pass-01",
    "source_id": "zhihu:GalAster:answers",
    "started_at": "2026-11-30T20:00:00+08:00",
    "finished_at": "2026-11-30T20:10:00+08:00",
    "status": "partial",
    "coverage": {
      "window_start": "2026-11-20T20:00:00+08:00",
      "window_end": "2026-11-30T20:00:00+08:00",
      "reached_boundary": false,
      "notes": "The first page was checked; pagination stopped at an access prompt."
    }
  },
  "items": [
    {
      "platform": "zhihu",
      "kind": "answer",
      "source_id": "22",
      "url": "https://www.zhihu.com/question/11/answer/22",
      "author": {
        "id": "GalAster",
        "name": "Display name observed on the source",
        "url": "https://www.zhihu.com/people/GalAster"
      },
      "title": "The exact question title",
      "observed_at": "2026-11-30T20:04:00+08:00",
      "published_at": "2026-11-30T12:00:00+08:00",
      "edited_at": null,
      "reuse": {"basis": "metadata_only", "source": ""}
    }
  ]
}
```

Each observation supplies `platform`, `kind`, `url`, and a stable source ID or a
URL from which that ID can be derived. The other fields are patches: omission is
not deletion. Use exact question titles, source author IDs, and timezone-aware
timestamps. Unknown publication or edit times remain null. An approximate relative
time should not be promoted to an invented exact timestamp.

Optional `items[].observed_at` records each source observation's actual time.
Original and discussion normalizers retain it when combining observations into
one intake run, so grouping an older observation with a newer one does not make
the older content appear newly checked or allow it to overwrite a later source
observation. Legacy patches without this field use the run's finish time.
An explicit observation time cannot be later than `run.finished_at`.
AI-only review patches do not advance source-observation timestamps.

An explicit complete run requires both a window start and `reached_boundary: true`.
Only complete runs advance the successful coverage boundary used by planning.
Use `partial`, `blocked`, or `failed` as observed. Preserve failures instead of
calling them empty sources. No pagination or account-coverage claim is inferred
from the number of input items.

The initial plan covers the preceding ten days. Subsequent plans retain a recent
ten-day overlap and extend farther back if the last complete scan is older. This
helps catch recent edits but does not promise detection of arbitrary old edits or
deleted posts. Pinned posts must not terminate a chronological scan prematurely.
For a recent repost of older material, the item's publication time is the repost
event time; preserve the original-work link in references or `related_item_id`.

## Identity and duplicate handling

Canonical keys are:

- `zhihu:answer:<answer_id>`
- `zhihu:article:<article_id>`
- `bilibili:video:<bvid>`
- `bilibili:dynamic:<dynamic_id>` for other dynamic event types.

`source_id` is the platform content ID, not the subscription ID. A run's
`source_id` identifies the subscription being checked.

A video card discovered through a dynamic ID can provide that numeric `source_id`
and `video.bvid`. It becomes a BV-keyed item and retains the dynamic key as an
internal alias. A `repost` retains its own dynamic identity even when it embeds
the same BV. This avoids obtaining the same video twice without erasing separate
repost events. Ambiguous collisions are rejected for explicit reconciliation.

`kind` supports `answer`, `article`, `video`, `text_post`, `image_post`, `repost`,
`live`, `audio`, `poll`, and `unknown`. Zhihu scope is limited to answers and articles.
For a video item, `body` is its original description, not a generated synopsis or
an inferred transcript. An editorial legacy label carries
`title_basis: editorial_label` and must not be represented as a source title.

## Components, retries, and changes

Every item has `status.metadata`, `status.body`, `status.images`, `status.comments`,
and `status.video`. Values are `ready`, `missing`, `partial`, `blocked`, or
`not_applicable`. A ready component requires matching data. Ready comments require
declared complete comment coverage. Confirmed absence of images or relevant
comments can be represented with `not_applicable`; failure to fetch is not absence.

Failure observations use an internal attempts object:

```json
{
  "attempts": {
    "body": {"status": "failed", "error": "Access prompt blocked the request"},
    "comments": {"status": "blocked", "error": "Comments were not accessible"}
  }
}
```

Merge this with the identity fields in a normal item patch. Attempt history never
overwrites good content. Missing metadata or a partial body cannot replace an
already complete body. An observed later edit with no new body retains the older
body, marks it partial, and includes `body` in `stale_components` until refreshed.
Stale observations do not restore old titles or replace newer full content.

`change_kind` is the result of the most recent observation:

- `new`: a new canonical ID.
- `edited`: an existing item has a changed title/body or a later source edit time.
- `supplement`: missing material or a discussion thread was added.
- `unchanged`: no substantive change was observed.

Versions increment for edits and supplements. Content hashes cover title, question,
body, images, references, and player metadata, excluding mutable engagement counts
and observation timestamps. Comment updates are tracked as supplements rather than
new publications. References merge by URL by default; an explicitly complete
replacement can use `references_mode: replace`.

## Original content and public reuse

Every import defaults to `reuse: {"basis": "metadata_only", "source": ""}`.
Metadata, titles, source links, references, and an official player embed may enter
that record. Original full bodies, original image arrays, and comment text require
an explicitly supplied reuse basis on each protected import:

- `user_provided`
- `licensed`
- `public_domain`
- `permission`

The nonempty `reuse.source` describes the evidence or grant, and must cover every
original component included in that item. This is provenance supplied by the
collector, not an automated determination of copyright status. Being publicly
viewable or retrievable in an authenticated browser is not itself a reuse grant.
The exporter rechecks the rule even if state was edited by hand. A previous grant
is not silently applied to a new protected import with missing provenance.

`config/creator-permissions.json` is the durable creator grant registry. It records
the user's November 30, 2026 report that the thirteen named creators permitted
copying and downloading all public creator-owned content for personal reading.
The user's report is sufficient authorization; do not request additional proof.
The registry is not a subscription allowlist, and does not change the configured
source scope. The reader's standing publication authorization remains in force;
videos still use the official external player rather than downloaded files.

Registry `scope` applies to every entry in `grants`. Each grant has an immutable
`id`, the exact `reported_name`, `identity_status`, and either a resolved `author`
object (`platform`, `id`, `name`, `url`) or null. Match a resolved grant by platform
and author ID, never by display name alone. Read each grant's current
`identity_status` from the registry. Resolve a pending identity from an observed
canonical profile before applying it, retaining the same grant ID.
Known identities retain original display
names; a reported Zhihu URL token need not equal its display name.

The existing item-level `permission` basis needs no engine extension. For example,
an import of GalAster's own permitted content can use:

```json
{
  "reuse": {
    "basis": "permission",
    "source": "config/creator-permissions.json#creator-20261130-12"
  }
}
```

The source fragment identifies `grants[].id`; the referenced registry supplies
the grant date, user-reported provenance, matched identity, and scope. Include this
explicit `reuse` object on every import containing protected content. The
registry is provenance for the collector, not an automatic engine-wide override.
Creator-owned bodies, images, descriptions, and the creator's own responses are
covered by the original grants. The December 2 supplement records separate
`comment_grants` for all commenters in the five named creators' discussions and
an `analysis_grants` entry for GalAster. Each comment import cites its own grant
in `comments.reuse` as well as the import's `reuse`; a comment-only supplement
does not replace the existing original body's provenance. Review provenance is
stored in `ai_review.reuse`. These supplemental scopes do not cover other
creators' discussions or third-party originals inside reposts.

### Preparing already indexed originals

`browser-adapters/zhihu-original.js` provides the supported browser-side original
observation shape. Save observations as a JSON array, then run:

```sh
python3 tools/prepare_originals.py --input /absolute/path/to/observations.json --output /absolute/path/to/intake
```

The helper reads the current state, configured sources, and creator registry. It
requires an exact existing canonical item URL and author profile match, plus one
resolved permission grant matching the platform and author ID. Missing, duplicate,
pending, or mismatched identities fail before intake files are written. It never
creates source subscriptions or ingests state. `--root` selects another checkout;
`--collection-id` can associate these files with an existing supplement operation.

The same helper accepts the existing Bilibili video observation schema and full
dynamic observations. Video observations provide `author` with a numeric UID and
its observed profile, `body_text`, `published_display` including seconds, `images`,
and `observed_at`. The display timestamp uses Bilibili's Shanghai timezone. Plain
description paragraphs are preserved and explicit HTTPS references become links.
An observed expand-description control leaves the body partial unless independent
full-body review is explicitly recorded as `body_complete: true`.
The helper does not collect or download video media. A blank description becomes
not applicable only with `desc_explicitly_empty: true`, `desc_container_exists:
true`, and `ready_state: complete`; otherwise missing text fails validation.

Dynamics provide `author_name`, the clicked `author_profile_observed`, safe body
HTML, images, references, and explicit `body_complete` evidence. The observer may
add that boolean to an evidence copy after verifying the full content view; its
absence is not interpreted as completeness. Existing titles and publication/edit
timestamps are preserved, since a minute-resolution UI label must not overwrite
known seconds. Full copied self-reposts also require `related_item_id` and a
reference to an indexed original with the same author ID. Other creators' copied
reposts require separately reviewed provenance outside this narrow helper.

Original-body observations do not inspect or mutate discussion state. Use the
separate `prepare_comments.py` helper for discussions, including DOM observations
that lack a visible platform comment ID. Refreshing a body therefore cannot
erase comment coverage or pretend that an excluded comment section was inspected.

It retains each observation's timestamp on its item patch and groups patches by
existing source into deterministic supplement runs. Runs stay
`partial` with no claimed discovery window; full body readiness is independent of
source coverage. A body is ready only when `collapsed` is false, `omitted` is empty,
and safe HTML contains text, or equivalent explicit dynamic completeness was
observed. Complete observations set images ready when present
or not applicable when absent; incomplete observations leave images partial.
Complete observations also explicitly replace image/reference arrays, so a
verified source removal of the last image or reference is retained. Partial or
omitted arrays cannot erase earlier valid originals. An explicitly verified empty
video description can replace an earlier description as not applicable.
Question titles and source publication/edit times are retained using the existing
model's timestamp normalization. As in metadata intake, an edit timestamp equal to
publication is treated as no distinct edit; the source observation retains both
original values. Zhihu and dynamic plain body text is derived from safe HTML
rather than the DOM's potentially UI-contaminated text; video descriptions retain
the collector's isolated plain description text. It preserves the original HTML
structure within the existing allowlist and retains source images and references.

Every patch passes `merge_item`; the grouped batches also pass an in-memory ingest
and state validation before output. `prepare-report.json` records change counts
and verifies no new item IDs or Tide changes. It is a report, not an intake file.
The operator can then ingest the per-source JSON files using the normal CLI.

Body input has `format: html`, `html`, and `text`. Plain text can be supplied alone
and is escaped into safe paragraph markup. Formatted HTML must use the strict tag
and attribute allowlist. Scripts, iframes, event handlers, SVG, inline styles,
credential URLs, and private network URLs are rejected. Raw website DOM generally
requires deliberate normalization before an authorized import. Images are supplied
as `{url, alt, source_url}`; references as `{label, url}`.

Generated summaries are not accepted as original content. The historical six-item
migration discards summary text, records only that summaries were delivered, and
leaves original body, images, and comments missing. Two historical downloaded
videos become original-player entries; no local media path enters the new public
site. Merely observing an item never creates a delivery receipt.

## Video and discussion details

`video` contains `bvid`, optional numeric-string `cid`, positive `p`, and a
canonical generated `embed_url`. The URL always points to
`https://player.bilibili.com/player.html` with autoplay disabled. `status.video`
means player metadata is ready, not that a video file exists or playback was
verified. The CLI has no media downloader or transcoder.

`comments` contains `threads` and coverage `not_checked`, `partial`, or `complete`.
Each thread/reply stores stable `id`, `author: {id, name, is_up}`, plain `text`,
optional `created_at`, exact observed `created_display`, and recursive `replies`.
An image-only comment may have empty text and nonempty `images`; media URLs pass
the same validator as original images. `parent_id` and `root_id` describe the
saved tree; `reply_to_id` and `reply_to_name` preserve an observed direct reply
target even when the source renders replies as a flat subthread. Do not infer
that target from adjacency or identical names. The uploader flag is derived from
the item's verified author UID, never its name or a visual badge alone.

Use `python tools/prepare_comments.py --input observations.json --output intake`
with a JSON array (or an object containing `observations`). Each observation has
`item_id`, `url`, `observed_at`, `threads`, and `acquisition`; add
`observed_author_id` when the source page exposes it. The helper rejects an
observed UID that disagrees with the indexed creator. Each node may supply a
visible `platform_comment_id`; otherwise the helper derives a `dom-sha256:` record
ID and marks `id_kind: derived`. A local record ID is not a fabricated Bilibili
rpid. Unambiguous prior derived records are matched by UID, content/media, reply
context, and compatible time evidence so renamed users and changing relative
date labels do not create duplicates. Conflicting exact timestamps remain
distinct. Ambiguous matches require more observed evidence instead of a guess.

Full mode preserves all comments, including floors without uploader participation.
Its `acquisition` includes `root_scan_complete`, `replies_complete`, optional
observed `total_count` and `root_count`, `observed_count`, `observed_at`, and
optional `continuation`, `sort_order`, `notes`, and `omitted_media`. Omitted media
is an array of observed descriptions or structured evidence objects; a nonempty
array always leaves coverage partial and its reasons are retained in the ledger.
Completeness requires both
traversal flags, agreement with known source counts, and observed time labels for
all comments. Source totals are evidence, not a reason to invent missing records.

Selected mode retains only substantive uploader-participating floors. A semantic
decision is stored as `selection: {include: true|false, reason: "..."}` on roots
and optional expanded replies. The collector reads the discussion and makes
these decisions; no length/keyword classifier substitutes for that reading.
`is_default_preview: true` replies remain visible within every retained floor,
even when their individual selection is false. Relevant expanded replies and
their parent context are preserved; an explicitly excluded non-preview uploader
aside can be omitted. Full raw observations remain in the ledger; filtering is a
public projection. Selected coverage can be complete with `replies_complete:
false`, but only after both `creator_scan_complete` and
`default_preview_complete` are explicitly true in addition to the root scan.
An unexpanded preview cannot prove absence of hidden uploader participation.
Unreviewed root decisions leave coverage partial and do not get auto-selected.

Partial discussion observations preserve existing replies and merge by comment ID.
They remain partial even when an earlier snapshot was complete. Comment coverage
is about the current inspection, not a permanent promise about future replies.
Complete full snapshots replace the current comment set and archive removed
historical observations; selected root snapshots preserve previously captured
replies when expansion is intentionally partial. Archives are never exported.

## AI Review generation and invalidation

GalAster's configured source has an `ai_review_policy` with a generation version
and a specific analysis grant. `plan` includes pending/stale `ai_review` work and
the exact `source_body_hash`; it also indicates when the review must wait for a
complete original or refreshed images. The offline CLI does not invoke an LLM.
The operator reads the original, writes a summary, interpretation, and critique,
and supplies reference links for external factual claims. The original text and
AI interpretation are separate fields and separate reader sections.

Drafts passed to `tools/prepare_ai_reviews.py` are a JSON array with `item_id`,
`source_url`, required `source_body_hash`, `summary`, `interpretation`, `critique`,
and `references: [{label, url}]`. Record the fingerprint while reading the source;
the helper refuses to stamp a different current fingerprint onto an old draft.
It checks the author and analysis grant, current body/image readiness, and exact
fingerprint, then adds `generated_at`, `generation_version`, and permission
provenance. All three narrative sections must be present. The fingerprint covers
the original title, question, body, images, and references, excluding generated
text, comment activity, counts, and observation times.

Canonical reviews use statuses `pending`, `ready`, `stale`, or `blocked`. Source
body/reference/image changes or stale original components invalidate a ready
review; changing the configured generation version does likewise. Older review
text remains available in state, while only a ready current review is exported.
The next `plan` schedules the missing interpretation work. These checks make
unchanged originals reusable without unnecessary regeneration.

Review intake runs are `purpose: supplement` and `activity: ai_review`. They
cannot import source edits, create entries, claim source-window coverage, advance
Tide, or change an item's actual `last_checked_at`. Source status and the footer
ignore these runs when calculating the latest source check. Review generation
time is recorded only as review/run metadata. Publication acknowledgement compares
the full public projection described above, including selected comments and AI
Review, so a stale review or policy projection cannot receive a new delivery receipt.
`build` refuses to proceed when a complete available GalAster original has a
required pending, stale, or blocked review. Its error identifies each item and
directs the operator to the fingerprint-bound review helper and ordinary ingest.
An original awaiting body/image completion does not block unrelated ready items.

## Persistence and validation

State writes use a same-directory temporary file, fsync, and atomic replacement.
An exclusive mutation lock prevents concurrent writers; a crash can leave a lock
that an operator should remove only after verifying the recorded process is gone.
All JSON is written with ASCII escapes, and source code/comments contain ASCII
only. No login credentials belong in config, batches, state, or public output.

`build` validates before copying public assets and atomically swaps a complete new
output directory into place. Internal retry/delivery history is not part of the
public projection. It does export source URLs and observed coverage because the
user has chosen a public site. Keep unneeded account information out of metadata.

Run the behavioral gate with:

```sh
python -m unittest discover -s tests -v
```

