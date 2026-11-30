# BiZhiProof Tool

## Operating contract

Use this project for the owner's manual creator-following workflow. Read the latest
remote state before every run. Never infer completion from chat memory.

- Repository: `LuckytoeUSTC/luckytoeustc.github.io`, branch `main`.
- Project source prefix: `bizhi-project/`.
- Public reader prefix: `bizhi/`.
- Canonical ledger: `data/state.json`; source configuration: `config/sources.json`.
- Preserve every path outside those two prefixes.
- Keep all code, code comments, JSON, and generated HTML ASCII-only. Encode Chinese
  display strings with Unicode escapes or HTML entities.
- Use official Bilibili player embeds only. Do not download, transcode, or upload
  video files. A player load event is not proof of successful playback.
- Use the authenticated browser through its supported plugin or CUA APIs for source
  discovery. Do not export cookies, inspect browser profiles, solve unapproved
  challenges, or create a background login workaround.
- The Bilibili source is exactly `https://t.bilibili.com/?tab=all`. Follow all
  current followed creators; do not freeze the initial following list or add a
  locale path.
- Follow GalAster answers, and he-luo-wu answers plus articles. Do not broaden the
  Zhihu watchlist to the account's entire following list.
- Start with a ten-day discovery window. Record the actual observed boundary;
  one feed page does not establish full window coverage.
- Keep new IDs, edits, missing components, and new discussions distinct. Never
  count an earlier summary as a complete original body.
- Use user-provided or authorized full text and media for republication. Preserve
  original paragraphs, quotes, images, reference URLs, author identity, question
  title, and displayed publication/edit times. Leave unavailable fields missing.
- For Bilibili discussions, preserve meaningful uploader-involved threads with
  parent context. Match uploader identity by UID, not display name. Do not label
  partially expanded comments complete.
- Do not create scheduled tasks unless the owner asks for a schedule.

## Repeatable modules

1. `python3 -m bizhiproof status --json`: inspect source coverage and missing parts.
2. `python3 -m bizhiproof plan --json`: plan incremental source checks.
3. Use `browser-adapters/` only after verifying the live DOM still matches.
4. `python3 tools/prepare_intake.py --input <observation.json> --output <directory>`:
   normalize the supported browser metadata export into per-source intake batches.
5. `python3 -m bizhiproof ingest <batch.json>`: merge observations atomically.
6. `python3 -m bizhiproof validate`: validate canonical records.
7. `python3 -m bizhiproof build`: produce `dist/`.
8. `python3 -m bizhiproof validate --public dist/data/feed.json`: verify publication.
9. `python3 tools/publication_manifest.py` prepares reusable text-only tree entries.
   Publish the source and generated output in one Git tree update based on the
   latest parent tree. Use an expected-head lease and never force push.
10. Verify the exact deployed page and feed. Then run `mark-published` and persist
    the delivery receipt. Use `publication_manifest.py --receipt-only` for the
    subsequent source-state commit. Keep acquisition separate from publication.

Do not rewrite the workflow or application for routine follow-ups. Change code only
for an observed source change, a defect, or a newly requested capability.

## Validation

Run `python3 -m unittest discover -s tests` after state-engine changes and
`node --check web/app.js` after reader JavaScript changes. Test actual embedded
playback in the deployed reader, and leave it paused. Use the documented browser
surface for UI testing; do not install a separate browser automation stack.
