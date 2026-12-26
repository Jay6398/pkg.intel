# Contract: the page

## Address

`/?q=<query>&ecosystem=<pypi|npm>`. Both are optional. Opening without `q` searches nothing. Pressing Search with an empty
box asks the API anyway, so its rule is shown, and leaves `q` out of the address. Any other `ecosystem`
means All.

## From top to bottom

1. Logo (per theme); "synced 26 Dec 2026" or "last update unknown"; moon and sun toggle labelled "Switch theme".
2. Pill "PyPI + npm", headline, one line of explanation.
3. Search box with a Search button, then the chips All, PyPI, npm.
4. The search's explanation, if any; "N matches" and "sorted by relevance"; the cards.

## A card

Risk ring (score and LOW, MED or HIGH); name and ecosystem tag; summary; a line `0.3 MB · 4 deps · 2w ago`;
"Why this score", closed, listing each reason with its points (`?` when that part is unknown).

Unknown values read `size unknown`, `deps unknown`, `release unknown`, `No summary`. A package without a score
has an empty ring labelled NOT SCORED and no "Why this score".

## Messages

| State | Text |
|---|---|
| Before the first search | No message |
| Searching | "Searching..." |
| No good match, refused, a service problem | The API's own sentence |
| No answer within 30 seconds, or no service | "Search is unavailable. Check that the API is running, then try again." |

Pressing Search again always asks again. Choosing a chip searches at once with the last submitted query; text
typed but not submitted is not used.
