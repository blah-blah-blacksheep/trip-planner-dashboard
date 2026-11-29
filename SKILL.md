---
name: trip-planner-dashboard
description: Plan a multi-city, multi-day trip anywhere in the world and return a single link-rich dashboard with transport options, stay shortlists, local Google Maps routes, costs, a calendar file and a PDF. Use whenever the user gives dates, places, commitments or events and wants a travel plan, itinerary, route, train/bus/flight options, where to stay, "chart me a plan", or help sequencing bookings, even if they never say "dashboard". Checks the dates for clashes first, researches each leg, and states plainly what could not be verified.
---

# Trip planner dashboard

The user hands you dates, places and constraints. You return one dashboard where every transport option, stay and local route has a working link, plus an .ics calendar, a PDF and a cost summary. Nothing is booked.

The plan is only as good as its dates, so the first job is catching impossible ones. People often list commitments that cannot all be true (a festival that starts before a wedding they must attend, a night they must be in two cities). Say so before researching, and offer the closest workable plan.

## Token budget (applies to you and keeps the skill cheap for the user)

Quality comes from verified timings and a clean plan, not from volume. So:
- Ask once, in one question round, only for what is missing (step 1). Never ask what the user already said.
- Run the clash check before any search. A search on an impossible plan is wasted.
- Default depth is **standard**: one WebSearch per leg and one per city for stays, all sent in a single parallel batch. **Quick** is one search per leg and links only for stays. **Deep** adds a second source per leg and a fetch of the best stay pages. Use what the user chose; otherwise standard.
- Keep findings as short entries in `trip.json` as soon as you read them, then do not re-read raw results. The file is your memory.
- Read only the region section of `references/sources.md` that fits. Read `references/schema.md` once, when you write the file.
- Never write the dashboard HTML, calendar, costs or PDF by hand. `scripts/build_trip.py` makes all four for free.
- Do not load design skills. The script's page already meets the Artifact rules.
- Keep chat replies short. The dashboard carries the detail.

## Steps

1. **Intake.** From the message, extract cities and dates, fixed commitments with start and end times, events the user wants to attend, transport preferences and classes, stay needs, number of travellers, budget, home region and currency. Ask the gaps in one AskUserQuestion round (up to four questions), plus a plain-text note for anything open-ended. Typical gaps: where the trip ends or returns, which transport classes are acceptable, stay budget and what they must be near, depth.
2. **Draft `trip.json`** with stops, legs, fixed items and events, using `references/schema.md`. Legs go between consecutive stops. Put an event on the stop that attends it.
3. **Clash check.** Run `python scripts/build_trip.py --in trip.json --check-only`. Errors mean the plan is impossible as stated. Show them in two or three lines with the cause, propose the closest fix (for example, arrive the morning after the commitment), and carry on with that fix unless the user must decide something irreversible. Record the fix in `assumptions`.
4. **Research in one parallel batch.** Follow `references/sources.md` for the region. For each leg find two or three options matching the user's modes and classes: name, number, departure and arrival, fare, run days, and the page you saw it on (`source`, plus `url` if it is the specific page). Mark the best fit `pick`. For each city find three stays near the venue or area the user cares about with a nightly price. For each city add the local routes the trip needs: station or stop to stay, stay to venue, stay to the next departure. Skip sources that need a login and say so.
5. **Re-run the clash check** on the researched times. A real arrival time can break a commitment that looked fine.
6. **Build.** `python scripts/build_trip.py --in trip.json --out ./trip_out`. It writes `dashboard.html`, `trip.ics`, `costs.md` and `trip.pdf` (PDF skipped with a note if no engine is present).
7. **Publish** `dashboard.html` with the Artifact tool, passing a short icon word such as `map`. Then send `trip.ics`, `trip.pdf` and `costs.md` with SendUserFile.
8. **Reply** in a few lines: what the plan is, the clashes found and how you fixed them, what you could not verify, and the one thing to book first.

## Alternates come last

Always try to deliver the plan the user actually asked for first. Add `alternates` only when the original cannot work (a leg has no service, a clash cannot be fixed), and keep them to short suggestions such as a different mode, an adjacent city to transfer through, or a day shift. Present them after the original result, never in place of it.

## Honesty rules

- Booking sites do not expose live seats or rooms to search. Say availability was not checked. The dashboard footer already says this; do not remove it.
- Timings from aggregators can be stale or for another date. Mark anything with no source as unverified; the script does this for you.
- Never invent a hotel, a train number or a fare. If a fare is unknown, leave it out and the cost table shows "not priced".
- Use the user's own words for their commitments, and list every guess in `assumptions`.

## Resources
- `scripts/build_trip.py`: clash check, dashboard, calendar, costs, PDF
- `references/schema.md`: trip.json fields and rules
- `references/sources.md`: where to search per region, link patterns, booking rules of thumb
- `assets/example-trip.json`: a worked 6-leg trip to copy from
