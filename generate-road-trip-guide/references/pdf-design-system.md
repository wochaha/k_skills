# PDF design system

This file is the single visual authority for multimodal travel-guide PDFs. Use
`output-contract.md` as the content-structure authority and this file only after
the guide content is structurally complete. Do not invent a one-off theme.

## Contents

1. Stage contract
2. Semantic emphasis
3. Markdown markup
4. Page and typography tokens
5. Tables, callouts, images, and links
6. Deterministic export
7. Visual and structural acceptance gates

## 1. Stage contract

Apply the resources in this order:

1. **Draft stage:** follow `output-contract.md` and start from
   `assets/guide-template.md`; iteratively edit Markdown, not PDF or generated HTML.
2. **Design stage:** read this file and use `assets/pdf-theme.css` unchanged.
3. **Export stage:** run `scripts/render_guide_pdf.cjs`; do not paste an ad-hoc
   Playwright or print-CSS script into the task workspace.
4. **Validation stage:** run `scripts/validate_guide.py`, render every PDF page
   to PNG, and visually inspect the page images.

Do not enter the design/export stage until Markdown-only validation and the independent budget audit pass. Generated HTML is a disposable rendering product of the approved Markdown. When content changes after export, update Markdown/workbook and restart at the relevant upstream gate; never patch the PDF directly.

Only override the theme when the user explicitly requests a different brand or
accessibility treatment. An override must preserve the semantic roles, link
annotations, image checks, page QA, and WCAG-readable contrast.

## 2. Semantic emphasis

Color communicates the direction of a fact, never importance alone. Text and
labels must still identify the category so the PDF remains understandable in
grayscale and for color-vision deficiencies.

| Role | CSS class | Foreground | Meaning | Typical content |
|---|---|---:|---|---|
| Transport | `focus-travel` | `#1D4ED8` | 行、交通、导航 | metro, bus, taxi, rail, flights, transfers, rental, driving, maps, airports |
| Accommodation | `focus-stay` | `#6D28D9` | 住、住宿 | property, room, check-in/out, luggage storage |
| Food | `focus-food` | `#A4510E` | 食、餐饮 | meals, restaurants, breakfast, ordering notes |
| Activity | `focus-play` | `#047857` | 玩、景点与活动 | attraction names, visits, tours, hikes |
| Money | `focus-money` | `#0F766E` | 费用与预算 | fares, prices, totals, deposits when not a warning |
| Risk | `focus-risk` | `#B91C1C` | 风险、禁止、必须确认 | non-refundable, unsafe, forbidden, early checkout |
| General | `focus-general` | `#334155` | neutral key fact | dates or facts that do not fit another role |

Classification priority is:

`risk > money > food > accommodation > transport > activity > row topic > general`

Rules:

- Never apply red to every `<strong>` element. Red is reserved for a concrete
  risk, prohibition, non-refundable condition, or mandatory confirmation.
- Use teal for prices and totals even when they appear in a transport,
  accommodation, food, or activity row.
- Use the row topic as the fallback. For example, an attraction name in a `玩`
  row is green unless it is itself a price or warning.
- Keep ordinary body copy dark gray. Bold only the smallest useful phrase, not
  a full paragraph or entire table cell.
- Links inside semantic emphasis inherit that role's color and stay underlined.
  Ordinary links remain standard dark blue.
- A normal guide containing transport, accommodation, food, activities, and a
  budget should visibly use at least five semantic roles. If one color accounts
  for most emphasized text, review the markup or classifier before delivery.

## 3. Markdown markup

Place this legend once near the top, after the title metadata and before the
first numbered section. The renderer injects it when absent, but keeping it in
Markdown makes the design intent explicit.

```html
<div class="emphasis-legend"><strong class="legend-title">重点颜色：</strong><span class="legend-chip focus-travel">行・交通 / 导航</span><span class="legend-chip focus-stay">住・住宿</span><span class="legend-chip focus-food">食・餐饮</span><span class="legend-chip focus-play">玩・景点 / 活动</span><span class="legend-chip focus-money">费用 / 预算</span><span class="legend-chip focus-risk">风险 / 必须确认</span></div>
```

Daily tables may keep plain topic values (`行、住、食、玩、备`). The renderer
normalizes them into labeled pills. Explicit markup is also accepted:

```html
<span class="topic-label topic-travel">行</span>
<span class="topic-label topic-stay">住</span>
<span class="topic-label topic-food">食</span>
<span class="topic-label topic-play">玩</span>
<span class="topic-label topic-prep">备</span>
```

