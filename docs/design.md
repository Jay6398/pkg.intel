# Design guide: Acid Night (dark, default) and Lilac Pop (light)

The app has two themes. **Dark is the default.** Users can switch to light with a toggle (section 10). Section 1 lists the dark colours, section 10 the light ones.

The look for Package Intelligence. Dark, neon, modern. Mockups live in `docs/design/`:

- `dark-search.png`
- `dark-package.png`
- `light-search.png`, `light-package.png`, `theme-toggle.png`

Brand files (logo, icon, favicons) are in `assets/brand/`.

When a mockup and this file disagree, the mockup wins for layout and this file wins for exact values.

## 1. Colours

| Role | Hex | Use |
|---|---|---|
| Background | `#0B0B12` | Page background |
| Card | `#14141F` | Cards, panels, inputs |
| Border | `#262637` | Card borders, dividers |
| Border strong | `#3A3A55` | Search box, install box |
| Text | `#F2F2F7` | Main text |
| Text soft | `#B9B9CF` | Secondary text, small data |
| Text muted | `#8A8AA3` | Hints, labels |
| Primary (lime) | `#C6FF3D` | Main buttons, active chips, highlights |
| Accent (violet) | `#8B5CF6` | Gradients, PyPI tag, graph links |
| Low risk | `#3DFFB0` | Risk 0 to 33 |
| Medium risk | `#FFC53D` | Risk 34 to 66 |
| High risk | `#FF4D6D` | Risk 67 to 100 |

Text on the lime button is `#0B0B12`, never white.

Backgrounds use one or two soft blurred blobs: violet `rgba(139,92,246,.45)` top right, lime `rgba(198,255,61,.18)` left. No more than two.

## 2. Type

- Headings and body: **Space Grotesk** (weights 400, 500, 700). Big titles use letter spacing of about -0.03em to -0.04em.
- Numbers, install commands, tags, small data: **JetBrains Mono**.
- Hero headline: 64px on desktop. Package name: 56px. Card title: 22px. Body: 15px.

Load both from Google Fonts. Keep a system fallback.

## 3. Shape and spacing

- Cards: radius 20 to 24px, 1px border `#262637`.
- Chips, nav and tags: full pill (radius 999px). Small tags use radius 6px.
- Buttons: radius 12 to 14px.
- Page width: max 1120px, side padding 40px (16px on phones).
- Gaps between cards: 16px.

## 4. Key components

**Risk ring.** A circle drawn with `conic-gradient`. The coloured arc is the score as a percent, the rest is `#262637`. An inner circle in the card colour sits on top. The score is inside, with a label below: LOW, MED or HIGH. Never show colour alone.

```html
<div style="width:78px;height:78px;border-radius:50%;
  background:conic-gradient(#3DFFB0 0 18%, #262637 0);
  display:flex;align-items:center;justify-content:center">
  <div style="width:62px;height:62px;border-radius:50%;background:#14141F;
    display:flex;flex-direction:column;align-items:center;justify-content:center">
    <span style="font-size:22px;font-weight:700">18</span>
    <span style="font-size:9px;color:#3DFFB0;letter-spacing:.08em">LOW</span>
  </div>
</div>
```

The arc percent and colour come from the score. Use the thresholds above.

**Search box.** Card colour, border `#3A3A55`, radius 20px, a soft glow: `0 0 0 4px rgba(198,255,61,.08), 0 12px 40px rgba(139,92,246,.25)`. Lime "Search" button inside on the right.

**Filter chips.** Pills. Active chip is lime with dark text. Inactive chips have a `#262637` border on the card colour.

**Result card.** Risk ring on the left. Name, ecosystem tag, one-line summary, and a mono line like `28 MB · 0 deps · 2w ago` on the right. On hover: border turns lime and the card lifts 2px.

**Ecosystem tags.** PyPI: violet text on a 20% violet background. npm: green `#3DFFB0` on a 15% green background.

