# BiZhiProof Tool

## Operating contract

Use this project for the owner's manual creator-following workflow. Read the latest
remote state before every run. Never infer completion from chat memory.

- Repository: `LuckytoeUSTC/luckytoeustc.github.io`, branch `main`.
- Project source prefix: `bizhi-project/`.
- Public reader prefix: `bizhi/`.
- Canonical ledger: `data/state.json`; source configuration: `config/sources.json`.
- Creator reuse grants: `config/creator-permissions.json`. Accept the recorded
  user-reported grants without requesting additional proof. Match resolved
  platform and author ID; resolve pending identities from an observed canonical
  profile, without guessing. The registry does not change subscription scope.
- Preserve every path outside those two prefixes.
- Keep all code, code comments, JSON, and generated HTML ASCII-only. Encode Chinese
  display strings with Unicode escapes or HTML entities.
- Use official Bilibili player embeds only. Do not download, transcode, or upload
  video files. Request `danmaku=0` and `autoplay=0` by default. Verify the actual
  provider control before reporting danmaku as off; the external player can
  disregard the parameter. A load event is not proof of successful playback.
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
- Apply a creator grant only to public creator-owned content, including their own
  responses. It does not authorize other commenters or third-party reposts. Each
  protected import must cite the applicable registry grant in `reuse.source` with
  `reuse.basis: permission`; the reader's standing publication authorization and
  official-player-only video policy remain in force.
- For Bilibili discussions, preserve meaningful uploader-involved threads with
  parent context. Match uploader identity by UID, not display name. Do not label
  partially expanded comments complete.
- Do not create scheduled tasks unless the owner asks for a schedule.

## Reader contract

- Use a dark, minimal interface with English controls. Preserve source author
  names, titles, and bodies in their original language.
- Keep the two-level source directory fully expanded: `BiliBili` and `Zhihu`,
  each with its letter tile and indented author names with parenthesized counts.
- Selecting a platform combines its authors; selecting an author narrows the
  adjacent `Timeline`. Mix content types in chronological order.
- Only Timeline entries have a tiny outlined monospace type label before the
  title: `Post` for text/image/repost content, `Video`, `Answer`, or `Article`.
- Place the mode switch, update time prefixed by `Last update: `, and a subtle
  outlined text-only `Feed` button in one footer spanning the directory and
  timeline. A solid 6px freshness dot sits immediately before `Last update:`;
  follow the prefix with English elapsed time and the full `Asia/Shanghai`
  timestamp. Use actual acquisition/check run times, never publication receipts.
  Hide the dot and update text when no valid source-check time exists.
- Freshness uses `just now`, whole minutes/hours/days/weeks, then exactly
  `more than 1 month` at 30 days. Clamp future timestamps to zero age. Interpolate
  the supplied warm-to-cool color band continuously through positions 0, .05,
  .13, .50, and 1 at ages 0, 1 hour, 1 day, 7 days, and 30 days, respectively.
  Refresh only the footer while open and on visibility resume; do not rerender
  playback or refetch the feed. Let the footer wrap without clipping its text.
- The switch defaults off: `Tide` shows newly discovered IDs in the latest
  collection batch. Switch on: `Stream` shows all records. These are not unread
  flags; opening entries, rebuilding, or publishing does not clear Tide.
- Do not display branding, slogans, guides, search, source-navigation links,
  provenance panels, status badges, type labels outside Timeline, extra colored
  dots, or supplement instructions.
  Keep necessary internal completeness and coverage evidence in the ledger.
- Display only `Unaccessible` centered in an unavailable body region. Do not
  mark a missing or partial body complete to make the interface look finished.
- Preserve actual references inside permitted original content, but omit the
  app's separate open-source/profile/question navigation links.
- Do not translate, mask, or inject controls into the cross-origin official
  player. Its own native interface remains controlled by Bilibili.

## Conversation modules

The installed skill exposes `feed`, `status`, `seek`, and `launch`. Chinese
conversation requests map naturally to those English module names. `feed` checks
sources and updates the established reader; `status` is read-only; `seek` revisits
selected missing material; `launch` builds, verifies, and publishes prepared data.
The website's `Feed` button reloads saved publication data; it does not execute
ChatGPT or collect from logged-in source sites.

## Repeatable modules

1. `python3 -m bizhiproof status --json`: inspect source coverage and missing parts.
2. `python3 -m bizhiproof plan --json`: plan incremental source checks.
3. Use `browser-adapters/` only after verifying the live DOM still matches.
4. `python3 tools/prepare_intake.py --input <observation.json> --output <directory>`:
   normalize the supported browser metadata export into per-source intake batches.
   For authorized original pages, use `tools/prepare_originals.py` with the same
   input/output arguments. The helper matches existing IDs and resolved creator
   grants, preserves source structure, and prepares supplement batches only.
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
