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
The common left footer contains the Tide/Stream switch, Beijing collection time,
and Feed. Missing or partial bodies display only Unaccessible.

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
rectangular outline. Feed now has a subtle outlined button treatment, and the
shared footer prefixes its Beijing source-check time with Last update:.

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
