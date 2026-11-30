# Browser metadata adapters

Read each function as text and pass it to the supported browser's read-only
`playwright.evaluate` API after verifying the selectors on the live page. These
functions do not log in, fetch hidden APIs, inspect application state, or copy
article bodies. Their output consists of visible item metadata and semantic DOM
publication metadata.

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
