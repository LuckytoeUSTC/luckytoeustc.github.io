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