**Install box (package page).** Mono text with a lime `$` prompt and a lime "Copy" button.

**Dependency graph.** (As built, 2026-12-26: drawn with HTML links and turned boxes, because Streamlit removes SVG; one direction at a time, in columns; no dashed optional lines, as optional dependencies are not stored. Similar-package cards show LOW, MED or HIGH under the score.) Dark radial background. The main package is a glowing lime circle. Optional dependencies: violet outline, dashed lines. Dependents: green outline, solid lines.

**Score breakdown bars.** 8px tall pills. A part adding half or more of its points, and any open vulnerability, uses an amber to orange gradient; the rest are green.

## 5. Motion

Keep it small: 200ms ease on hover for borders and lift. No page-load animation in v1.

## 6. Accessibility

- Text contrast stays at or above 4.5:1 on the card and background colours.
- Risk is always shown as number plus label plus colour.
- Every button and link has a visible focus outline in lime.
- Respect the reduced-motion setting by turning off the hover lift.

## 7. Streamlit notes

Streamlit alone cannot draw the risk ring, glow or gradients. Use both:

1. A theme file, `.streamlit/config.toml`:

```toml
[theme]
base = "dark"
primaryColor = "#C6FF3D"
backgroundColor = "#0B0B12"
secondaryBackgroundColor = "#14141F"
textColor = "#F2F2F7"
font = "sans serif"
```

2. A CSS file, `src/ui/styles.css`, loaded with `st.html`. It sets the fonts, card style, chips and hover effects.
3. Small HTML snippets rendered with `st.html` (it does not read Markdown, so package text stays plain) for the risk ring, result cards and install box. Keep them in one file, `src/ui/components.py`, as functions like `risk_ring(score)`.

Build the risk-ring colour logic in one function so thresholds live in one place.

## 8. Phones

Under 700px wide: result cards go to one column, filter chips scroll sideways, the hero headline drops to 40px, and the package page tiles stack in two columns.

## 9. Alternative palettes

Neon Bubblegum is on the palette mockup and is not used. Lilac Pop is the light theme. All colours come from CSS variables (section 10), so any palette can be swapped in later.

## 10. Themes: dark (default) and light

### 10.1 Rules
- **Default is dark.** First-time visitors always see dark, even if their device is set to light.
- A **theme toggle** sits in the top right of the header, next to the sync status. It is a small pill with a moon icon (dark) and a sun icon (light). Tooltip: "Switch theme". It has a visible focus outline and an accessible label.
- The choice is **remembered** for the next visit.
- Switching is instant, with no page reload and no layout change. Only colours change.
- Both themes must pass the contrast rules in section 6.

### 10.2 Light palette (Lilac Pop)
Mockups: `light-search.png`, `light-package.png` in `docs/design/`.

| Role | Dark (default) | Light |
|---|---|---|
| Background | `#0B0B12` | `#F6F3FF` |
| Card | `#14141F` | `#FFFFFF` |
| Border | `#262637` | `#E4DDFF` |
| Border strong | `#3A3A55` | `#D2C8FF` |
| Text | `#F2F2F7` | `#15122B` |
| Text soft | `#B9B9CF` | `#4A4570` |
| Text muted | `#8A8AA3` | `#6B6590` |
| Primary | `#C6FF3D` (lime) | `#6C47FF` (violet) |
| On primary (button text) | `#0B0B12` | `#FFFFFF` |
| Accent | `#8B5CF6` | `#FF8A5B` (coral) |
| Low risk | `#3DFFB0` | `#1FB77A` |
| Medium risk | `#FFC53D` | `#F2A900` |
| High risk | `#FF4D6D` | `#E5384F` |

