# Maintenance record

## 2026-11-30: initial reader release

- Published the reader at <https://luckytoeustc.github.io/bizhi/> using the
  existing root Pages deployment. All pre-existing homepage files were preserved.
- Persisted 41 records: 20 Bilibili entries and 21 Zhihu entries. Six older sample
  records were migrated with their historical delivery labels, without treating
  earlier summaries as original bodies.
- Bilibili discovery covers 20 loaded entries, not the whole ten-day window.
  The three configured Zhihu lists reached the requested ten-day boundary.
- Sixteen Bilibili entries have official player links. Full bodies, original
  images, and Bilibili discussion threads remain missing; the initial release is
  a metadata index with playable video embeds. Zhihu comments are not requested.
- Eighteen automated state/normalization tests passed. Browser checks covered
  filters, dynamic/repost classification, search, detail metadata, and playback.
  On the deployed reader, playback advanced from 0.39 to 12.45 seconds with
  readyState 4, then was paused. No media file was downloaded for this test.
- The live feed matched SHA-256
  `cffae107be42089c8d9de28e78c2f01937e80845218fb415e33e28da188892be`.
- Installed the reusable `bizhi-follow` skill with follow-up, status, supplement,
  and publication modules. The canonical state is the repository ledger.

## Test-artifact cleanup

After migration and repository persistence, removed 50 local test or staging
files totaling 385,369,725 bytes. This includes the old download/transcode test
directories, delivery bundle, raw captures, normalization batches, and obsolete
bundle generator. A final scan of the task's scratch and shared directories found
no remaining video, audio-stream, or ZIP test files.

The four previously provided test artifacts were moved to the file service's
recoverable trash:

- `creator_updates_20261130.html`
- `creator_updates_20261130.zip`
- `BV1Tg1SzUEvK.mp4`
- `BV1Dy1SzsE4w.mp4`

Do not regenerate those packages. The current workflow uses original-source
player embeds and repository-backed records; it has no video-download branch.

## 2026-11-30: minimal dark reader

Replaced the reader with a dark directory, timeline, and content layout. Removed
the previous search, help dialog, branding, slogans, filters, badges, provenance
toolbar, open-source navigation, and local read-state implementation. Interface
controls are English and source names/content retain their original language.
At that release, the common left footer contained the Tide/Stream switch, Beijing
collection time, and the former reload control. Missing or partial bodies
displayed only Unaccessible.

Added persistent collection membership independently of item versions or reading
state. The current archive is 41 items; the current collection contains 35 new
items (17 Bilibili and 18 Zhihu), excluding the six earlier samples. No state
migration was needed. Supplement runs, builds, and publication receipts do not
advance Tide. Empty and failed new collection attempts remain distinguishable
in the underlying records.

The installed workflow now exposes feed, status, seek, and launch. Its old helper
mode names were removed, and its four modes passed isolated checks without
changing the canonical state or configuration.

Twenty-five state/normalization tests passed. Browser checks verified platform
and author selection, Tide/Stream counts, absence of source navigation, complete
self-authored fixture rendering, and suppression of partial fixture bodies and
discussions. Both temporary fixtures and their backup file were removed before
building the release; no test content is included in the publication.

The deployed reader and feed were verified after Pages completed successfully.
The raw public feed matched SHA-256
`c214598b0be03fb183fdcf118c27cc7b8cf5c4871e59e5c722277a8558577c38`.
The live mode switch showed 17 Bilibili records in Tide and 20 in Stream,
with 35 and 41 records respectively across both platforms.

Actual embedded playback advanced from 0.25 to 12.50 seconds with readyState 4,
then was paused. The provider rendered its danmaku checkbox checked despite
`danmaku=0`. A separate test with the documented `danmaku=false` also rendered
the checkbox checked. Preserve the supported off-request parameter, but do not
report the actual danmaku default as off until verified. Do not inject into the
cross-origin provider or treat a browser preference change as an application fix.
No media file was downloaded during verification.

## 2026-12-01: authorized original supplements

Recorded the owner's November 30 permission report for 13 creators in
`config/creator-permissions.json`. All identities are resolved to observed
canonical profiles: 11 Bilibili UIDs and the two configured Zhihu accounts. The
six previously unindexed Bilibili creators were checked against their official
profiles and the current signed-in following list. This registry does not freeze
the following list or expand the Zhihu subscription scope.

Revisited the existing 41 records without starting a new discovery collection.
All 21 Zhihu originals (19 answers and two articles) now retain their full source
bodies, question titles where applicable, reference links, and 26 original body
images. The four Bilibili dynamic/repost bodies are complete, including a
same-author quoted original and two images opened through the source's large
image viewer. Thirteen video descriptions are complete; three videos explicitly
have no description. All 16 videos retain official external-player links.

The resulting archive has 38 ready bodies, three not-applicable bodies, and 28
image records. No body or image component remains missing or partial among these
41 items. A not-applicable description no longer produces a misleading empty
Unaccessible region. The footer now shows the latest observed source-check time,
including supplements, without counting publication itself as source collection.
Tide retains 35 IDs; Stream retains 41 IDs.

