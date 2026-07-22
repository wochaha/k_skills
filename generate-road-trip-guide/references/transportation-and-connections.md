# Transportation and connection planning

Use this reference for every trip that includes movement between distinct POIs. It is the authority for default transport mode, candidate comparison, booking evidence, and connection-risk handling. Apply `china-domestic.md` additionally only to traveler-driven segments within mainland China.

## Contents

1. Default transport contract
2. Leg manifest and candidate generation
3. Mandatory Browser acquisition
4. Evidence hierarchy and claim coverage
5. Door-to-door comparison and selection
6. Connection-risk rules
7. Mode-specific checks
8. Guide presentation contract

## Default transport contract

- If the user does not explicitly request driving their own vehicle or a rental vehicle, set `transport=non-self-drive` and `traveler-driving=no`. Exclude traveler-driven vehicles from the candidate set and budget. Do not infer self-drive from a rural destination, a road-trip-like sequence, or the availability of rental cars.
- Taxi, licensed ride-hail, chauffeur-driven private transfer, hotel shuttle, and tour vehicle remain eligible when `traveler-driving=no`; distinguish them from self-drive.
- Set `transport=self-drive` only when the user explicitly requests traveler-driven transport for the touring phase. Set `transport=mixed` when at least one leg is traveler-driven and other material legs use scheduled or chauffeur-driven transport.
- Treat `no driving`, licence ineligibility, accessibility, child-seat needs, luggage, maximum walking, transfer tolerance, arrival deadline, and prohibited modes as hard constraints.
- Ask only when an unresolved preference changes feasibility, legality, or a material cost. Otherwise state a reversible assumption and continue.

Use this profile marker with actual values:

```html
<!-- trip-profile: pace=leisure; phase=touring-only; travelers=2; transport=non-self-drive; traveler-driving=no; vehicles=0 -->
```

Include `vehicle-occupancy` and a positive `vehicles` value only when `traveler-driving=yes`. For non-self-drive trips, use `vehicles=0` and omit `vehicle-occupancy`.

## Leg manifest and candidate generation

Decompose the itinerary into movement between consecutive exact POIs. Include first/last mile; do not treat a city name as a station, airport, terminal, hotel entrance, or attraction gate.

Create a manifest with:

| Field | Required content |
|---|---|
| Leg | stable ID, date, sequence |
| Endpoints | exact origin and destination POIs, city/district, terminal/station when relevant |
| Time constraints | earliest departure, required arrival, fixed event, last viable service |
| Party constraints | travelers, luggage, children, mobility/accessibility, walking tolerance |
| Candidates | realistic modes and first/last-mile combination |
| Selected service | mode, operator, service/line number where published, departure/arrival |
| Door-to-door model | walk, wait, check-in/security, in-vehicle, transfer, baggage/recovery, and planning buffer |
| Cost | fare plus reservations, seats, baggage, toll/surcharge, booking fee, and first/last mile; per person and party total |
| Evidence | direct URLs, claim covered, retrieval date, screenshot when dynamic/login-bound |
| Risk and recovery | transfers, ticket protection, buffer, last-service exposure, fallback and consequence of delay |

Generate candidates by geography rather than habit:

- short urban: walk, metro/local rail, bus/tram/BRT, taxi/ride-hail, licensed private transfer;
- airport/station access: public transport, airport coach/express, taxi/ride-hail, hotel or licensed transfer;
- intercity: high-speed/conventional rail, scheduled coach, ferry, flight, or licensed transfer;
- remote final mile: official scenic shuttle, local bus, prebooked taxi/transfer, or tour operator pickup.

For every material leg, compare at least two viable candidates. A leg is material when it is intercity, connection-sensitive, longer than roughly one hour door-to-door, expensive enough to affect the trip decision, or has no frequent recovery option. If only one candidate survives the hard constraints, record the rejected alternatives and evidence-backed reason without pretending there was a competitive choice.

## Mandatory Browser acquisition

Use Browser, the in-app Browser, or the host's supported interactive browser-control capability to research every daily transport leg. Web search may discover candidate URLs, but a search snippet, model memory, or unvisited link never satisfies the evidence gate.

For each candidate and selected leg:

1. Open the official operator/authority, booking provider, authorized travel agency, or exact commercial product page in the controlled browser.
2. When the site supports live queries, enter the actual endpoints, travel date, passenger count, and relevant class/baggage scope. Do not reuse a generic home page or another date's result.
3. Inspect the visible result for the claims used: service, operating date/time, exact terminal/station, fare basis, availability, rules, and booking path. Open rule/detail panels when the summary card omits material conditions.
4. Open the map or transit planner in Browser for exact first/last-mile routing, walking, transfer and current travel-time evidence. Do not infer street-level feasibility from the ticket page alone.
5. Capture a readable leg-specific screenshot for every selected vehicle-based movement. Use driving navigation for self-drive; transit directions for metro/bus/tram/local rail; map route plus fare/quote evidence for taxi/ride-hail/private transfer; and a timetable/booking result showing date, service number, endpoints and times for flight/intercity rail/coach/ferry/shuttle.
6. Record direct URL/page title, retrieval timestamp or date, visible query scope, and the claim each page supports. Preserve additional screenshots for dynamic, login-bound, app-like, or non-durable results.
7. Reopen or refresh volatile selected services near finalization. If Browser cannot reach or verify a material leg source, mark that leg `BLOCKED`; do not fill it from a search summary.

