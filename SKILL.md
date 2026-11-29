---
name: trip-planner-dashboard
description: Plan a multi-city, multi-day trip anywhere in the world and return a link-rich dashboard with transport options, stay shortlists, local Google Maps routes, costs, a calendar file and a PDF. Use whenever the user gives dates, places, commitments or events and wants a travel plan, itinerary, route, train/bus/flight options, where to stay, "chart me a plan", or help sequencing bookings, even if they never say "dashboard". Checks the dates for clashes first, researches each leg, and states plainly what could not be verified.
---

# Trip planner dashboard

The user gives dates, places and constraints. You return a plan where every transport option, stay and local route has a working link, plus a calendar file, a PDF and a cost summary. Nothing is booked.

This file is written to work in any AI tool. Section "Adapt to your tools" says what to do when a capability is missing.

The plan is only as good as its dates, so the first job is catching impossible ones. People often list commitments that cannot all be true (a festival that starts before a wedding they must attend, a night they must be in two cities). Say so before researching, and offer the closest workable plan.

## Token budget

Quality comes from verified timings and a clean plan, not from volume.
- Ask once, in one round, only for what is missing. Never ask what the user already said.
- Run the clash check before any search. A search on an impossible plan is wasted.
- Default depth is **standard**: one search per leg and one per city for stays, sent together. **Quick** is one search per leg and links only for stays. **Deep** adds a second source per leg and opens the best stay pages.
- Record findings in `trip.json` as soon as you read them, then do not re-read raw results.
- Read only the region section of `references/sources.md` that fits, and `references/schema.md` once.
- Never hand-write the dashboard, calendar, costs or PDF. `scripts/build_trip.py` makes them.
- Keep chat replies short. The dashboard carries the detail.

## Steps

1. **Intake.** Extract cities and dates, fixed commitments with start and end times, events to attend, transport modes and classes, stay needs, travellers, budget, home region and currency. Ask the gaps in one round (up to four questions). Typical gaps: where the trip ends, acceptable classes, stay budget and what they must be near, depth.
2. **Draft `trip.json`** (format in `references/schema.md`, machine-readable in `references/trip.schema.json`). Legs go between consecutive stops. Put an event on the stop that attends it.
3. **Clash check.** `python3 scripts/build_trip.py --in trip.json --check-only`. Errors mean the plan is impossible as stated. Explain the cause in two or three lines, propose the closest fix (for example, arrive the morning after the commitment), and carry on with it unless the user must decide something irreversible. Record the fix in `assumptions`.
4. **Research in one batch.** Use `references/sources.md` for the region. Per leg, find two or three options matching the user's modes and classes: name, number, departure and arrival, fare, run days, and the page you saw it on (`source`, plus `url` if it is the specific page). Mark the best fit `pick`. Per city, find three stays near the venue or area the user cares about, with a nightly price. Add the local routes the trip needs: station or stop to stay, stay to venue, stay to next departure.
5. **Re-run the clash check** on the researched times. A real arrival time can break a commitment that looked fine.
6. **Build.** `python3 scripts/build_trip.py --in trip.json --out ./trip_out`. Outputs:
   - `dashboard.html`: complete page, opens in any browser
   - `dashboard.fragment.html`: the same page without the document wrapper, for hosts that wrap it themselves (Claude artifacts)
   - `plan.md`: the whole plan as plain markdown, for chat tools that cannot show HTML
   - `trip.ics`, `costs.md`, and `trip.pdf` when WeasyPrint or Chromium is installed
7. **Deliver** using the best path your tool offers (see below), then reply in a few lines: the plan, the clashes and fixes, what you could not verify, and the one thing to book first.

## Alternates come last

Deliver the plan the user actually asked for first. Add `alternates` only when the original cannot work (a leg has no service, a clash cannot be fixed): a different mode, an adjacent city to transfer through, or a day shift. Show them after the original result, never in place of it.

## Adapt to your tools

| If you have | Do this |
|---|---|
| Web search | Research as in step 4. |
| No web search | Ask the user to paste timetable or booking-page text for each leg (or a link you can open). Otherwise use quick mode: build from the generated search links, mark every option "unverified", and say timings need checking. Never fill timings from memory. |
| Code execution | Run the script as written. |
| No code execution | Write `trip.json`, tell the user to run `python3 scripts/build_trip.py --in trip.json --out trip_out` themselves (Python 3.8+, no packages), and meanwhile give a hand-written plain-text plan from the same data with the same link patterns from `references/sources.md`. |
| Can host or preview a web page (Claude artifacts, ChatGPT canvas, similar) | Publish `dashboard.fragment.html` or `dashboard.html`, whichever the host expects. |
| Can only attach files | Send `dashboard.html`, `trip.ics`, `trip.pdf`, `costs.md`. |
| Text chat only | Paste `plan.md` and offer the other files when files can be attached. |
| A structured question tool | Use it for the intake round; otherwise ask in plain text, numbered, in one message. |

A smaller model should follow the steps in order and not skip the clash check or the sources. If a step cannot be done, say which one and why in the reply.

## Honesty rules

- Booking sites do not expose live seats or rooms to search. Say availability was not checked. The generated footer already says this; keep it.
- Timings from aggregators can be stale or for another date. Mark anything without a source as unverified; the script flags it for you.
- Never invent a hotel, a train number or a fare. If a fare is unknown, leave it out and the cost table shows "not priced".
- Use the user's own words for their commitments, and list every guess in `assumptions`.

## Resources
- `scripts/build_trip.py`: clash check, dashboard, plain-text plan, calendar, costs, PDF
- `references/schema.md`: trip.json fields and rules
- `references/trip.schema.json`: the same as JSON Schema, for tools with structured output
- `references/sources.md`: where to search per region, link patterns, booking rules of thumb
- `assets/example-trip.json`: a worked six-leg trip to copy from