Two uploader-owned chapter comments are complete at the recorded observation
time: each source page displayed one comment, one loaded root thread, and no
reply expansion controls. They use explicitly derived content-evidence IDs, not
fabricated platform comment IDs. Eighteen other Bilibili discussion components
remain missing or partial. Two additional uploader statements with unexpanded
replies remain in `data/pending-comment-evidence.json`; they are not displayed as
complete discussions. The same file preserves the provenance of the two imported
comments. Other commenters and third-party repost originals are not automatically
covered by the creator grants.

The installed skill and repository workflow now reuse permission-aware original
collectors and `tools/prepare_originals.py`. Supplements match existing item IDs,
observed author profiles, and exact resolved creator grants before normalization.
They cannot add newly discovered IDs or alter Tide. No videos, media streams, or
download packages were created for this operation.

## 2026-12-01: timeline types and footer

Added the requested Post, Video, Answer, and Article labels only before titles
in Timeline. Text/image posts and reposts share Post; the directory and reading
pane remain free of type labels. Labels use a small monospace face and a thin
rectangular outline. The former reload control received a subtle outlined button
treatment, and the shared footer prefixed its Beijing source-check time with
Last update:.

The existing 41-item archive and 35-item Tide collection are preserved. The
27-test suite and canonical/public-feed validation passed. Browser preview
checks verified all four labels, footer and button styling, retained archive
counts, full article rendering, source image loading without duplicates, and
the complete uploader chapter comment on a video with no description.

A follow-up check revisited the four dynamic discussions and two previously
pending uploader-root video discussions. Six supplements retain 16 complete
uploader statements and explicitly identified short parent-context excerpts.
All six discussions remain partial: traversal or third-party original content
is incomplete. No new item or source-window completion is claimed. The newer
creator-comment evidence reconciles earlier captures instead of inventing
platform IDs. The two already complete chapter comments remain complete.

## 2026-12-02: author-scoped Reviews and AI Review

Recorded the supplemental all-comment grants for exactly five verified Bilibili
creators. Three creators use full discussions; PiKaChu345 and UID 2061331764 use
substantive uploader-participating floors with every original default preview
reply preserved in each retained floor. Other creators' discussions are not
requested and are excluded from both collection and the public projection.

Revisited the 19 requested discussion pages in the existing 41-item archive.
The 13 full-mode video pages retain 20 comments, including names, source-displayed
minute precision, and reply relationships. Twelve pages are complete. On
BV1qd1XzyEv9, both hot and newest order reached the terminal marker with four
comments while the header reported five; this source discrepancy remains partial.

The four selected-mode dynamic pages were fully traversed: 15/15, 51/51, 42/42,
and 49/49 observed comments matched their respective displayed totals. The two
selected-mode videos reached 106 and 140 root comments; all 24 and 48 initial
reply expanders were opened, respectively. Their observed totals were 232/267
and 437/576. Deeper reply pages were intentionally not exhausted, and hidden
uploader participation remains unverified. Both videos remain partial. Semantic
selection across these six pages publishes 18 floors and 49 comments, retaining
default previews while excluding unrelated floors and empty expanded banter.
The dynamic whose uploader participation was entirely casual publishes no empty
Reviews section. The complete public projection now contains 69 comments.

The verified UID 1625306005 profile has no entry in the current discovery window;
its latest visible dynamic, video, and article predate that window. No historical
backfill or new discovery collection was started. Tide still has 35 IDs and
Stream still has 41. Every inspected source video was paused, with automatic
playback disabled in the inspection browser and checked again after navigation.

All 16 archived GalAster originals now have specific Summary, Interpretation, and
Critique fields under AI Review, with 20 supporting reference links. Reviews are
bound to the exact title/question/body/image/reference fingerprint. Unchanged
reviews are reused; a changed original invalidates its review. A readable,
complete original with a missing or stale required review now blocks build with
explicit item IDs and repair instructions. AI-only work does not advance source
check times, discovery coverage, or Tide.

Reviews and AI Review use centered fine-rule dividers after the original content.
Names, displayed times, all retained nesting levels, explicit reply targets, and
comment attachments are supported. Valid partially collected comments remain
visible. The footer dot is 19px within the unchanged 19.6px line box, and only the
footer's update date omits the year. Authors with zero records in the active
Tide/Stream mode are hidden; historical authors reappear in Stream. A mode switch
that hides the selected author returns to the platform view.

The repeatable workflow separates original-body, discussion, and AI-review
supplements. Body collection never inspects unrequested discussions. A separate
feed-only discussion_refresh queue revisits recent requested discussions even
when previously complete, because new replies need not change the original.
DOM-derived comment identities reconcile nickname/date changes and later real
platform IDs; complete snapshots archive removed records, while partial captures
preserve valid prior observations and selected default previews. Observed comment
image URLs are retained without guessing original variants. Omitted media is
explicit evidence that prevents false completeness. Omitted sources no longer
produce invented empty collection runs. Publication receipts compare the entire
public projection, including current comment selection and AI Review.