Prefer a purpose-built official connector/API only when the host exposes one and it returns the same exact route/date/passenger data with source identity. Even then, use Browser for visual booking/map evidence when the guide promises links, screenshots, or interactive-result verification.

## Evidence hierarchy and claim coverage

No source supports claims it does not actually show. Maintain a claim-source sheet and use multiple sources when schedule, fare, rules, and street-level routing live on different surfaces.

Use this order:

1. Government, transport authority, airport/station/port authority, and official operator timetable, fare, rule, or booking page.
2. Operator-designated or licensed ticket retailer, authorized travel agency, or major OTA showing the exact route/product/date and passenger basis.
3. Recognized map/transit planner for exact POIs, local routing, walking, traffic, and transfer-time corroboration.
4. Reputable timetable aggregator or current commercial travel product/advertisement for discovery and secondary availability evidence.
5. Recent traveler reports only for qualitative transfer friction, pickup confusion, crowding, or accessibility context.

An agency listing or advertisement is usable commercial evidence only when it identifies the operator/product, exact endpoints, applicable date or operating period, included service, price basis, and booking/contact path. Label it `authorized seller`, `travel-agency quote`, or `commercial secondary evidence`. A generic destination ad, search result, copied timetable, or undated “from” price is not proof of bookability. Commercial evidence never overrides an operator's official baggage, refund, check-in, or service-status rule.

For every selected scheduled service, capture:

- exact origin/destination station, airport, terminal, or pier;
- operating date, local departure/arrival time, time zone where relevant, operator and service number when published;
- booking/timetable URL and retrieval date;
- passenger count, fare family/class, reservation, taxes/fees, baggage and refund/change basis;
- whether tickets are through/protected or separate and whether the amount is per person or party total.

If a dynamic site or login hides a durable URL, retain a dated screenshot showing the route, date, passenger scope, service and visible total, plus the official/booking entry page. Never fabricate a deep link or call an unpriced timetable “bookable.”

For mainland China, use 12306 for national-rail timetable and rule authority; use airline/airport pages for flight operations and carrier booking pages for fare rules. Ctrip/Trip.com, Fliggy, Qunar, or a licensed travel agency may supply exact dated comparison or commercial availability evidence, but label dynamic quotes and preserve their passenger/date scope. Use municipal transport operators and government accounts/sites for metro/bus fares and operating hours; use Gaode/Baidu/Tencent for route corroboration, not as sole proof of a reserved ticket.

## Door-to-door comparison and selection

Hard-filter illegal, unavailable, inaccessible, luggage-incompatible, deadline-breaking, or unsupported candidates before scoring. Compare survivors with raw values visible:

| Candidate | Door-to-door time | Party cost | Transfers and buffer | Connection risk | Evidence strength | Comfort/access notes |
|---|---:|---:|---|---|---|---|

Calculate door-to-door time from the actual origin to the actual destination. Include walking, pickup wait, check-in, security/immigration, platform or gate buffer, scheduled travel, transfers, baggage collection, local egress, and a separate planning allowance. Do not compare flight time with train door-to-door time.

Calculate party cost with every necessary component: local access/egress, tickets, reservations, seats, baggage, booking/service fees, tolls/surcharges, and required transfers. Show per-person and party totals without mixing them.

For a balanced request, use price `30%`, door-to-door time `35%`, and connection risk `35%` only as a transparent decision aid. Show the raw values and rationale; do not publish false precision. Treat accessibility, legality, baggage fit, and hard deadlines as constraints rather than low-weight preferences. Let the user's stated priority replace the default weights.

Select exactly one execution basis per leg and explain the decisive trade-off. Keep one actionable fallback for a high-consequence or low-frequency leg. Do not choose the cheapest candidate when it creates a disproportionate missed-connection, last-service, overnight-arrival, accessibility, or cancellation risk.

## Connection-risk rules

