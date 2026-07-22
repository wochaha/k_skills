---
name: generate-road-trip-guide
description: Create, revise, validate, or export research-backed multimodal travel guides for mainland China and international destinations. Use for 旅游攻略、自由行、非自驾游、公共交通旅行、跨城或跨国行程、逐日食住行玩、公交地铁打车、高铁飞机衔接、住宿预订、预算、Markdown/XLSX/PDF，或显式自驾、road trip、self-drive itinerary。 Unless the user explicitly requests traveler-driven transport, exclude self-drive and compare credible-source-backed walking, transit, taxi/ride-hail, private transfer, rail/coach/ferry, and flight options by party price, door-to-door time, and connection risk. Require controlled-browser verification and row-local transport evidence for every movement leg, and keep all guide materials in one per-trip workspace.
---

# Generate Multimodal Travel Guide

Produce an executable trip dossier rather than an attraction list. Research current facts, choose transport leg by leg, schedule each day door-to-door, reconcile the budget, and deliver auditable artifacts.

## Operating invariants

Keep these rules in context throughout the task:

1. **Default to non-self-drive.** Unless the user explicitly asks to drive an owned or rental vehicle, set `transport=non-self-drive`, `traveler-driving=no`, and `vehicles=0`. Exclude traveler-driven cars from route and budget candidates. Taxi, licensed ride-hail, shuttle, tour vehicle, and chauffeur-driven transfer remain eligible.
2. **Verify every movement with a controlled browser.** Open the actual authority, operator, booking/authorized-seller, quote/tariff, and map/transit pages for the exact endpoint/date/passenger scope. Search snippets, model memory, and unvisited URLs never pass.
3. **Put evidence in the executing row.** Every actual movement must appear as a chronological daily-table `行` row with a unique `transport-leg` marker, execution details, direct sources, retrieval date, source-register ID, risk/fallback, and the mode-appropriate row-local screenshot. An overview or source register never substitutes for row-local evidence.
4. **Use one per-trip root.** Create it before research. Keep every retained source, Browser capture, download, editable source, calculation, deliverable, and QA report inside it.
5. **Maintain one source per concern.** Author content only in `guide/travel-guide.md`; calculate only in `budget/travel-budget.xlsx`; register evidence in `research/source-register.md`; treat PDF/DOCX/HTML as derived outputs.
6. **Stop rather than invent.** Mark a material leg or requested deliverable `BLOCKED` when no tested controlled-browser/evidence/rendering path can satisfy the contract.

## Three diagnostic layers

Do not conflate package health, host readiness, and guide correctness.

| Layer | Run when | Command / authority | What it proves |
|---|---|---|---|
| Skill package doctor | After installing or editing this skill, or when resource drift is suspected | `python scripts/doctor.py`; add `--json` for machine-readable output | Resource graph, progressive-disclosure limits, metadata alignment, script syntax/CLI loading, and offline smoke tests. It does **not** prove live network, Browser login, or current availability. |
| Per-trip environment preflight | After creating the trip root and before research | `references/environment-preflight.md`; `scripts/check_environment.py` plus its real smoke tests | The current host can browse, capture, download, calculate, render, and write the requested artifacts. Browser is mandatory even for Markdown-only trips. |
| Artifact validation | After drafting and again after export | `references/output-contract.md`; `scripts/audit_budget.py`; `scripts/validate_guide.py`; PDF QA in `references/pdf-design-system.md` | The specific guide, evidence, budget, links, storage boundaries, and fixed-format output satisfy the contract. |

Do not run the package doctor on every trip when the installed skill is unchanged. Do not use a passing doctor as a substitute for the per-trip preflight or live Browser verification.

## Resource router

Load only the authority needed for the current stage; do not read all references at task start. Re-read a stage authority immediately before producing or validating that stage's artifact. Every reference is linked directly here to keep disclosure one level deep.

