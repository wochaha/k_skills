# Budget model

## Contents

1. Canonical line-item schema
2. Calculation rules
3. Required scenarios
4. Cross-checks
5. Audit script input

## Canonical line-item schema

Represent every item with:

```json
{
  "category": "intercity_rail",
  "item": "selected dated service",
  "unit": "per_person",
  "quantity": 2,
  "low": 12000,
  "high": 12000,
  "currency": "CNY",
  "included_in": null,
  "source": "Browser-verified direct booking URL and source-register ID",
  "retrieved": "YYYY-MM-DD",
  "notes": "tax included; baggage rule"
}
```

Allowed units: `per_person`, `per_room_night`, `per_car_day`, `per_party`, `per_vehicle`, and `deposit_only`.

Convert to one reporting currency before summing and retain the exchange-rate source/date. Round displayed ranges only after summation.

## Calculation rules

When `traveler-driving=no`, set `cars=0` and omit all rental, fuel/electricity, toll-device, parking, one-way, and driving-deposit lines. Taxi, ride-hail, shuttle, and chauffeur-driven transfer are not `cars`; price them per ride/party or per person according to the quote.

Only when `traveler-driving=yes`, initialize `cars = ceil(travelers / 4)` unless the user sets another occupancy. Increase the count or class when luggage, child seats, mobility aids, route conditions or comfort make the basis infeasible. Record both occupancy basis and final selected count.

Treat the workbook as the canonical calculator. Store every budget driver and scenario formula in cells, run the independent JSON audit against the same inputs, and only then publish selected core results into Markdown. Never resolve a workbook/Markdown mismatch by manually changing the Markdown number; fix the workbook input or formula, re-audit, and resynchronize all derived artifacts.

For each line:

- `per_person`: amount x travelers.
- `per_room_night`: amount x rooms x nights.
- `per_car_day`: amount x cars x billable days.
- `per_party`: amount x quantity, used for taxi/private-transfer rides, booking-level fees, and other whole-party charges.
- `per_vehicle`: amount x quantity, used only for selected traveler-driven or chauffeur-driven vehicle products whose quote explicitly uses that unit.
- `deposit_only`: exclude from trip spend; show as required available credit.
- non-null `included_in`: exclude from sum and reference its parent line.

Then calculate:

- `base_low/high = sum(required lines)`;
- `scenario_low/high = base - replaced option + chosen option`;
- `with_contingency = scenario + contingency`;
- `per_person_share = party_total / travelers`.

## Required scenarios

1. Recommended/base execution budget.
2. Each material optional activity replacing its default alternative.
3. Recommended budget plus contingency.
4. Fully selected high envelope, clearly labeled as a stress test rather than a recommendation.
5. Deposit/credit hold shown outside spend totals.

## Cross-checks

- Nights equal actual hotel nights, not calendar-day count.
- Every selected transport leg reconciles to a budget line or is explicitly free/included. Include first/last mile, transfers, reservations, seats, baggage, booking/service charges, taxi toll/surcharges, and transit passes exactly once.
- Per-person tickets multiply by actual travelers; taxi/private-transfer party prices do not multiply by travelers unless the quote says per passenger.
- The selected transport basis matches the route-leg manifest. Replaced flight/rail/coach/taxi scenarios remove the old leg cost before adding the new one.
- A recovery hotel or replacement ticket is included only when it belongs to the recommended execution basis; otherwise show it as contingency or a separate risk scenario.
- Rental billable days equal `ceil((scheduled return datetime - scheduled pickup datetime) / 24 hours)` unless the station's written quote states otherwise. Calendar dates and hotel nights are not rental days; show pickup/return datetimes and the computed billable-day count.
- When traveler-driving is selected, car count equals the declared final vehicle count and is applied consistently to every relevant line: rental, insurance, extra drivers, fuel/electricity, toll devices, tolls, parking, one-way fees and deposits.
- Domestic flight segments included in a through fare are not added again.
- Hotel breakfasts and boat lunches are not added twice.
- Accommodation cleaning, service, resort and tax charges are included exactly once; refundable damage deposits remain outside spend totals.
- Combined tickets/passes do not duplicate individual admissions.
- Activity price unit matches passengers/participants.
- Fuel uses a planned distance no lower than the deduplicated sum of mapped self-drive legs, plus an explicit local-detour allowance, realistic consumption, and current unit price. Daily leg totals, route summary and workbook assumption must reconcile.
- For mainland China, include scenic shuttles and reservation/service fees; add expressway tolls and parking only for selected road-vehicle legs or when a taxi/transfer quote excludes them. Verify rather than assume holiday toll-free treatment.
- For an EV, replace fuel with route-specific electricity by charger type, add charging parking/idle fees when applicable, and keep an SOC/range buffer without pricing the same energy twice.
- Daily subtotals reconcile with the detailed-input sheet.
- Every displayed per-person figure equals its party total divided by traveler count.

## Audit script input

Write JSON shaped as:

```json
{
  "travelers": 2,
  "rooms": 1,
  "cars": 0,
  "reporting_currency": "CNY",
  "contingency": 5000,
  "items": [
    {"name": "flight", "unit": "per_person", "quantity": 1, "low": 12000, "high": 12000, "required": true},
    {"name": "hotel", "unit": "per_room_night", "quantity": 9, "low": 700, "high": 1100, "required": true}
  ]
}
```

Run:

```bash
python scripts/audit_budget.py budget-input.json
```

Reconcile the independent JSON result against the workbook formulas. The workbook remains the calculation authority; the JSON audit is only a cross-check. Publish only the approved core totals, per-person shares, scenario deltas, units and caveats into the Markdown guide after they match.
