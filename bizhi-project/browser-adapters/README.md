# Browser observation adapters

Read each function as text and pass it to the supported browser's read-only
`playwright.evaluate` API after verifying the selectors on the live page. These
functions do not log in, fetch hidden APIs, or inspect application state. The two
`*-metadata.js` adapters return visible item metadata and semantic DOM publication
metadata. Original-content collection has a separate permission-aware workflow.

Reload an already-open source once at the beginning of a new check, then verify
the source and its signed-in account. For Bilibili, retain the exact all-dynamics
URL. Scroll or paginate through the UI, examining the boundary after each action.

Bilibili text/repost cards do not necessarily expose their permalink in an anchor.
Open the visible date control for each such card, read the returned permalink and
displayed publication time, and record them in `permalinks` keyed by the observed
card index. Never invent a dynamic ID or derive an exact timestamp from a rounded
relative display time. Preserve a repost's own ID and event time independently.

Normalize a combined observation file with `tools/prepare_intake.py`. Include
`source_coverage` evidence per source. Only set `reached_boundary` when pagination
actually crossed the requested window boundary; metadata completeness is separate
from original-body availability.

## Authorized Zhihu originals

`zhihu-original.js` reads one fully opened answer or article. First confirm its
creator matches a resolved grant in `config/creator-permissions.json`. Inspect
the current DOM, open any normal full-text control, then invoke the adapter with
the exact existing canonical item URL. If the browser evaluates string source as
a script, append the JSON-encoded URL as an invocation argument to the stored
function expression; do not return the function object itself.

The adapter preserves original paragraphs, emphasis, quotations, tables, images,
formula image attributes, and actual reference links. It removes site controls,
tracking attributes, automatic term-search links, and reference-card engagement
counters. It reports collapsed content and unsupported embedded media instead of
silently declaring them complete. It reads no scripts or hidden application data.

Save observations outside the published directories. Use `tools/prepare_originals.py`
to match existing item and creator identities, check the current grant, normalize
HTML through the existing validator, and prepare supplement batches. The helper
does not collect, ingest, publish, or change the discovery collection.

## Authorized Bilibili video originals

`bilibili-original.js` reads one already indexed video page. Confirm that its
rendered author UID matches the existing item and a resolved grant in
`config/creator-permissions.json`. Open any normal description expansion control
before collecting the original. Pass the existing canonical video URL so the
adapter can verify that the expected BV identifier is actually rendered.

The file contains a function expression. When using the browser's string-source
evaluation API, invoke that expression explicitly with a JSON-encoded argument:

```js
const observation = await tab.playwright.evaluate(
  source + "(" + JSON.stringify(url) + ")"
);
```

Here `source` is the complete adapter file text and `url` is the existing item's
canonical URL. Do not use `evaluate(source, url)` for this string-source form:
evaluating the stored expression alone returns a function rather than collecting
the page. Do not interpolate an unescaped URL into JavaScript source.

The adapter reads the original video description, exact displayed publication
time, author UID, description images, and the currently rendered creator-involved
comments through the DOM and open shadow roots. It does not fetch hidden APIs,
read application internals, download video files, or establish full discussion
coverage. Preserve an explicit empty-description observation instead of inventing
replacement text. Collection must distinguish an initial loading placeholder from
a loaded page whose description container is explicitly hidden and empty.

Creator permission covers only the creator's own text. Do not import unrelated
commenters' original text under that grant. The current collector may retain a
short parent-context excerpt in scratch; durable pending evidence must contain
only permitted creator-owned text. A missing real platform comment ID remains
null. `data/pending-comment-evidence.json` keeps separately identified content
evidence with its grant and partial-coverage provenance; its derived evidence IDs
are not Bilibili comment IDs. Do not mark unexpanded discussions complete merely
to display them in the reader.

## Authorized Bilibili dynamic originals

`bilibili-dynamic-original.js` reads the inspected full Opus page for an already
indexed dynamic. Its `.opus-module-content`, title, author-name, and publication
label selectors were observed on November 30, 2026 for PiKaChu345 and the creator
with UID 2061331764. Recheck the live DOM before reuse. Pass the exact existing
canonical dynamic URL using the function-expression invocation described above;
the adapter verifies the current page has the same dynamic ID.

The adapter deliberately returns `body_complete: false`, a null
`author_profile_observed`, and an empty `images` array. Close gallery overlays,
verify the full original body is visible, click the author profile and record the
observed UID URL, then record that review in the saved observation. Only after
review may the operator set `body_complete` true. The observed 729-character
PiKaChu345 body matched the full content text without gallery control labels.
That review does not establish a universal completeness detector.

`image_candidates` contains unique visible content-image URLs as candidates only;
hidden thumbnails and duplicate URLs are excluded. Open each intended image in
the ordinary enlarged viewer and manually select the actual displayed URL into
`images`, preserving its source link. Keep an observed resize suffix when present;
do not invent a bare original URL. The two image URLs used in the first collection
were confirmed in the enlarged viewer and retain their observed `@1052w` suffix.

Use `tools/prepare_originals.py` on the reviewed evidence. It keeps the existing
publication timestamps instead of replacing them with the minute-only label,
checks the current registry, and prepares a supplement without collecting or
publishing. The inspected self-repost required manual assembly of its own text,
its creator-owned quoted original, references, and `related_item_id`. No universal
self-repost selector was established; do not fabricate one. Discussion text without
stable source comment IDs stays outside canonical threads and coverage stays partial.
