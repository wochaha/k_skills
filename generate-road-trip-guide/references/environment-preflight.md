# Environment preflight

Use this reference after creating the per-guide root from `trip-workspace.md` and before any research or artifact production. Check capabilities, not just product names: a visible plugin that cannot complete its smoke test is unavailable for this task.

This is a per-trip host-readiness check. It is separate from `scripts/doctor.py`, which checks the installed skill package offline, and from `scripts/validate_guide.py`, which checks one completed guide. A passing package doctor does not satisfy this preflight.

## Contents

1. Status contract
2. Deliverable-to-capability matrix
3. Codex and Claude Code setup profiles
4. Feature switches and permissions
5. Local runtime baseline
6. Smoke tests
7. Missing-capability handling

## Status contract

- `PASS`: every requested core deliverable has a working primary path; optional absences do not affect the outcome.
- `DEGRADED`: a tested fallback preserves the requested outcome but changes a provider, workflow, fidelity, or editable format. State the change before production.
- `BLOCKED`: current research, a required map/image capture, XLSX calculation, or requested PDF/DOCX cannot be produced or validated. Stop production and report the minimum setup action.

Re-run the affected checks after a plugin/runtime installation, permission change, host restart, workspace move, browser update, or a new requested format. Reuse successful proof from the same unchanged session rather than repeating destructive or login-sensitive tests.

## Deliverable-to-capability matrix

| Requested work | Required capability | Preferred proof | Acceptable fallback | Block when |
|---|---|---|---|---|
| Current rules, fares, hotels, food | `web` | Search/open an authoritative live page | Interactive browser | Neither can access current sources |
| Every daily transport source, booking page, and route | `browser` | Open the operator/authority/agency and map pages, run an exact route/date/passenger query, inspect visible results, and capture a screenshot | Enabled Computer Use controlling a real browser | No tested interactive browser path for a material leg |
| Real-photo download | `downloads` + `browser` | Download a small permitted image and reopen it locally | Browser save/download through Computer Use | Downloads are disabled or files cannot be read |
| Budget workbook | `spreadsheet` | Create, recalculate, save, reopen, inspect formulas and render XLSX | A local workbook library plus a reliable recalculation/render path | Only CSV/manual arithmetic is available |
| Markdown source | local files/shell | Create, patch and reread UTF-8 Markdown | Host document editor with export | Workspace is read-only |
| Clickable PDF | `document` or Node + Chromium | Render CJK text and a hyperlink; verify PDF annotation | Pandoc/LibreOffice only after the same smoke test | CJK, images or links cannot be validated |
| DOCX | `document` | Create, reopen/render and verify CJK plus hyperlinks | docx library with LibreOffice render QA | Requested DOCX cannot be visually checked |
| Desktop-only interaction | `computer-use` | Inspect, click, type and screenshot the target app | Browser automation when equivalent | Required UI has no controllable surface |

`computer-use` is optional when Browser already completes every required visual step. It becomes required only for a target interaction that Browser cannot expose.

Treat `browser` as required for every guide, independent of whether the requested delivery list explicitly names `maps` or `images`. Route and service screenshots are evidence inside the guide, not optional output formats; a Markdown-only request therefore still requires Browser verification and capture.

## Codex setup profile

Inspect the available skill/tool catalog first. Prefer these capability families when present:

- Browser plugin/skill (`browser:control-in-app-browser`) for maps, booking pages, screenshots and downloads; the Chrome plugin is an acceptable equivalent when the user specifically wants Chrome.
- Web search/open tools for broad research and primary-source discovery.
- Spreadsheets plugin/skill plus its artifact/workbook tools for formula-bearing XLSX creation, inspection, recalculation and rendering.
- Documents skill and bundled workspace dependencies for DOCX/PDF creation and visual QA.
- Computer Use plugin/feature only for desktop UI steps that Browser cannot perform.
- Local shell/filesystem access and workspace-dependency discovery for bundled Python, Node, fonts and renderers.

Check that network access, local file writes, downloads, screenshots and the selected Browser/Computer Use feature are permitted. If a named plugin is absent, use the product's supported installation flow only when authorized; do not substitute a similarly named unverified plugin.

## Claude Code setup profile

Plugin and MCP names vary, so require one tested provider for each capability:

