# Output contract

This file is the single authority for guide content and section structure. Use
`pdf-design-system.md` as the separate visual authority only during PDF styling,
export, and visual QA.

## Contents

1. Editable-source lifecycle
2. Required section order and booking tables
3. Trip profile, pace, transport, and daily-table contract
4. Transport evidence, attraction, food, and budget requirements
5. PDF requirements

## Editable-source lifecycle

- Create the unique root required by `trip-workspace.md`; keep every retained research item, Browser capture, local asset, canonical source, export, and QA result inside it.
- Start with `<trip-root>/guide/travel-guide.md`; make every content, itinerary, citation, image and route revision there.
- Keep calculations in `<trip-root>/budget/travel-budget.xlsx`, audit them independently, then copy only reconciled core totals, units, formulas and caveats into Markdown. Do not manually maintain a parallel authoritative calculation table in Markdown.
- Permit generated HTML only in `<trip-root>/tmp/` as a disposable preview/render input compiled from the current Markdown. Do not maintain content separately in HTML and Markdown.
- Run Markdown-only validation before generating the delivery PDF or DOCX. PDF/DOCX are derived outputs, never authoring sources.
- After any post-export content change, update Markdown/workbook and regenerate all affected derived formats. Never patch PDF text, links or totals directly.
- Keep the editable Markdown in the delivery set unless the user explicitly opts out.

## Required section order

1. Title, travel window, declared touring pace, party size, transport profile, research date, and trip-root identifier.
2. Preparation checklist: documents, clothing, medicines, electronics, luggage/accessibility, and mode-specific gear.
3. Local prohibitions, etiquette, payment/tipping, food, transit/taxi, and driving traps when applicable.
4. Booking overview: selected transport, accommodation, insurance, connectivity, payment, and rental/own car only when explicitly selected.
5. Transport candidate comparison, selected services, Browser-verified sources, and connection-risk notes.
6. Itinerary overview and mode/route rationale.
7. Ordered journey overview; add total road map evidence only for self-drive portions.
8. Route-leg manifest and daily transport summary.
9. Chronological daily `食、住、行、玩` tables.
10. Accommodation and food quick reference.
11. Tickets and activity-price quick reference.
12. Whole-party and per-person budget scenarios for the stated traveler count.
13. Booking and pre-departure checklist.
14. Artifact links, source-register link, and recheck notes.

Move preparation and prohibitions before the long daily section even if research was performed later. Remove internal decision logs, rejected-route scratch work, and challenge notes from the user-facing document.

## Booking table

Use:

| Item | Recommended booking | Official/direct link | Party cost | Advantages | Risks / check before payment |
|---|---|---|---:|---|---|

For every selected transport product, state exact endpoints/terminals, date, service/line, passenger count, fare/tariff basis, full door-to-door time, buffer, connection protection, and whether the amount is one person or the whole party. Link the official operator/booking page plus any labeled authorized-seller or travel-agency comparison actually opened in Browser.

Use a transport comparison table for every material leg:

| Leg | Candidate and exact service | Browser-verified evidence | Door-to-door time | Party cost | Transfers / buffer | Risk and fallback | Decision |
|---|---|---|---:|---:|---|---|---|
Do not treat a screenshot that shows only one direction, one passenger, or a pre-tax headline as evidence for a selected round trip. The selected-fare evidence must show both dated directions, passenger count, fare/baggage basis, taxes and final party total; otherwise label those fields unverified and exclude the amount from a locked/recommended claim.

For a mainland-China trip, include flight or high-speed-rail alternatives when either is realistic. Prefer official carrier/12306 rules for schedule and refund evidence, while Ctrip may be used for live comparison and booking convenience. Label platform quotes as dynamic.

## Accommodation table

Place this near the front and repeat the selected property in the corresponding daily `住` row:

| 住宿日期/地点 | 推荐住宿/品牌 | 预订信源、评分与评价数 | 房型/人数 | 含税总价 | 公交可达性、停车/充电与区位 | 取消、入住与风险 |
|---|---|---|---|---:|---|---|

- Mainland China: use Ctrip as the primary source; add the property website or phone when it materially resolves station/pickup access, luggage storage, parking/charging when relevant, invoice, renovation, or late-arrival uncertainty.
- International homestay: prefer Airbnb. International hotel: prefer the hotel website plus a trusted platform such as Booking.com, Agoda, Expedia/Hotels.com, Trip.com/Ctrip international.
- Identify every stay as a reputable chain, independent hotel, or homestay/guesthouse. Prefer a comparable reputable chain by default; if an independent property wins, state the route, transit/pickup access, local-character, parking when relevant, or value reason. For homestays, apply the same-platform rating/review-count thresholds in `accommodation-and-bookings.md`.
- Quote the actual stay dates, rooms and travelers. Include all visible tax, cleaning and service charges; if the platform withholds them until checkout, write `final total pending` instead of estimating silently.
- `final total pending` is acceptable only beside a retrieval date and Browser screenshot/result showing the actual dates, rooms and travelers, plus the reason checkout could not be completed. A generic property page or undated range does not pass final validation.
- State rating scale/count/retrieval date, nearest useful transit/pickup access, walking-with-luggage burden, parking/charging only when relevant, breakfast, bed configuration, cancellation deadline/time zone, late check-in, and recent-review risk.
- Assess location explicitly. Prefer a populated town center, established lodging cluster or practical commercial area with usable transit/taxi/pickup access and nearby food/services. If a remote stay is unavoidable, state last-service/taxi dependency, walking/pickup burden, distances to essential services, and the after-dark/direct-confirmation plan; add paved access/fuel only for self-drive.