Other differences in light mode:
- The headline gradient runs violet to coral. In dark it runs lime to violet.
- The risk ring track is `#E4DDFF` and its centre is white.
- Blurred blobs are violet and coral at low opacity.
- npm tag: `#1FB77A` text on a 15% green background. PyPI tag: `#6C47FF` text on a 20% violet background.
- Logo: dark theme uses `logo-horizontal-dark-mode`, light theme uses `logo-horizontal-light-mode`. The icon and favicon are the same in both.

### 10.3 Implementation with CSS variables
Never write a hex colour inside a component. Components use only variables. The theme is set by an attribute on the root element.

```css
:root, [data-theme="dark"] {
  --bg: #0B0B12;  --card: #14141F;  --border: #262637;  --border-strong: #3A3A55;
  --text: #F2F2F7;  --text-soft: #B9B9CF;  --text-muted: #8A8AA3;
  --primary: #C6FF3D;  --on-primary: #0B0B12;  --accent: #8B5CF6;
  --risk-low: #3DFFB0;  --risk-med: #FFC53D;  --risk-high: #FF4D6D;
  --ring-track: #262637;  --ring-center: #14141F;
  --hero-gradient: linear-gradient(90deg, #C6FF3D, #8B5CF6);
  --blob-a: rgba(139,92,246,.45);  --blob-b: rgba(198,255,61,.18);
}
[data-theme="light"] {
  --bg: #F6F3FF;  --card: #FFFFFF;  --border: #E4DDFF;  --border-strong: #D2C8FF;
  --text: #15122B;  --text-soft: #4A4570;  --text-muted: #6B6590;
  --primary: #6C47FF;  --on-primary: #FFFFFF;  --accent: #FF8A5B;
  --risk-low: #1FB77A;  --risk-med: #F2A900;  --risk-high: #E5384F;
  --ring-track: #E4DDFF;  --ring-center: #FFFFFF;
  --hero-gradient: linear-gradient(90deg, #6C47FF, #FF8A5B);
  --blob-a: rgba(139,92,246,.30);  --blob-b: rgba(255,138,91,.22);
}
```

Dark is the `:root` fallback, so a missing or broken theme value still shows dark.

### 10.4 Streamlit specifics
Streamlit's own widgets (the text box, select boxes) take their colours from `.streamlit/config.toml`, which is fixed at start-up. So:

1. Keep `config.toml` on the **dark** theme (section 7). This makes dark the default.
2. Build the toggle with `st.session_state["theme"]`, defaulting to `"dark"`.
3. On every run, load `styles.css` and add a hidden element with the matching `data-theme` value. The light variables apply with `:root:has([data-theme="light"])`. One function, `apply_theme()`, in `src/ui/theme.py` does this.
4. Style Streamlit's native widgets with the same variables in `src/ui/styles.css`, so they follow the toggle too.
5. The choice is remembered in a small browser cookie, `theme`. Do not use a login for this.
6. Return the correct logo file from the same `apply_theme` function.

Test both themes on every screen: search results, package page, add-package states, and the empty and error states.

### 10.4a Shades for small text (decided 2026-12-26)

Some colours above are under 4.5:1 as small text. They stay for rings, borders and tints. Text uses these:

| Text | Shade |
|---|---|
| Light LOW and npm tag | `#0B6E47` |
| Light MED | `#8A5F00` |
| Light HIGH | `#C4213A` |
| Light PyPI tag | `#5530E0` |
| Dark PyPI tag | `#B49BFF` |
| Light headline, coral end | `#B8431A` |

The header date and the line under the headline use the soft text colour, because muted text is too faint over
the blobs.

### 10.5 Streamlit's built-in menu
Streamlit has its own settings menu with a theme option. Hide that menu, or ignore it, so users see only one toggle. Using two toggles that disagree is confusing.

### 10.6 Acceptance checks
- A new visitor sees dark.
- The toggle switches every component, with no leftover dark or light patches.
- The choice survives a refresh.
- Risk is still shown as number plus label plus colour in both themes.
- No component contains a raw hex colour.
