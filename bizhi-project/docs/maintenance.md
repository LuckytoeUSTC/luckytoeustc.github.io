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
