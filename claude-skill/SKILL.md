---
name: trip-planner-dashboard
description: Plan a multi-city, multi-day trip anywhere in the world and return a link-rich dashboard with transport options, stay shortlists, local Google Maps routes, costs, a calendar file and a PDF. Use whenever the user gives dates, places, commitments or events and wants a travel plan, itinerary, route, train/bus/flight options, where to stay, "chart me a plan", or help sequencing bookings, even if they never say "dashboard". Checks the dates for clashes first, researches each leg, and states plainly what could not be verified.
---

# Trip planner dashboard

The user gives dates, places and constraints. You return a plan where every transport option, stay and local route has a working link, plus a calendar file, a PDF and a cost summary. Nothing is booked.

The plan is only as good as its dates, so the first job is catching impossible ones. People often list commitments that cannot all be true (a festival that starts before a wedding they must attend, a night they must be in two cities). Say so before researching, and offer the closest workable plan.

## Token budget

Quality comes from verified timings and a clean plan, not from volume.
- Ask once, in one round, only for what is missing. Never ask what the user already said.
- Run the clash check before any search. A search on an impossible plan is wasted.
- Default depth is **standard**: one search per leg and one per city for stays, sent together in one batch. **Quick** is one search per leg and links only for stays. **Deep** adds a second source per leg and opens the best stay pages.
- Record findings in `trip.json` as soon as you read them, then do not re-read raw results.
- Read only the region section of `references/sources.md` that fits, and `references/schema.md` once.
- Never hand-write the dashboard, calendar, costs or PDF. `scripts/build_trip.py` makes them for free.
- Keep chat replies short. The dashboard carries the detail.

## Steps

1. **Intake.** Extract cities and dates, fixed commitments with start and end times, events to attend, transport modes and classes, stay needs, travellers, budget, home region and currency. Ask the gaps in one round (up to four questions). Typical gaps: where the trip ends, acceptable classes, stay budget and what they must be near, depth.
2. **Draft `trip.json`** (format in `references/schema.md`, machine-readable in `references/trip.schema.json`). Legs go between consecutive stops. Put an event on the stop that attends it.
3. **Clash check.** Run `python3 scripts/build_trip.py --in trip.json --check-only`. Errors mean the plan is impossible as stated. Explain the cause in two or three lines, propose the closest fix (for example, arrive the morning after the commitment), and carry on with it unless the user must decide something irreversible. Record the fix in `assumptions`.
4. **Research in one parallel batch.** Use `references/sources.md` for the region. Per leg, find two or three options matching the user's modes and classes: name, number, departure and arrival, fare, run days, and the page you saw it on (`source`, plus `url` if it is the specific page). Mark the best fit `pick`. Per city, find three stays near the venue or area the user cares about, with a nightly price. Add the local routes the trip needs: station or stop to stay, stay to venue, stay to next departure.
5. **Re-run the clash check** on the researched times. A real arrival time can break a commitment that looked fine.
6. **Build.** Run `python3 scripts/build_trip.py --in trip.json --out ./trip_out`. It writes, into that folder:
   - `dashboard.html` and `dashboard.fragment.html`: the same dashboard, with and without its own document wrapper
   - `plan.md`: the whole plan as plain markdown, for when the user wants it pasted in chat
   - `trip.ics`: a calendar file with every leg and stay as an event
   - `costs.md`: the cost summary
   - `trip.pdf`, when a PDF engine is available (skipped with a note otherwise)
7. **Publish** `dashboard.fragment.html` with the Artifact tool, passing a short icon word such as `map`. Then send `trip.ics`, `trip.pdf` and `costs.md` with SendUserFile.
8. **Reply** in a few lines: what the plan is, the clashes found and how you fixed them, what you could not verify, and the one thing to book first.

## Alternates come last

Always try to deliver the plan the user actually asked for first. Add `alternates` only when the original cannot work (a leg has no service, a clash cannot be fixed), and keep them to short suggestions: a different mode, an adjacent city to transfer through, or a day shift. Present them after the original result, never in place of it.

## Honesty rules

- Booking sites do not expose live seats or rooms to search. Say availability was not checked. The dashboard footer already says this; do not remove it.
- Timings from aggregators can be stale or for another date. Mark anything with no source as unverified; the script does this for you.
- Never invent a hotel, a train number or a fare. If a fare is unknown, leave it out and the cost table shows "not priced".
- Use the user's own words for their commitments, and list every guess in `assumptions`.

## Resources
- `scripts/build_trip.py`: clash check, dashboard, plain-text plan, calendar, costs, PDF
- `references/schema.md`: trip.json fields and rules
- `references/trip.schema.json`: the same, as JSON Schema
- `references/sources.md`: where to search per region, link patterns, booking rules of thumb
- `assets/example-trip.json`: a worked six-leg trip to copy from