## Trip profile, pace, and transport

Show pace and transport policy visibly near the title, then add this machine-readable marker with actual values:

```html
<!-- trip-profile: pace=leisure; phase=touring-only; travelers=2; transport=non-self-drive; traveler-driving=no; vehicles=0 -->
```

- Ask `休闲游还是紧凑行程`; if unanswered, use `pace=leisure`.
- The pace clock applies only to destination touring days. Mark an outbound or return transport day immediately below its day heading with `<!-- pace-window-exempt: access-day; fixed outbound/return transport -->`.
- On a leisure touring day, departure from the overnight accommodation must be at or after 08:30 and arrival at the final accommodation must be at or before 23:00. Breakfast may begin earlier; the limit concerns departure. A sunrise/fixed-activity exception requires explicit user preference and a row/day marker explaining it.
- On a user-selected tight itinerary, visibly label every departure before 08:30 and every hotel arrival after 23:00.
- For every material transport leg, select by a stated balance of total party price, door-to-door time and connection risk, with comfort, luggage and accessibility as constraints/tiebreakers unless the user supplies different priorities.
- When the user did not explicitly request self-drive, require `transport=non-self-drive`, `traveler-driving=no`, and `vehicles=0`; omit `vehicle-occupancy`.
- For explicit self-drive or mixed trips, require `traveler-driving=yes`, `vehicle-occupancy=4` by default, and at least `ceil(travelers / 4)` vehicles after luggage/accessibility fit. State the exact class and fit check.

## Daily table

For a Chinese request, use the following four-column semantics and replace `全队费用` with the actual party total when useful (for example `4人费用`). If the output language differs, localize only the labels; keep the four-column semantics unchanged.

| 时间 | 主题 | 活动内容 | 全队费用 |
|---|---|---|---:|
| 07:45-08:25 | 食 | Breakfast and checkout preparation. | Included or amount |
| 08:30-08:50 | 行 | **D1-L1 Metro: Hotel A → Central Station.** Line/entrance, official operator + map links, source ID `TR-D1-L1-01`, retrieved date, 20 min door-to-door, 10 min buffer, low risk, taxi fallback, and this leg's Gaode/Google transit-directions screenshot. <!-- transport-leg: id=D1-L1; mode=metro; evidence=official-transit+map; browser-verified=yes --> | Party fare |
| 08:50-09:20 | 备 | Station entry, ticket/ID and platform buffer. <!-- transport-evidence-exempt: station processing; no movement --> | Included |
| 09:20-10:15 | 行 | **D1-L2 Intercity rail: Central Station → City B Station.** Exact train/class, official booking link, source ID `TR-D1-L2-01`, retrieved date, door-to-door time, buffer, separate/through-ticket risk, fallback, and a booking/timetable screenshot visibly showing date, train number, stations and times. <!-- transport-leg: id=D1-L2; mode=intercity-rail; evidence=official-booking+map; browser-verified=yes --> | Party fare |
| 09:15-11:15 | 玩 | **Attraction, 2h.** Three real photos and source links. Ticket unit and total. | Amount |
| 11:15-12:15 | 食 | Nearby regional dish or named venue with UGC score/count/date and exact branch. | Amount |
| 12:15-12:45 | 行 | **D1-L3 Taxi: Attraction B → Hotel C.** App/official tariff estimate, map route, source ID `TR-D1-L3-01`, retrieved date, door-to-door time, buffer, traffic/pickup/cancellation risk, transit fallback, and same-scope route/quote screenshot(s). <!-- transport-leg: id=D1-L3; mode=taxi; evidence=official-quote+map; browser-verified=yes --> | Party fare |
| 12:45-13:15 | 住 | Check-in, area/property, luggage storage and transit access. | Amount |
| **Daily subtotal** | **Total** | What is included/excluded. | **Amount range** |

Use `食、住、行、玩、备` as values in the `主题` column. Do not make them separate columns.
The standard renderer converts these values into labeled semantic pills. Keep
the character label visible; never communicate a topic by color alone. Explicit
`topic-label topic-*` markup is permitted but not required.