Use Markdown bold for semantic atoms:

- attraction name plus duration;
- selected accommodation or booking condition;
- route or connection fact that drives the schedule;
- exact price/total;
- a short mandatory warning.

Do not manually add inline `style="color:..."`. The renderer assigns
`focus-*` classes using row topics and text semantics. Add an explicit
`focus-*` class only when automatic classification is wrong and the intended
role is unambiguous.

## 4. Page and typography tokens

The executable values live in `assets/pdf-theme.css`.

- Page: A4 portrait.
- Margins: top `12 mm`, right `10 mm`, bottom `14 mm`, left `10 mm`.
- Body: `9.15 pt`, line height `1.48`, CJK-first font stack headed by
  `PingFang SC` and `Hiragino Sans GB`.
- H1: `23 pt`, dark blue, bottom rule.
- H2: `16 pt`, pale teal band with a teal left rule.
- H3: `12.5 pt`, teal text with a light bottom rule.
- H4: `10.5 pt`, neutral dark gray.
- Footer: guide title at left; current and total page number at right.
- Preserve print backgrounds and colors. Never rasterize the whole document.

Avoid orphan headings. Keep headings with the next paragraph or table header.
Do not shrink body text to solve a layout defect; first adjust wrapping,
column width, cell padding, or page breaks.

## 5. Tables, callouts, images, and links

### Tables

- Use a dark teal header with white text, light blue-gray borders, and subtle
  alternating rows.
- Use `8.25 pt` table text, `1.38` line height, and at least `1.7 mm` cell
  padding. Do not set fixed row heights.
- Repeat table headers across pages and avoid splitting one row when it fits on
  a page.
- Keep time/topic/value columns compact and reserve width for activity text.
- Show `行、住、食、玩、备` as both text and colored pills; never use color
  without the character label.

### Callouts

- Use the amber callout box for an important lead, scope note, or caveat.
- Use red text inside it only for a concrete risk phrase.
- Do not use a large red background or multiple competing callout styles.

### Images and maps

- Embed local images as data URIs during export so the PDF is self-contained.
- Require every image to report a non-zero natural width before printing.
- Keep attraction photographs in a row compact, normally three images at about
  `31%` width each and no more than `125 px` high in table layout.
- Render journey-overview, transport-evidence, and daily-navigation screenshots at full cell width with a
  maximum height of `235 px`; map text must remain readable.
- Never substitute generated imagery for documentary attraction photos.

### Links

- Keep all user-facing external and local artifact links clickable.
- Set a file-based HTML base URL so relative workbook or companion-document
  links become valid PDF annotations.
- Do not replace anchors with plain colored text.

## 6. Deterministic export

Load the bundled workspace dependencies first and use the returned Node binary
and Node modules path. Then run:

```bash
NODE_PATH="$CODEX_NODE_MODULES" "$CODEX_NODE" \
  scripts/render_guide_pdf.cjs guide.md guide.pdf
```

Use `--chrome /absolute/path/to/chrome` only when automatic Chrome/Chromium
detection fails. Use `--css` only for an explicit user-approved theme override.

The renderer must perform these operations in order:

1. parse GitHub-flavored Markdown;
2. inline local images without changing remote photo URLs;
3. inject the standard legend if absent;
4. normalize daily topic cells into semantic pills;
5. assign one semantic role to every emphasized phrase;
6. wait for every image and fail on a broken image;
7. print atomically to A4 PDF with footer and page numbers;
8. emit a JSON summary containing image, link, and emphasis-role counts.

## 7. Visual and structural acceptance gates

Do not deliver until all gates pass:

- renderer reports `imageFailures: 0` and `requestFailures: 0`;
- the PDF has a non-zero page count and no literal Markdown `**` markers;
- every required booking, map, source, and companion-artifact link has a PDF
  URI annotation;
- semantic counts are not monochromatic; all content-present roles are visible;
- red is limited to genuine risks and mandatory actions;
- screenshots of the first page, one image-heavy daily page, the accommodation
  page, and the budget page show distinct semantic colors;
- every PDF page is rendered to PNG and checked for clipping, overlap, blank
  gaps, broken CJK glyphs, split photos, unreadable maps, and bad page breaks;
- budget numbers in the PDF match the audited workbook after export.

Keep QA PNGs and temporary PDFs outside the final output directory. Remove them
after inspection.
