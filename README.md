# trip-planner-dashboard

A Claude skill that turns trip details into one link-rich dashboard. Give it dates, cities, fixed commitments and preferences, and it returns:

- a timeline with transport options for every leg, each linked to its source and to booking or route-search pages
- a stay shortlist per city with map links
- Google Maps routes for local travel
- a cost summary, a calendar file (.ics) and a PDF

It checks your dates for clashes before researching, and it never books anything.

## Install

Claude.ai or Claude desktop: zip the contents of this folder so `SKILL.md` is at the top level, then upload it under Settings, Capabilities, Skills.

Claude Code: copy this folder to `~/.claude/skills/trip-planner-dashboard/`.

## Use

Ask in plain words, for example: "Plan Dec 1 to 14 in Bangalore, a wedding in Chennai on the 13th, then a film festival in Trivandrum. Trains or sleeper buses only." The skill asks for anything missing, then researches and builds the dashboard.

## What is inside

- `SKILL.md`: the workflow and honesty rules
- `scripts/build_trip.py`: clash check, dashboard, calendar, costs and PDF (Python 3, no required packages; PDF needs WeasyPrint or Chromium)
- `references/sources.md`: where to search by region
- `references/schema.md`: the `trip.json` format
- `assets/example-trip.json`: a worked six-leg trip

## Limits

Live seat and room availability is not visible to search, so confirm on the booking site before paying. Timings come from aggregator pages and can be out of date.

## License

MIT. See `LICENSE`.