Canonical and public-feed validation passed. All 46 Python tests and 11 reader
tests passed. The source, schemas, data, documentation, and generated reader are
ASCII-only. Source and generated output are published together using an
expected-head lease; the receipt is recorded only after live verification.

## 2026-12-02: persistent browser-local Clean

Replaced the webpage's former reload control with `Clean` in the same footer
position and removed its dedicated data-reload action. Initial published-data
loading remains. Source collection still uses the existing chat `feed` module.

Double-click Clean hides every Tide entry in the current browser, independent of
the selected platform or author. It keeps Stream and the current Tide/Stream mode
unchanged. No canonical record, public item, or discovery membership is deleted
or modified. A `localStorage` marker retains the cleaned state across reloads and
reopening, and propagates it among tabs of the same reader. Empty Tide views are
valid; authors with zero entries in the active mode remain hidden.

The complete Last update text, relative age, and numeric timestamp stay struck
through while Clean is active. The normal age calculation continues without
changing the underlying source timestamp. A later chat feed releases this state
only after loaded publication data contains a valid discovery newer than Clean's
recorded batch. At least one real source run must be complete or partial; AI-only
activity and an all-failed/blocked attempt do not qualify. This does not require
or imply complete coverage of every source. A successful zero-new discovery
releases the strikeout while Tide remains empty. Supplements, AI-only work,
code-only publications, and publication receipts do not release Clean.

The comparison uses the batch recorded by Clean, so a newer batch can qualify
after retry while the cleaned batch's own retries cannot. Once released by a
valid later discovery, a subsequent failed attempt does not restore the strikeout.
The selected Tide/Stream mode is retained when published data loads. Reopening or
reloading the page loads the latest publication; no extra fetch control remains.

The reader contract and data-model documentation distinguish this local display
state from durable collection evidence. Historical mentions above identify the
former reload control so they cannot be mistaken for the current interaction.

## 2026-12-02: content-versioned reader assets

Live verification found new Clean markup loading cached JavaScript from the
previous release. That script still attached a listener to the removed reload
control, causing an initialization error. The build now adds content-hash query
versions to the generated JavaScript and CSS URLs. Changed assets receive new
URLs while unchanged assets retain stable versions, preventing cached assets
from an earlier release from being paired with the new HTML.

## 2026-12-02: workflow and publication audit

The audit found that the installed collection guidance still described the older
creator-reply workflow, while the project already supported full and selected
discussions plus required AI Reviews. Detailed reader and collection contracts
belong to the project; skill guidance should route to those current contracts
instead of maintaining another copy. Only one personal skill identity was found,
with matching cloud and executor instructions. No unrelated skill or functional
CLI wrapper was identified for deletion. At this audit snapshot, all 13 original
creator identities were resolved; operational instructions now read the registry
status rather than repeating a fixed pending/resolved count.

Publication previously required manual per-run tree comparison and blob
deduplication around a full-inline manifest. The existing manifest now owns index,
plan, and hash-checked content modes while retaining its default full output and
prepare API. A complete recursive base tree produces a small delta plan, distinct
new blobs, and an explicit no-op result. Obsolete paths are candidates only;
deletions require named owned blobs and preserve unrelated repository paths.
Content can be read in exact ASCII byte slices with a whole-file SHA check on
every read, allowing interrupted transport to resume without changing bytes.

Build and manifest share the same output-directory contract and source inventory.
The common --output argument now reaches the same assets throughout preparation;
source paths, root files, and symlink paths cannot become build destinations.
Verified local files can be reused against one remote head's blob SHAs instead of
fetching unchanged large files again. Routine launch reuses build's existing
validation and exact feed digest; standalone validation remains a diagnostic.

Feed and seek now produce different work plans. Seek has no discovery sources
or general discussion-refresh queue; explicit IDs remain targets even when ready.
Individual source observation times survive grouped original/comment intake,
and failed/blocked source outcomes remain distinguishable from partial checks.
Publication acknowledgement checks the full public payload and records its own
timestamps without advancing source time, state.updated_at, or Tide. Existing
receipt-only timestamp history is retained rather than retrospectively rewritten.

Discussion snapshots now distinguish an explicitly unexpanded initial preview
from expanded or unknown states. Existing stable identity and merge rules retain
the initial evidence across later captures. Reader sanitization preserves table
captions and recognizes the canonical formula marker without copying unsafe
attributes. Bilibili adapters use matching HTTPS host and full-path identities.
Removed unused video-description HTML output, an obsolete disabled-button style,
and an unused review-helper import. Retained compatibility required by five old
runs, six legacy items, and four legacy comment aliases in this snapshot.

The complete Python suite passed 73 tests and the JavaScript suite passed 23,
including adapter-to-ingest preview preservation. An independent skill execution
also produced both explicit-item and saved-gap seek plans without acquisition.
Sixteen focused manifest regressions passed, covering compatible full output,
known Git hashes, custom outputs, deduplication and reuse, no-op plans, explicit
deletions, malformed base trees, symlinks, hash-checked chunk reconstruction,
receipt-only plans, and actual CLI argument routing. Publication and live
verification are separate stages; this audit record does not assert deployment.
