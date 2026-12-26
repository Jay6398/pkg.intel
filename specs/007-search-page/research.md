# Research: Search Page

Behaviour marked *checked* was tried on 2026-12-26 with Streamlit 1.68.0 in a throwaway environment, using
headless Edge and Streamlit's `AppTest`.

## 1. Streamlit version
- **Decision**: 1.68.0 (released 2026-12-01).
- **Rationale**: 1.69.0 is five days old, and pins here are at least two weeks old. A dry run adds packages and
  changes none of the pinned ones.
- **Alternatives**: 1.69.0.

## 2. How the page gets data
- **Decision**: Over HTTP from the FastAPI app.
- **Rationale**: Matches the architecture, loads the search model once, and gives a real "unavailable" state.
  The page needs two programs running.
- **Alternatives**: Importing the search modules into the page (one program, but the model loads in the page and
  the API is bypassed).

## 3. Drawing the cards
- **Decision**: One `st.html` block holding a two-column grid. "Why this score" is the browser's own
  `<details>` element. Every value is passed through `html.escape`.
- **Rationale**: `st.html` does not read Markdown, so package text stays as written. `<details>` works by mouse,
  touch and keyboard with no code. *Checked*: markup in a value shows as text, and Enter opens the list.
- **Alternatives**: `st.markdown` (would treat `**text**` in a summary as formatting); `st.expander` per card
  (cannot sit inside the card's HTML).

## 4. Switching themes
- **Decision**: `styles.css` defines both sets of variables. The page adds a hidden element with
  `data-theme="light"` or `"dark"`, and the light set applies with `:root:has([data-theme="light"])`.
- **Rationale**: Keeps every colour in one file and follows the design's `data-theme` idea without a script
  changing the page's root element. *Checked*.
- **Alternatives**: Writing only the chosen colours from Python (hex values in two places).

## 5. Remembering the theme
- **Decision**: A cookie, written with `st.html(..., unsafe_allow_javascript=True)` and read with
  `st.context.cookies`. Anything other than `light` means dark.
- **Rationale**: A new visit to the plain address must remember the choice (FR-014). *Checked*: it survives a
  refresh and a new tab. The cookie is read when the visit starts; after that the session holds the choice.
- **Alternatives**: `?theme=light` in the address (lost on a visit to the plain address, and travels with shared
  links).

## 6. Search in the address, and the form
- **Decision**: `st.query_params` holds `q` and `ecosystem`. The box and button are an `st.form`, so Enter
  searches. The ecosystem chips are an `st.segmented_control`.
- **Rationale**: *Checked* for `q`: the address updates on submit and is read on a fresh run.

## 7. Contrast
- **Problem**: Some design colours are under 4.5:1 as small text, against FR-016 and the constitution.
- **Decision**: Keep them for rings, borders and tints. Add text shades only where needed:

| Text | Design colour (ratio) | Text shade (ratio) |
|---|---|---|
| Light LOW | `#1FB77A` (2.59) | `#0F7A50` (5.36) |
| Light MED | `#F2A900` (2.01) | `#8A5F00` (5.65) |
| Light HIGH | `#E5384F` (4.19) | `#C4213A` (5.79) |
| Light npm tag | `#1FB77A` (2.25) | `#0B6E47` (5.46) |
| Light PyPI tag | `#6C47FF` (3.94) | `#5530E0` (5.44) |
| Dark PyPI tag | `#8B5CF6` (3.46) | `#B49BFF` (6.32) |
| Light headline, coral end | `#FF8A5B` (2.12) | `#B8431A` (4.97) |

- **Rationale**: The smallest change that meets the rule. A test reads `styles.css` and checks the ratios.
- **Alternatives**: Changing the palette (moves away from the mockups); accepting the low contrast.

## 8. Where the mockup and the spec differ
- The hero pill says "PyPI + npm" without a count.
- The line under the headline becomes "Describe what you need in plain words. We'll show each match's size,
  dependencies and risk." The mockup says results are ranked by these, but they are ordered by meaning only.
- "sorted by relevance" is plain text, not a menu.
- No navigation, extra filter chips or "Add a package" box.

## 9. Last updated
- **Decision**: For each of the jobs `ingest` and `refresh_risk`, the latest `finished_at` with status
  `success` or `partial`; then the older of the two, as a UTC date. Unknown if either is missing.
- **Rationale**: The clarified rule. A stopped run is already recorded as `failed`.

## 10. Testing
- **Decision**: Pure functions are tested directly. `AppTest` drives the page with a pretend API client.
  Layout, keyboard use and the cookie are checked by hand with [quickstart.md](./quickstart.md).
- **Alternatives**: A browser test tool in the project (large, and more to learn).
