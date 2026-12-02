# BiZhiProof Tool

## Operating contract

Use this project for the owner's manual creator-following workflow. Read the latest
remote state before every run. Never infer completion from chat memory.
Resolve one remote head and its complete recursive tree. Local files whose Git
blob SHAs match that snapshot can be reused; fetch missing or changed files only.
Read the verified local instructions, configuration, and ledger without fetching
unchanged large files again. Preserve unrelated local edits.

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
- Apply creator-body grants to their stated public creator-owned scope. The
  separately recorded December 2 all-comment grants cover every commenter under
  exactly five verified Bilibili creators. Follow `comment_policy` in sources:
  UIDs 27336544, 1625306005, and 44549995 use full discussions; UIDs 180947374 and
  2061331764 use selected meaningful uploader-participating floors. Every other
  creator's comments are not requested; do not inspect them. Match by UID.
  Each protected import cites its exact body, comment, or analysis grant in
  `reuse.source` with `reuse.basis: permission`. Third-party reposts are not
  automatically covered. Existing publication and video policies remain in force.
- Full discussions retain all source comments, names, displayed times, media,
  and reply relationships. Selected discussions retain substantive floors with
  verified uploader participation, their complete parent context, and every
  default preview reply in those retained floors. Apply editorial decisions to
  expanded replies semantically, not with length or keyword filters. Preserve
  source traversal, uploader-participation verification, default-preview capture,
  and intentional selection as separate facts. Do not equate a root-list end
  marker with complete expanded replies or complete uploader-participation checks.
- After acquiring or changing a complete GalAster original, prepare a specific
  AI Review with summary, interpretation, and critique before launch. Bind the
  review to the exact original fingerprint; refresh a stale review. Distinguish
  source claims, independent evidence, and analysis. Use substantive primary
  references where needed. AI-only work is not a source check or new discovery.
- Before inspecting any video page or leaving its player, confirm it is paused.
  Keep automatic playback disabled in the inspection browser when available;
  recheck actual playback after navigation. Do not let comment traversal trigger
  continuous playback or count a paused frame as a playback test.
- Do not create scheduled tasks unless the owner asks for a schedule.

## Reader contract

- Use a dark, minimal interface with English controls. Preserve source author
  names, titles, and bodies in their original language.
- Keep the two-level source directory fully expanded: `BiliBili` and `Zhihu`,
  each with its letter tile and indented author names with parenthesized counts.
- Hide authors whose count is zero in the current Tide/Stream mode. Preserve the
  full internal author inventory so historical authors reappear in Stream. If a
  mode switch hides the selected author, return to that platform's combined view.
- Selecting a platform combines its authors; selecting an author narrows the
  adjacent `Timeline`. Mix content types in chronological order.
- Only Timeline entries have a tiny outlined monospace type label before the
  title: `Post` for text/image/repost content, `Video`, `Answer`, or `Article`.
- Place the mode switch, update time prefixed by `Last update: `, and a subtle
  outlined text-only `Clean` button in one footer spanning the directory and
  timeline. A solid freshness dot fills the existing line box as much as possible
  without enlarging it (currently 19px in a 19.6px line). It sits immediately
  before `Last update:`; follow the prefix with English elapsed time and the
  `Asia/Shanghai` month-day and time through seconds, omitting the year only in
  this displayed footer. Keep full internal ISO timestamps. Use actual source
  acquisition/check times, never publication receipts or AI-only review runs.
  Hide the dot and update text when no valid source-check time exists.
- Double-click `Clean` to empty the entire browser-visible Tide across all
  platforms and authors, regardless of the current filter. Retain every Stream
  record and the current Tide/Stream mode. This is a local display operation;
  never delete or modify canonical items, collection membership, or feed data.
  Persist its marker in the current browser's `localStorage`, restore it after
  reload/reopen, and synchronize changes among tabs for the same reader.
- While Clean is active, strike through the entire update text: `Last update:`,
  its relative age, and its numeric timestamp. Keep the current source time and
  normal age calculation. Remove that strikeout and release the local Tide mask
  only when loaded publication data contains a valid discovery collection newer
  than the batch recorded by Clean, from a later chat `feed`. It needs at least
  one real source run with `complete` or `partial` status; AI-only activity does
  not qualify. Complete coverage of every source is not required. An empty
  successful discovery can qualify; an all-failed/blocked attempt cannot.
  Retrying the cleaned batch cannot release it, and a later failed attempt must
  not reactivate a released Clean marker. Supplements, AI-only work, builds,
  code publications, and publication receipts never release Clean, even when
  timestamps change.
- Freshness uses `just now`, whole minutes/hours/days/weeks, then exactly
  `more than 1 month` at 30 days. Clamp future timestamps to zero age. Interpolate
  the supplied warm-to-cool color band continuously through positions 0, .05,
  .13, .50, and 1 at ages 0, 1 hour, 1 day, 7 days, and 30 days, respectively.
  Recompute only the footer age while open and on visibility resume; do not
  rerender playback or refetch data. Preserve the Clean strikeout on every tick.
  Let the footer wrap without clipping its text.
- The switch defaults off: `Tide` shows newly discovered IDs in the latest
  collection batch unless the browser's Clean marker hides them. Tide may be
  empty; never substitute an older nonempty batch. Switch on: `Stream` shows all
  records. These are not unread flags; opening entries does not clear Tide.
  Cleaning or loading published data preserves the current mode. Hide authors
  with zero entries in the resulting view, including a locally emptied Tide.