| Stage or condition | Load / execute |
|---|---|
| Create or reuse the single guide store | `references/trip-workspace.md`; `scripts/init_trip_workspace.py` |
| Map requested outputs to host capabilities and smoke-test them | `references/environment-preflight.md`; `scripts/check_environment.py` |
| Research current safety, entry, operating, and price facts | `references/research-and-safety.md` |
| Design or verify any movement leg | `references/transportation-and-connections.md` |
| Handle traveler-driven segments in mainland China only | `references/china-domestic.md` in addition to the transport reference |
| Select or revise accommodation | `references/accommodation-and-bookings.md` |
| Name restaurants or meal products | `references/food-and-dining.md` |
| Draft sections, markers, daily tables, screenshots, or guide QA | `references/output-contract.md`; start from `assets/guide-template.md` |
| Build or change any budget figure | `references/budget-model.md`; `scripts/audit_budget.py` |
| Export or inspect PDF | `references/pdf-design-system.md`; `assets/pdf-theme.css`; `scripts/render_guide_pdf.cjs` |
| Validate the completed guide or PDF | `scripts/validate_guide.py` |

## Workflow

### 1. Normalize the brief

Resolve origin, exact stops, dates/deadlines, party/rooms/luggage, ages and accessibility, walking/transfer tolerance, pace, budget, prohibited modes, and requested formats. Ask only when the answer changes legality, feasibility, or material cost; otherwise state a reversible assumption.

Use `pace=leisure` when unanswered. Apply its 08:30 hotel-departure and 23:00 hotel-arrival window only to destination touring days, not fixed outbound/return access days.

For explicit self-drive or mixed trips, collect drivers, own/rental basis, vehicle fit, daily driving tolerance, and return geometry. Start from four travelers per vehicle and verify luggage, child seats, mobility aids, and route conditions before fixing the count.

### 2. Create the trip root

Read `references/trip-workspace.md`, then run `scripts/init_trip_workspace.py`. For a revision, inspect `manifest.json` and reuse the matching root. Never reuse a same-named directory without verifying its identity.

Use this source-of-truth map:

| Concern | Canonical location |
|---|---|
| Trip identity and artifact inventory | `manifest.json` |
| Narrative, itinerary, citations, and local links | `guide/travel-guide.md` |
| Claims and retained Browser evidence | `research/source-register.md` plus `research/` subfolders |
| Arithmetic and scenarios | `budget/travel-budget.xlsx` |
| User-facing fixed formats | `deliverables/` |
| Validation reports and page renders | `qa/` |
| Disposable rendering intermediates | `tmp/` |

### 3. Preflight the current host

Read `references/environment-preflight.md`. Inventory actual tools and permissions, run `scripts/check_environment.py`, then perform the documented live smoke tests. Record `PASS`, `DEGRADED`, or `BLOCKED` under `qa/`. Require a working Browser/in-app-browser path for every trip because every selected movement leg needs visible interactive verification and capture.

Proceed in `DEGRADED` mode only when a tested fallback preserves the requested outcome. Do not silently install plugins/packages, enable privileged features, omit screenshots, replace XLSX with CSV, or turn a clickable PDF into page images.

### 4. Research and choose transport before filling days

Read `references/research-and-safety.md` and `references/transportation-and-connections.md`. Decompose the trip into exact-POI legs including first/last mile. For every material leg, compare at least two feasible candidates after hard-filtering legality, schedule, accessibility, luggage, and deadline failures. If only one survives, retain the evidence-backed rejection reasons.

Compare raw whole-party price, complete door-to-door time, transfer/buffer and connection risk; also consider evidence strength, comfort, baggage, accessibility, and flexibility. For a balanced request, price `30%`, time `35%`, and connection risk `35%` are only a transparent decision aid, never false precision. Select one execution basis and one actionable fallback for a high-consequence or low-frequency leg.

For each selected leg, use Browser control to run the exact query and save the capture inside the trip root:

- self-drive: exact navigation screenshot; use Gaode/Amap in mainland China and a reliable disclosed provider elsewhere;
- metro/bus/tram/local rail: exact transit-directions screenshot; use Gaode/Amap in mainland China and Google Maps outside mainland China unless an official/local planner is demonstrably better;
- taxi/ride-hail/private transfer: exact road route plus visible tariff, app estimate, fixed quote, or agency product price for the same scope;
- flight/intercity rail/coach/ferry/shuttle: dated official/authorized result showing operator, service number, exact terminals/stations, departure/arrival, and fare/class scope when quoted;
- walking: route link, distance, and time; add a screenshot when access, safety, weather, or wayfinding is non-obvious.

Use official authorities/operators first. Use an authorized retailer, licensed travel agency, major OTA, or exact commercial product only when it identifies the actual route/product/date/price basis, and label the relationship. Generic advertisements and aggregators are discovery only.

### 5. Draft the executable guide

Read `references/output-contract.md` and copy the structure from `assets/guide-template.md` without retaining placeholders. Build the route-leg manifest before the daily tables.

Use chronological `时间 | 主题 | 活动内容 | 全队费用` tables. Treat `食、住、行、玩、备` as topic values. Every `行` row must include exact endpoints, mode/service or line, departure/arrival or door-to-door duration, whole-party cost, planning buffer, connection/route risk, fallback, Browser-opened source, retrieval date, source-register ID, row-local screenshot, and:

```html
<!-- transport-leg: id=D2-L3; mode=intercity-rail; evidence=official-booking+map; browser-verified=yes -->
```

Use `transport-evidence-exempt` only for processing without movement, such as security or waiting when the movement is recorded elsewhere. Never exempt an actual walk, taxi, bus, metro, train, flight, ferry, transfer vehicle, or drive.

Load accommodation and food references only when working on those sections. Keep named stays, restaurants, activities, prices, route endpoints, and daily rows synchronized after any change.

### 6. Build and audit the budget

Read `references/budget-model.md`. Build formulas in `budget/travel-budget.xlsx`, covering every selected leg and avoiding per-person/per-party duplication. Run `scripts/audit_budget.py`, reconcile every mismatch in the workbook, then copy only approved totals, units, formulas, and caveats into Markdown.

For `traveler-driving=no`, keep `vehicles=0` and exclude rental, fuel/charging, toll, parking, and driving-deposit lines. Price taxi/private-transfer products according to their quoted per-ride, per-party, or per-person unit.

### 7. Validate, export, and deliver

Run Markdown/workspace validation and the budget audit before fixed-format export. When PDF is requested, read `references/pdf-design-system.md`, use `assets/pdf-theme.css` through `scripts/render_guide_pdf.cjs`, and never patch the PDF directly.

Run the guide validator with the actual expectations and save the JSON report under `qa/`:

```bash
python scripts/validate_guide.py <trip-root>/guide/travel-guide.md \
  --trip-root <trip-root> \
  --region mainland-china \
  --expected-transport-legs <count> \
  --expected-self-drive-legs <count> \
  --expected-attractions <count> \
  --expected-travelers <count>
```

Use `--region international` when applicable and `--expected-vehicles` only when `traveler-driving=yes`. Open every row-local transport capture at delivery size. Render and inspect every PDF/DOCX page, verify local files and clickable links, scan workbook errors, update `manifest.json` and the source register, and empty `tmp/`.

Do not deliver while any requested core capability is `BLOCKED`, any movement lacks Browser-verified row-local evidence, any retained material escapes the trip root, any selected price/rule lacks dated claim coverage, the route/profile/budget disagree, or a derived artifact fails visual/link/CJK checks.

## Skill maintenance

After editing the skill package, run:

```bash
python scripts/doctor.py --strict
```

Use `--json` or `--output <path>` in CI or automated review. Fix failures before using the skill; review warnings instead of treating them as proof of live task readiness. The doctor uses temporary directories for smoke tests and must not create a trip workspace or modify user materials.
