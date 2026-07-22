# Per-guide workspace contract

Create one unique storage root for each guide before research. Keep every retained source, Browser capture, downloaded asset, editable source, calculation, export, and QA result for that guide inside this root. Do not scatter trip files across the task workspace, Downloads, desktop, or unrelated output folders.

## Contents

1. Root selection and identity
2. Required layout
3. Source register
4. File routing
5. Lifecycle and cleanup

## Root selection and identity

Use a user-selected folder when supplied. Otherwise create:

- `<task-workspace>/outputs/<trip-id>/` when the host reserves `outputs/` for user-facing deliverables and retained evidence;
- `<task-workspace>/trip-guides/<trip-id>/` in other hosts.

Build `trip-id` as `<start-date>-<destination-slug>` and add a short collision suffix only when the path already belongs to another trip. Sanitize path-unsafe characters. Never reuse a same-named directory without checking its `manifest.json`.

For revision work, locate and reuse the matching existing root. If multiple roots plausibly match and choosing one risks mixing trips, ask the user which root is authoritative.

Create `manifest.json` first with:

```json
{
  "schema_version": 1,
  "trip_id": "2026-10-01-shanghai-hangzhou",
  "title": "Shanghai-Hangzhou trip",
  "travel_window": {"start": "2026-10-01", "end": "2026-10-05"},
  "travelers": 2,
  "transport": "non-self-drive",
  "traveler_driving": false,
  "vehicles": 0,
  "requested_deliverables": ["md", "xlsx", "pdf"],
  "workspace_created_at": "2026-07-23T12:00:00+08:00",
  "editable_guide": "guide/travel-guide.md",
  "budget_workbook": "budget/travel-budget.xlsx",
  "source_register": "research/source-register.md",
  "deliverables": []
}
```

Update the manifest when the trip profile, canonical filenames, or final deliverables change. Use relative paths inside the root so the folder remains portable.

Initialize the root with the bundled script rather than hand-creating its structure:

```bash
python scripts/init_trip_workspace.py \
  --workspace <task-workspace> \
  --start-date 2026-10-01 \
  --end-date 2026-10-05 \
  --destination "Shanghai-Hangzhou" \
  --travelers 2 \
  --transport non-self-drive \
  --deliverables md,xlsx,pdf
```

Pass `--parent` when the host uses another approved output parent. The script creates a collision-safe suffix instead of overwriting an existing trip root. For an existing-guide revision, inspect its manifest and reuse that root without rerunning initialization.

## Required layout

```text
<trip-root>/
├── manifest.json
├── guide/
│   └── travel-guide.md
├── research/
│   ├── source-register.md
│   ├── transport/
│   ├── bookings/
│   ├── maps/
│   ├── attractions/
│   └── food/
├── budget/
│   ├── travel-budget.xlsx
│   ├── audit-input.json
│   └── audit-result.json
├── deliverables/
│   ├── travel-guide.pdf
│   └── travel-guide.docx
├── qa/
│   ├── validation.json
│   └── rendered-pages/
└── tmp/
```

Use the fixed initializer layout so every stage has a predictable destination; unused subfolders may remain empty. Always keep `guide/`, `research/`, `qa/`, `manifest.json`, and `research/source-register.md`. Keep `tmp/` inside the root during production and remove it or leave it empty before delivery.

## Source register

Register every material external source and retained capture in `research/source-register.md`. Use one row per claim-source relationship, not one row per domain:

| Source ID | Category / leg or POI | Claim supported | Provider and page title | Direct URL | Retrieved with Browser | Query scope and retrieved at | Local capture | Evidence class | Recheck |
|---|---|---|---|---|---|---|---|---|---|

- Use stable IDs such as `TR-D2-L3-01`, `HT-04-01`, or `AT-07-02` and cite them in working notes when useful.
- Record `yes` under Browser only after the page was actually opened and inspected with the controlled browser. Every selected vehicle-based transport leg must have its row-local route/timetable/booking screenshot stored under `research/transport/` or `research/maps/` and linked in the register; keep additional dynamic/login-bound captures under the matching category.
- Record exact endpoints, date, passengers, room/guest count, fare class, or other visible query scope. A URL without claim coverage and query scope is not a completed source entry.
- Keep the source register user-readable. Do not include cookies, credentials, hidden session data, internal chain-of-thought, raw tool traces, or unrelated browsing history.

## File routing

- Set Browser downloads and screenshots to the relevant directory inside `research/` whenever the tool allows. If the browser forces another download location, verify the file, move the retained copy into the trip root immediately, register it, and remove only the task-created stray copy after resolving its exact path.
- Store route screenshots and transit captures under `research/maps/` or `research/transport/`; booking checkout evidence under `research/bookings/`; licensed/attributed attraction images under `research/attractions/`; restaurant evidence under `research/food/`.
- Store the canonical narrative only at `guide/travel-guide.md` and the canonical calculation workbook only at `budget/travel-budget.xlsx`. Generated HTML is temporary and belongs in `tmp/`.
- Store delivery formats only under `deliverables/` and validation reports/page renders only under `qa/`.
- Use relative Markdown links from `guide/travel-guide.md` to local assets. Never link to a browser cache, system temp path, or file outside the trip root.
- Deduplicate identical downloads by content when practical, but never reuse one screenshot as evidence for different transport queries unless it visibly covers both and the source register says so.

## Lifecycle and cleanup

1. Resolve and create the root and manifest.
2. Create the source register and required subfolders.
3. Direct all research, Browser captures, downloads, drafting, calculations, exports, and QA into the root.
4. Before export, audit local links and confirm every retained file resolves inside the root.
5. Before delivery, remove incomplete downloads, duplicate previews, disposable HTML, temporary scripts, and stale page renders; update the manifest and source register.
6. Run `scripts/validate_guide.py --trip-root <trip-root> ...` and save its JSON output to `qa/validation.json`.
7. Visually inspect every row-local transport capture and store the result under `qa/`; confirm readable route/service details and that the leg ID/date/query matches the source-register row.
8. Deliver the self-contained root or its requested files. If packaging is requested, archive the root without changing its internal paths.

Do not pass final QA when canonical files or referenced local assets live outside the root, the source register is missing, Browser evidence lacks a registered capture where needed, or the manifest points to stale paths.