- Do not display branding, slogans, guides, search, source-navigation links,
  provenance panels, status badges, type labels outside Timeline, extra colored
  dots, or supplement instructions.
  Keep necessary internal completeness and coverage evidence in the ledger.
- Display only `Unaccessible` centered in an unavailable body region. Do not
  mark a missing or partial body complete to make the interface look finished.
- Preserve actual references inside permitted original content, but omit the
  app's separate open-source/profile/question navigation links.
- Put discussions at the end of the reading pane, separated by fine rules and
  centered `Reviews`. Show names, times, and reply relationships. Use matching
  `AI Review` separation after GalAster originals with Summary, Interpretation,
  and Critique. Preserve clear AI attribution and usable review references.
  Valid partially acquired comments may be shown; keep missing-data explanations
  in state and conversation. Hide stale AI analysis until it has been refreshed.
- Do not translate, mask, or inject controls into the cross-origin official
  player. Its own native interface remains controlled by Bilibili.

## Conversation modules

The installed skill exposes `feed`, `status`, `seek`, and `launch`. Chinese
conversation requests map naturally to those English module names. `feed` checks
sources and updates the established reader; `status` is read-only; `seek` revisits
saved gaps or explicitly selected entries, including ready entries requested for
edit checks; `launch` builds, verifies, and publishes prepared data.
The static website loads published data on startup and offers the local `Clean`
action. It has no webpage Feed button or dedicated data-reload action. Source
collection remains the chat `feed` module; the page does not execute ChatGPT or
collect from logged-in source sites.

## Repeatable modules

Use `python3 -m bizhiproof status --json` for a read-only status request. The
acquisition and publication path is:

1. `python3 -m bizhiproof plan --mode feed --json`: plan incremental source checks.
   During feed, check requested discussions in both pending and discussion_refresh;
   the latter revisits recent ready discussions without changing their saved status.
   For seek, use `plan --mode seek` with optional repeated `--item-id`; only its
   targets are work to perform, including explicitly selected ready entries.
   Without IDs, seek targets saved gaps. It never includes discovery sources or
   discussion_refresh. Launch starts at build and
   does not repeat source collection.
2. Use `browser-adapters/` only after verifying the live DOM still matches.
3. `python3 tools/prepare_intake.py --input <observation.json> --output <directory>`:
   normalize the supported browser metadata export into per-source intake batches.
   For authorized original pages, use `tools/prepare_originals.py` with the same
   input/output arguments. The helper matches existing IDs and resolved creator
   grants, preserves source structure, and prepares supplement batches only.
   Original-body adapters do not inspect discussions. Use the dedicated
   `bilibili-comments.js` adapter only for requested creator UIDs, then normalize
   with `tools/prepare_comments.py`. Use `tools/prepare_ai_reviews.py` for reviews
   bound to the originals that were actually read. Both are reusable supplements
   and must leave Tide unchanged. Preserve each patch's actual observed_at when
   grouping observations; failed/blocked source coverage must remain so.
4. `python3 -m bizhiproof ingest <batch.json>`: merge observations atomically.
5. `python3 -m bizhiproof build --output dist`: validate and produce the reader.
   Complete, readable GalAster originals must have a current AI Review before
   this gate can pass. Reuse its validation result and exact feed_sha256;
   routine launch does not repeat the same local validation.
6. Use `tools/publication_manifest.py --mode plan --base-tree <snapshot.json>`
   with the same `--output` directory. Upload only the plan's distinct blobs,
   reading bytes with content mode and the expected SHA; reuse confirmed SHAs.
   Skip an unchanged plan. Deletions require explicit --delete-path entries;
   obsolete candidates alone are never deleted. Publish source and generated
   output together using the plan's base tree and an expected-head lease.
   Never force push. See docs/data-model.md for the manifest interface.
7. Verify the exact deployed page, asset versions, and feed bytes. Then run
   `mark-published` and persist the receipt with a fresh-head, receipt-only
   manifest plan. The receipt does not change source timestamps, state.updated_at,
   or Tide. Keep acquisition separate from publication.

Do not rewrite the workflow or application for routine follow-ups. Change code only
for an observed source change, a defect, or a newly requested capability.

## Validation

Use `validate` and `validate --public <feed.json>` as standalone diagnostics when
needed; build already checks canonical state and the public payload. After
manifest changes, run `python3 -m unittest discover -s tests -p test_publication_manifest.py`.
Run `python3 -m unittest discover -s tests` after state-engine changes and
`node --check web/app.js` plus
`node --test tests/test_review_rendering.js tests/test_clean.js` after
reader JavaScript changes. Inspect the real deployed Reviews/AI Review sections
and footer. Verify double-click Clean, an empty Tide with hidden zero-count
authors, preserved Stream and mode, reload/reopen persistence, cross-tab updates,
and complete update-text strikeout. Check that only a newly loaded valid
discovery releases Clean, including a successful zero-new batch; supplements,
AI-only work, receipts, and all-failed/blocked attempts must not. When playback
validation is relevant, test actual embedded playback, then pause before every
unrelated inspection. Use the documented browser surface;
do not install a separate browser automation stack.