- Use the operator/airport/station's current check-in, boarding, gate-close, transfer, or recommended-arrival rule when available. A legal minimum connection is not automatically a comfortable plan; add a disclosed planning margin based on consequence and recovery frequency.
- Distinguish protected through tickets from separate tickets. Never call separate bookings protected without explicit rebooking/baggage evidence.
- Add actual terminal/station-change travel, platform access, security/immigration, baggage collection/recheck, elevator use, and walking with luggage.
- Label risk `low`, `medium`, or `high` with reasons. Do not invent punctuality statistics. Use a cited reliability source only when it covers the operator, route, and relevant period.
- Reject a connection below an official minimum, arriving after the last onward service, relying on an unverified station/airport transfer, or exposing a non-refundable high-value separate ticket without a recovery plan. Retain it only if the user explicitly accepts the risk and the guide shows the consequence.
- For a sensitive connection, state the buffer, last practical departure, next viable service or taxi/overnight fallback, incremental cost, and which bookings would be lost after a delay.

## Mode-specific checks

- **Metro/bus/tram/local rail:** exact stop entrances and exits, line/direction, transfer stations, first/last service, fare/payment, service-day applicability, walking, luggage and step-free access. Support operating facts with the agency/operator and corroborate the exact route with a current map/transit planner.
- **Taxi/ride-hail:** pickup zone, legal operator/app, timestamped fare estimate or official tariff, toll/airport/night/booking surcharges, party/luggage capacity, child-seat rule, traffic range and cancellation. Distinguish a metered estimate from a prepaid fixed quote.
- **Private transfer/tour vehicle:** licensed operator or travel-agency product, exact date/endpoints, vehicle and luggage capacity, meet-and-greet, waiting time, full-party price, toll/parking, cancellation, delay handling and contact method.
- **Intercity rail/coach:** exact stations, service number, seat/class, sale window, reservation, luggage, change/refund, station-arrival buffer, last-mile plan and missed-service recovery.
- **Flight:** exact airports/terminals, fare family, baggage, check-in/gate-close, security/immigration, airport transfers, through versus separate tickets, minimum connection and rebooking terms. Use current official operations evidence and exact dated booking evidence.
- **Ferry/shuttle:** operating calendar, cutoff, reservation, weather/closure rule, vehicle/passenger distinction, boarding point and onward connection.
- **Walking:** safe/legal path, realistic luggage/accessibility fit, distance/time and weather fallback. A generic straight-line distance is not routing evidence.
- **Self-drive:** apply the map, vehicle, legality, rental, parking, road-access, distance-reconciliation and fuel/charging rules in the core skill and `china-domestic.md` where applicable.

## Guide presentation contract

Mark every actual movement row:

```html
<!-- transport-leg: id=D2-L3; mode=intercity-rail; evidence=official-booking+map; browser-verified=yes -->
```

Use one of `walk`, `metro`, `bus`, `tram`, `local-rail`, `taxi`, `ride-hail`, `private-transfer`, `intercity-rail`, `intercity-bus`, `flight`, `ferry`, `shuttle`, or `self-drive`; add a clearly defined mode only when none fits. Keep leg IDs unique and aligned with the manifest.

Each movement row must use `browser-verified=yes` and show exact endpoints, departure/arrival or door-to-door time, selected service/line, party cost, planning buffer, risk/recovery note, direct evidence link(s), retrieval date, source-register ID, and the row-local screenshot required below. Put the screenshot inside the same chronological `行` table cell; a journey-overview, daily-summary, source-register, or another leg's image never substitutes.

| Selected mode | Screenshot required in the same `行` row |
|---|---|
| `self-drive` | Exact leg navigation with start/end/waypoints and readable distance/time. Use Gaode/Amap driving directions in mainland China and Google Maps or the disclosed reliable local provider elsewhere. |
| `metro`, `bus`, `tram`, `local-rail` | Exact public-transit directions showing stops, line/direction, transfers and duration. Use Gaode/Amap transit directions in mainland China and Google Maps transit directions outside mainland China; use an official/local planner only when the default provider is unavailable or materially unreliable and disclose why. |
| `taxi`, `ride-hail`, `private-transfer` | Exact road route plus a visible official tariff, app estimate, fixed quote, or agency product price for the same party/date scope. Use two images when one page cannot show both route and price. |
| `flight`, `intercity-rail`, `intercity-bus`, `ferry`, `shuttle` | Official/authorized timetable or booking result showing applicable date, operator, flight/train/service number, exact terminals/stations, departure/arrival times, and fare/class scope when quoted. First/last-mile movements remain separate legs with their own route screenshots. |
| `walk` | Map route link, distance and time; add a screenshot when access, safety, weather, or wayfinding is non-obvious. |

Name screenshots with the leg ID and purpose, store them under the current trip root, and register each in `research/source-register.md`. Never reuse a screenshot for distinct outbound/return legs or different date/passenger queries unless the visible result explicitly covers both and the source register documents that shared scope.

Use an exemption only for processing without movement, such as security, baggage claim, a rental counter, or waiting whose movement is recorded elsewhere:

```html
<!-- transport-evidence-exempt: airport security; no movement -->
```

Never exempt an actual flight, train, bus, ferry, taxi, walking, or self-drive movement from evidence.
