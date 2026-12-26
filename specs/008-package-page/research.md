# Research: Package Page

*Checked* means tried on 2026-12-26 with Streamlit 1.68.0 in headless Edge, in a throwaway environment.

## 1. Moving between the views
- **Decision**: Ordinary links that change the address.
- **Rationale**: *Checked*: they open in the same tab, work by keyboard, and the browser's Back button works. Each
  one starts a fresh visit, so refresh and sharing behave the same way.
- **Alternatives**: Streamlit buttons (cannot sit inside a card's HTML); Streamlit's multipage folder.

## 2. Drawing the graph
- **Decision**: Packages are links placed by position; lines are thin boxes turned to the right angle.
- **Rationale**: *Checked*: Streamlit removes SVG completely, while these survive and can use CSS variables.
- **Alternatives**: SVG (removed); SVG as a picture (no links, and colours would be written in Python);
  `st.graphviz_chart` (not clickable); a graph component (needs JavaScript and a new dependency).

## 3. Layout
- **Decision**: Columns by distance, the package on the left, nearest first, at most 40 others. Only lines between
  neighbouring columns are drawn. The drawing scrolls inside its own card.
- **Rationale**: Simple maths that can be tested without a browser.
- **Alternatives**: A circular or force layout (harder to read and test).

## 4. Copy button
- **Decision**: A button with a short fixed script; the command is read from an attribute.
- **Rationale**: *Checked*, also after a rerun. No package text is placed inside the script.

## 5. Similar packages
- **Decision**: `search_store.nearest` with the package's stored embedding, same ecosystem, itself left out,
  below `MIN_CLOSENESS` dropped.
- **Rationale**: No search model is needed, so it is quick.

## 6. Score bars
- **Decision**: The API gives each part the most it could add (`max`), scaled like the points when other parts are
  unknown. The bar is `points / max`.
- **Rationale**: Keeps score arithmetic out of the page.

## 7. The sentence beside the ring
- **Decision**: The label, then the reasons of the two parts that add the most. With no points: "No risk found in
  the parts that could be measured."
- **Rationale**: It cannot claim more than the score does.

## 8. Differences from the mockup
- No dashed "optional" lines: optional dependencies are not stored.
- The header keeps the theme toggle beside "Back to results".
- One direction is drawn at a time (clarified).
- Similar cards add LOW, MED or HIGH under the score: risk is never shown by colour alone (constitution VI).