Bold only semantic atoms: an attraction plus duration, a selected property, a
route-defining fact, an exact price/total, or a short mandatory warning. Do not
bold whole paragraphs or table cells. Do not add inline colors; the PDF renderer
assigns the roles defined in `pdf-design-system.md`.

## Transport and navigation requirements

- Follow `transportation-and-connections.md`. Build the manifest before daily tables and include every actual movement between exact POIs, including first/last mile.
- Use Browser/in-app-browser control for every leg's operator/authority/booking/agency and map/transit evidence. Record page, direct URL, exact query scope, retrieval date, local capture when dynamic, and source-register ID. Web search snippets never pass.
- Mark each movement row with a unique `transport-leg` marker containing `browser-verified=yes`. Put row-local evidence, endpoints, service/line, door-to-door time, party cost, buffer, risk and fallback beside it. Every vehicle-based row must embed its own readable screenshot in that same table cell.
- Screenshot routing is mandatory: self-drive uses the exact navigation result; metro/bus/tram/local rail uses the exact transit-directions result (Gaode/Amap in mainland China, Google Maps outside by default); taxi/ride-hail/private transfer uses the road route plus visible tariff/quote; flight/intercity rail/coach/ferry/shuttle uses the official/authorized timetable or booking result showing date, service number, endpoints and times. Walking needs a map link and a screenshot only when access/wayfinding is non-obvious.
- Visually inspect every embedded transport screenshot at delivery size. Reject clipped, blurred, stale, wrong-date, wrong-direction, wrong-passenger, or unreadable captures even when the filename and marker pass automated checks.
- Use `transport-evidence-exempt` only for processing without movement. Never exempt a flight, rail, bus, metro, taxi, ferry, walk, transfer vehicle, or self-drive movement.
- For non-self-drive trips, show an ordered multimodal journey overview. A geographic overview map is optional and must not impersonate a single bookable route across incompatible providers.
- For self-drive portions, provide one total-road overview and every leg's own provider link, unique readable screenshot, exact POIs, retrieval date, base distance/time, separate planning allowance, parking/walking transfer, and cost. A day-level map cannot substitute. In mainland China, use Gaode/Amap Web operated with Browser.
- Split outbound, onward, and return movements into chronological legs. A total/summary screenshot never satisfies a daily row. Do not reuse one result screenshot for different queries unless it visibly covers both and the source register documents the shared scope.
- For driving only, reconcile mapped distances with daily totals and fuel/charging; reject unknown, unpaved, closed, or restricted public-road portions unless current authority and vehicle/rental terms allow them.

## Attraction requirements

Each attraction entry must contain:

- bold name;
- recommended duration;
- opening/last-entry caveat;
- ticket per person and party total, or `free`/`price pending`;
- at least three real photographs when available;
- photo source/license links;
- access, public-transit/taxi, walking, and parking note when relevant.

Keep photo height compact in tables and the map screenshot large enough to read. Store local copies when producing PDF so remote hotlinks cannot break the export.

## Food requirements

Use `food-and-dining.md`. Every named venue must show its exact branch, recognized UGC link, same-platform rating/scale/review count, retrieval date, recent-review signal, current opening/address corroboration, per-person/party spend and route/transport fit. Do not promote a venue from one viral or sponsored post. If evidence is weak, recommend a dining area and dish with same-day candidates instead of fabricating certainty.

Use this quick-reference table:

| 日期/餐次 | 推荐菜与餐厅/区域 | UGC评分与评价数（截至日期） | 人均/全队 | 营业与排队 | 到达方式/绕行 | 风险与备选 |
|---|---|---|---:|---|---|---|

## Budget presentation

Show both:

- `Party total` for the stated group;
- `Per-person share = party total / traveler count`.

State that per-person share is not the price of a solo trip. Separate refundable deposits/credit-card holds from spending.
For non-self-drive, reconcile tickets, passes, first/last mile, taxi/private-transfer party fares, baggage/booking fees, and selected fallback costs with the leg manifest. For self-drive, the budgeted distance must be at least the deduplicated mapped-leg sum plus an explicit detour allowance.

## PDF requirements

- Follow `pdf-design-system.md` and use `assets/pdf-theme.css` through
  `scripts/render_guide_pdf.cjs`; do not create an ad-hoc theme.
- A4, readable CJK font, consistent headers, tables, footer, and page number.
- Include the standard semantic legend. Use blue for transport, purple for
  accommodation, amber for food, green for activities, teal for money, and red
  only for risks or mandatory confirmations.
- Every Markdown/HTML anchor must produce a PDF link annotation.
- Require the renderer to report zero broken images and a non-monochromatic
  semantic emphasis count.
- Render every page to PNG and inspect for clipping, overlaps, orphan headings, black squares, broken images, and unreadable maps.
- Verify link annotations with `pypdf` or an equivalent library.