- A browser-automation MCP/tool such as Playwright or an equivalent visible-browser controller for maps, booking pages, screenshots and downloads.
- A web-search/fetch tool for current primary sources.
- An XLSX-capable skill, MCP or local library that preserves formulas and can save/reopen workbooks; pair it with LibreOffice or another renderer when the library cannot calculate or visually render.
- A DOCX/PDF tool or local document pipeline that preserves hyperlinks, embeds local images and supports CJK; common fallbacks are Pandoc and/or LibreOffice plus Chromium PDF printing.
- Filesystem and shell permissions for the chosen workspace.
- A desktop/Computer Use capability only when a required UI cannot be driven by browser automation.

Do not claim that “Claude Code supports XLSX/PDF” from shell access alone. Record the exact MCP/skill or local fallback that passed each smoke test. Package installation changes the environment; obtain the applicable authorization and prefer the smallest capability-specific addition.

## Feature switches and permissions

Check and record:

- outbound network and DNS access;
- interactive browser automation;
- downloads to the task workspace and permission to reopen those files;
- screenshot/image return support;
- local read/write access and enough free disk space;
- Computer Use enabled only when selected by the capability plan;
- login/cookie availability for pages whose actual dates, travelers or checkout totals require authentication;
- permission to execute local Node/Python and the document renderer.
- one writable per-guide root with Browser download/screenshot paths, canonical guide/budget paths, and no required output escaping the root.

Never request credentials in the guide. If login is required, use the host's user-controlled browser session and mark any inaccessible checkout total as pending under the booking-evidence rules.

## Local runtime baseline

Run `scripts/check_environment.py`. Prefer host-bundled runtimes over installing duplicates.

- Python 3.10 or newer for validators and the independent budget audit.
- Node.js 18 or newer when using the bundled PDF renderer or Node workbook/document tooling.
- Chrome/Chromium or a tested equivalent for browser-based PDF rendering.
- At least one readable CJK font family (for example PingFang, Noto Sans CJK, Microsoft YaHei or WenQuanYi).
- A writable workspace; recommend at least 1 GiB free for route screenshots, attraction photos and rendered QA pages.
- `zip`/`unzip` when packaging is requested.
- LibreOffice/Pandoc are optional when host spreadsheet/document tools already pass; otherwise they may be required for recalculation or visual rendering.

Example:

```bash
python scripts/check_environment.py \
  --platform codex \
  --workspace "$PWD" \
  --deliverables md,xlsx,pdf,docx,maps,images \
  --capabilities web,browser,downloads,spreadsheet,document,computer-use \
  --node /absolute/path/to/node
```

## Smoke tests

Use disposable files and close/delete them after the check.

1. **Web:** open one authoritative public page and confirm current content is retrievable.
2. **Browser/transport:** open one operator/timetable or booking page and the selected map/transit provider, run an exact sample route/date query through the visible UI, and take readable screenshots. Do not rely on a search snippet or undocumented route URL.
3. **Download:** download one small permitted image or result capture into `<trip-root>/tmp/`, verify a nonzero file and reopen it, then delete it.
4. **Spreadsheet:** create a tiny XLSX containing inputs, `=SUM(...)`, a per-person division and a number format; recalculate, save, reopen, inspect the formula/value, render it, then delete it.
5. **Document:** render a one-page CJK sample containing a local image and external hyperlink to PDF; inspect the page and verify a URI annotation. If DOCX is requested, reopen/render that DOCX too.
6. **Computer Use:** only when selected, verify app inspection, one harmless click/type action and a screenshot without changing external state.

## Missing-capability handling

- Prefer an already installed equivalent over adding dependencies.
- Name the missing capability, affected deliverable, recommended platform-specific provider class, fallback and risk.
- Do not invent plugin IDs or installation commands. Use the host's tool catalog and official install surface.
- Do not silently downgrade XLSX to CSV, omit route screenshots, turn a clickable PDF into images, or replace real photos with generated images.
- If only an optional output is blocked, ask whether to omit it only when omission materially changes the requested delivery; otherwise use a tested equivalent format and disclose it.
- Keep the final user-facing preflight summary short. Do not place tool diagnostics, installation logs or feature-switch details inside the travel guide.
